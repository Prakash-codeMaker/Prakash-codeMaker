from __future__ import annotations

import argparse
import csv
import json
import math
import os
import random
import resource
import statistics
import time
import unicodedata
from pathlib import Path
from typing import Any

import numpy as np
import regex
import soundfile as sf
import torch
from torch import nn
from torch.nn import functional as F
from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2Model
from huggingface_hub import HfApi, snapshot_download


DEFAULT_BASE_MODEL = "facebook/wav2vec2-xls-r-300m"


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", str(text or "")).casefold()
    chars = []
    for char in text:
        category = unicodedata.category(char)
        chars.append(" " if category.startswith(("P", "S")) else char)
    return " ".join("".join(chars).split())


def graphemes(text: str) -> list[str]:
    return regex.findall(r"\X", normalize_text(text))


def edit_distance(a: list[str], b: list[str]) -> int:
    if len(a) < len(b):
        a, b = b, a
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, start=1):
        current = [i]
        for j, right in enumerate(b, start=1):
            current.append(min(
                current[-1] + 1,
                previous[j] + 1,
                previous[j - 1] + (left != right),
            ))
        previous = current
    return previous[-1]


def read_jsonl(path: str | Path) -> list[dict[str, Any]]:
    rows = [
        json.loads(line)
        for line in Path(path).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ids = [str(row.get("sample_id") or "") for row in rows]
    if not rows or any(not value for value in ids):
        raise ValueError(f"Manifest is empty or has missing sample_id: {path}")
    if len(ids) != len(set(ids)):
        raise ValueError(f"Manifest has duplicate sample_id values: {path}")
    return rows


def validate_training_manifest(rows: list[dict[str, Any]]) -> dict[str, int]:
    seen_audio: set[str] = set()
    human = pseudo = 0
    for row in rows:
        sid = str(row["sample_id"])
        split = str(row.get("source_split") or "").strip().lower()
        if split in {"test", "validation", "dev", "eval"}:
            raise ValueError(f"Refusing held-out row in training manifest: {sid} ({split})")
        if not str(row.get("text") or "").strip():
            raise ValueError(f"Training row has empty text: {sid}")
        if not Path(row["audio_path"]).is_file():
            raise FileNotFoundError(row["audio_path"])
        audio_hash = str(row.get("audio_sha256") or "")
        if not audio_hash:
            raise ValueError(f"Training row is missing audio_sha256: {sid}")
        if audio_hash in seen_audio:
            raise ValueError(f"Duplicate training audio hash: {sid}")
        seen_audio.add(audio_hash)
        source = str(row.get("label_source") or "human")
        if source == "teacher_consensus":
            families = set(row.get("teacher_families") or [])
            if len(families) < 2:
                raise ValueError(f"Consensus label lacks two independent teacher families: {sid}")
            agreement = float(row.get("teacher_agreement_score") or 0.0)
            if not 0.88 <= agreement <= 1.0:
                raise ValueError(f"Consensus agreement outside [0.88, 1.0]: {sid}")
            pseudo += 1
        elif source in {"human", "unspecified"}:
            human += 1
        elif source == "teacher_pseudo":
            raise ValueError(f"Single-teacher pseudo-labels are disabled in XLS-R student: {sid}")
        else:
            raise ValueError(f"Unknown label_source {source!r} for {sid}")
    return {"training_records": len(rows), "human_records": human, "teacher_consensus_records": pseudo}


class GraphemeVocabulary:
    BLANK = "<blank>"
    UNK = "<unk>"

    def __init__(self, tokens: list[str]) -> None:
        if tokens[:2] != [self.BLANK, self.UNK]:
            raise ValueError("Vocabulary must start with <blank>, <unk>")
        if len(tokens) != len(set(tokens)):
            raise ValueError("Vocabulary has duplicate grapheme units")
        self.tokens = tokens
        self.to_id = {token: index for index, token in enumerate(tokens)}

    @classmethod
    def from_training_rows(cls, rows: list[dict[str, Any]]) -> "GraphemeVocabulary":
        units: set[str] = set()
        for row in rows:
            units.update(graphemes(row["text"]))
        if not units:
            raise ValueError("No training graphemes found")
        return cls([cls.BLANK, cls.UNK, *sorted(units)])

    def encode(self, text: str) -> list[int]:
        return [self.to_id.get(unit, 1) for unit in graphemes(text)]

    def decode(self, ids: list[int]) -> str:
        pieces = []
        for token in ids:
            if token == 0:
                continue
            if token == 1:
                pieces.append("�")
            elif 1 < token < len(self.tokens):
                pieces.append(self.tokens[token])
        return "".join(pieces)

    def to_dict(self) -> dict[str, Any]:
        return {"tokens": self.tokens, "blank_id": 0, "unk_id": 1, "unit": "Unicode extended grapheme cluster"}


def read_audio(row: dict[str, Any]) -> np.ndarray:
    waveform, sample_rate = sf.read(row["audio_path"], dtype="float32", always_2d=True)
    if sample_rate != 16_000:
        raise ValueError(f"Expected pre-exported 16 kHz audio, got {sample_rate}: {row['sample_id']}")
    if waveform.shape[1] != 1:
        raise ValueError(f"Expected mono audio, got {waveform.shape[1]} channels: {row['sample_id']}")
    waveform = np.ascontiguousarray(waveform[:, 0], dtype=np.float32)
    if waveform.size == 0 or not np.isfinite(waveform).all():
        raise ValueError(f"Audio is empty or has non-finite values: {row['sample_id']}")
    return waveform


def teacher_weight(row: dict[str, Any], pseudo_label_weight: float) -> float:
    if row.get("label_source") == "teacher_consensus":
        score = float(row["teacher_agreement_score"])
        return pseudo_label_weight * score
    return 1.0


def load_backbone(model_id: str, revision: str, threads: int, unfreeze_last_layers: int):
    torch.set_num_threads(threads)
    api = HfApi()
    info = api.model_info(model_id, revision=revision or "main")
    tags = set(info.tags or [])
    card = getattr(info, "card_data", None)
    declared = str(getattr(card, "license", "") or "").lower() if card else ""
    if declared != "apache-2.0" and "license:apache-2.0" not in tags:
        raise RuntimeError(f"Expected Apache-2.0 backbone declaration; got {declared!r}, tags={sorted(tags)}")
    resolved_revision = info.sha
    if not resolved_revision:
        raise RuntimeError("Hugging Face did not return a resolved immutable model revision")
    local_path = snapshot_download(
        repo_id=model_id,
        revision=resolved_revision,
        allow_patterns=[
            "config.json",
            "preprocessor_config.json",
            "*.safetensors",
            "pytorch_model*.bin",
            "special_tokens_map.json",
            "tokenizer_config.json",
            "vocab.json",
        ],
    )
    feature_extractor = Wav2Vec2FeatureExtractor.from_pretrained(local_path)
    encoder = Wav2Vec2Model.from_pretrained(local_path)
    encoder.config.apply_spec_augment = False
    encoder.config.mask_time_prob = 0.0
    encoder.config.mask_feature_prob = 0.0
    if unfreeze_last_layers < 1 or unfreeze_last_layers > len(encoder.encoder.layers):
        raise ValueError(
            f"unfreeze_last_layers must be in [1, {len(encoder.encoder.layers)}]"
        )
    for parameter in encoder.parameters():
        parameter.requires_grad = False
    encoder.feature_extractor._freeze_parameters()
    for layer in encoder.encoder.layers[-unfreeze_last_layers:]:
        for parameter in layer.parameters():
            parameter.requires_grad = True
    for parameter in encoder.encoder.layer_norm.parameters():
        parameter.requires_grad = True
    for parameter in encoder.feature_projection.parameters():
        parameter.requires_grad = True
    return encoder, feature_extractor, resolved_revision, Path(local_path)


def collate(
    rows: list[dict[str, Any]],
    feature_extractor,
    vocab: GraphemeVocabulary,
    pseudo_label_weight: float = 0.25,
):
    waveforms = [read_audio(row) for row in rows]
    features = feature_extractor(
        waveforms,
        sampling_rate=16_000,
        padding=True,
        return_attention_mask=True,
        return_tensors="pt",
    )
    labels = [vocab.encode(row["text"]) for row in rows]
    if any(not seq for seq in labels):
        raise ValueError("A training or evaluation transcript encoded to an empty sequence")
    target_lengths = torch.tensor([len(seq) for seq in labels], dtype=torch.long)
    max_target = int(target_lengths.max().item())
    targets = torch.full((len(rows), max_target), -100, dtype=torch.long)
    for index, seq in enumerate(labels):
        targets[index, :len(seq)] = torch.tensor(seq, dtype=torch.long)
    weights = torch.tensor(
        [teacher_weight(row, pseudo_label_weight) for row in rows],
        dtype=torch.float32,
    )
    return {
        "input_values": features["input_values"],
        "attention_mask": features["attention_mask"],
        "targets": targets,
        "target_lengths": target_lengths,
        "weights": weights,
    }


def decode_greedy(logits: torch.Tensor, output_lengths: torch.Tensor, vocab: GraphemeVocabulary) -> list[str]:
    ids = logits.argmax(dim=-1).detach().cpu().tolist()
    lengths = output_lengths.detach().cpu().tolist()
    decoded = []
    for row, length in zip(ids, lengths):
        sequence: list[int] = []
        previous = None
        for token in row[:int(length)]:
            if token != previous and token != 0:
                sequence.append(int(token))
            previous = token
        decoded.append(vocab.decode(sequence))
    return decoded


def make_model(encoder: Wav2Vec2Model, vocab: GraphemeVocabulary) -> nn.Linear:
    return nn.Linear(int(encoder.config.hidden_size), len(vocab.tokens))


def run_batch(encoder, head, batch, device, ctc_loss, train: bool):
    input_values = batch["input_values"].to(device)
    attention_mask = batch["attention_mask"].to(device)
    hidden = encoder(input_values=input_values, attention_mask=attention_mask).last_hidden_state
    logits = head(hidden)
    output_lengths = encoder._get_feat_extract_output_lengths(attention_mask.sum(dim=-1)).to(dtype=torch.long)
    target_lengths = batch["target_lengths"]
    targets = batch["targets"]
    for index in range(targets.shape[0]):
        length = int(target_lengths[index])
        target = targets[index, :length]
        repeats = int((target[1:] == target[:-1]).sum().item()) if length > 1 else 0
        required_frames = length + repeats
        if int(output_lengths[index].item()) < required_frames:
            raise ValueError(
                "CTC-infeasible XLS-R batch: output frames "
                f"{int(output_lengths[index].item())} < required {required_frames}"
            )
    flat_targets = torch.cat([
        targets[index, :int(target_lengths[index])].to(dtype=torch.long)
        for index in range(targets.shape[0])
    ])
    log_probs = F.log_softmax(logits.float(), dim=-1).transpose(0, 1)
    losses = ctc_loss(
        log_probs,
        flat_targets,
        output_lengths.cpu(),
        target_lengths.cpu(),
    )
    normalized = losses / target_lengths.to(dtype=torch.float32).clamp_min(1.0)
    weighted = normalized * batch["weights"].to(dtype=torch.float32)
    return weighted.mean(), logits, output_lengths


def score_rows(references: list[str], hypotheses: list[str]) -> dict[str, Any]:
    word_errors = word_count = char_errors = char_count = 0
    for reference, hypothesis in zip(references, hypotheses):
        ref_words = normalize_text(reference).split()
        hyp_words = normalize_text(hypothesis).split()
        ref_chars = [unit for unit in graphemes(reference) if not unit.isspace()]
        hyp_chars = [unit for unit in graphemes(hypothesis) if not unit.isspace()]
        word_errors += edit_distance(ref_words, hyp_words)
        word_count += len(ref_words)
        char_errors += edit_distance(ref_chars, hyp_chars)
        char_count += len(ref_chars)
    return {
        "wer": word_errors / max(1, word_count),
        "cer": char_errors / max(1, char_count),
        "word_errors": word_errors,
        "reference_words": word_count,
        "char_errors": char_errors,
        "reference_graphemes": char_count,
    }


@torch.no_grad()
def evaluate(
    rows: list[dict[str, Any]],
    encoder: Wav2Vec2Model,
    head: nn.Linear,
    feature_extractor,
    vocab: GraphemeVocabulary,
    device: torch.device,
    output_csv: Path,
    threads: int,
    max_batches: int = 0,
) -> dict[str, Any]:
    encoder.eval()
    head.eval()
    predictions: list[str] = []
    references: list[str] = []
    latencies: list[float] = []
    failures: list[dict[str, str]] = []
    started_all = time.perf_counter()
    with output_csv.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["sample_id", "prediction", "model_id", "latency_ms", "real_time_factor", "error"],
        )
        writer.writeheader()
        for index, row in enumerate(rows, start=1):
            started = time.perf_counter()
            try:
                batch = collate([row], feature_extractor, vocab)
                batch = {
                    key: (value.to(device) if isinstance(value, torch.Tensor) else value)
                    for key, value in batch.items()
                }
                _, logits, lengths = run_batch(
                    encoder,
                    head,
                    batch,
                    device,
                    nn.CTCLoss(blank=0, reduction="none", zero_infinity=True),
                    train=False,
                )
                prediction = decode_greedy(logits, lengths, vocab)[0]
                error = ""
            except Exception as exc:
                prediction = ""
                error = f"{type(exc).__name__}: {exc}"[:500]
                failures.append({"sample_id": row["sample_id"], "error": error})
            elapsed = time.perf_counter() - started
            duration = float(row.get("duration_seconds") or 0.0)
            latencies.append(elapsed * 1000.0)
            predictions.append(prediction)
            references.append(row["text"])
            writer.writerow({
                "sample_id": row["sample_id"],
                "prediction": prediction,
                "model_id": DEFAULT_BASE_MODEL,
                "latency_ms": round(elapsed * 1000.0, 3),
                "real_time_factor": round(elapsed / max(duration, 1e-9), 6),
                "error": error,
            })
            if index % 50 == 0 or index == len(rows):
                print(json.dumps({
                    "evaluated": index,
                    "total": len(rows),
                    "failures": len(failures),
                }), flush=True)
            if max_batches and index >= max_batches:
                break
    metric = score_rows(references, predictions)
    audio_seconds = sum(float(row.get("duration_seconds") or 0.0) for row in rows[:len(predictions)])
    elapsed_all = time.perf_counter() - started_all
    return {
        **metric,
        "evaluated_samples": len(predictions),
        "reference_samples": len(rows) if not max_batches else min(len(rows), max_batches),
        "complete_coverage": len(predictions) == len(rows) and not failures,
        "inference_failures": len(failures),
        "failure_examples": failures[:20],
        "audio_seconds": round(audio_seconds, 3),
        "inference_seconds": round(elapsed_all, 3),
        "overall_real_time_factor": round(elapsed_all / max(audio_seconds, 1e-9), 6),
        "latency_ms_p50": round(statistics.median(latencies), 3) if latencies else None,
        "latency_ms_p95": round(float(np.percentile(latencies, 95)), 3) if latencies else None,
        "process_peak_rss_mib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0, 3),
        "device": str(device),
        "threads": threads,
        "precision": "FP32 encoder + CTC head",
    }


def save_adapter(
    output_dir: Path,
    encoder: Wav2Vec2Model,
    head: nn.Linear,
    vocab: GraphemeVocabulary,
    base_model: str,
    base_revision: str,
    unfreeze_last_layers: int,
    metadata: dict[str, Any],
) -> Path:
    trainable = {
        name: parameter.detach().cpu()
        for name, parameter in encoder.named_parameters()
        if parameter.requires_grad
    }
    adapter_path = output_dir / "xlsr_hindi_ctc_adapter.pt"
    torch.save({
        "base_model": base_model,
        "base_revision": base_revision,
        "unfreeze_last_layers": unfreeze_last_layers,
        "encoder_trainable_state": trainable,
        "ctc_head_state": {name: value.detach().cpu() for name, value in head.state_dict().items()},
        "vocabulary": vocab.to_dict(),
        "metadata": metadata,
    }, adapter_path)
    return adapter_path


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fine-tune a multilingual pretrained XLS-R acoustic encoder for Hindi CTC ASR."
    )
    parser.add_argument("--train-manifest", required=True)
    parser.add_argument("--valid-manifest", required=True)
    parser.add_argument("--fleurs-test-manifest", required=True)
    parser.add_argument("--commonvoice-test-manifest", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--base-model", default=DEFAULT_BASE_MODEL)
    parser.add_argument("--base-revision", default="")
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--unfreeze-last-layers", type=int, default=4)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=2)
    parser.add_argument("--grad-accumulation", type=int, default=4)
    parser.add_argument("--max-train-batches", type=int, default=350)
    parser.add_argument("--max-valid-batches", type=int, default=128)
    parser.add_argument("--learning-rate", type=float, default=2e-5)
    parser.add_argument("--head-learning-rate", type=float, default=5e-4)
    parser.add_argument("--pseudo-label-weight", type=float, default=0.25)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.threads < 1 or args.epochs < 1 or args.batch_size < 1 or args.grad_accumulation < 1:
        parser.error("threads, epochs, batch-size and grad-accumulation must be positive")
    if not 0 < args.pseudo_label_weight <= 0.5:
        parser.error("pseudo-label-weight must be >0 and <=0.5")

    random.seed(args.seed)
    np.random.seed(args.seed)
    torch.manual_seed(args.seed)
    torch.set_num_threads(args.threads)
    device = torch.device("cpu")
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    train_rows = read_jsonl(args.train_manifest)
    valid_rows = read_jsonl(args.valid_manifest)
    data_audit = validate_training_manifest(train_rows)
    train_vocab = GraphemeVocabulary.from_training_rows(train_rows)

    encoder, feature_extractor, resolved_revision, local_path = load_backbone(
        args.base_model, args.base_revision, args.threads, args.unfreeze_last_layers
    )
    encoder.to(device)
    head = make_model(encoder, train_vocab).to(device)

    encoder_parameters = [p for p in encoder.parameters() if p.requires_grad]
    head_parameters = list(head.parameters())
    optimizer = torch.optim.AdamW(
        [
            {"params": encoder_parameters, "lr": args.learning_rate},
            {"params": head_parameters, "lr": args.head_learning_rate},
        ],
        weight_decay=0.01,
    )
    loss_fn = nn.CTCLoss(blank=0, reduction="none", zero_infinity=True)

    best_wer = float("inf")
    best_epoch = 0
    history = []
    steps = 0
    started = time.perf_counter()
    for epoch in range(1, args.epochs + 1):
        encoder.train()
        head.train()
        shuffled = list(train_rows)
        random.Random(args.seed + epoch).shuffle(shuffled)
        running_loss: list[float] = []
        optimizer.zero_grad(set_to_none=True)
        epoch_batches = 0
        for start_index in range(0, len(shuffled), args.batch_size):
            batch_rows = shuffled[start_index:start_index + args.batch_size]
            if len(batch_rows) != args.batch_size:
                continue
            batch = collate(
                batch_rows,
                feature_extractor,
                train_vocab,
                pseudo_label_weight=args.pseudo_label_weight,
            )
            batch = {
                key: (value.to(device) if isinstance(value, torch.Tensor) else value)
                for key, value in batch.items()
            }
            loss, _, _ = run_batch(encoder, head, batch, device, loss_fn, train=True)
            (loss / args.grad_accumulation).backward()
            running_loss.append(float(loss.detach().cpu()))
            epoch_batches += 1
            if epoch_batches % args.grad_accumulation == 0:
                torch.nn.utils.clip_grad_norm_(
                    encoder_parameters + head_parameters,
                    max_norm=1.0,
                )
                optimizer.step()
                optimizer.zero_grad(set_to_none=True)
                steps += 1
            if epoch_batches >= args.max_train_batches:
                break
        if epoch_batches % args.grad_accumulation:
            torch.nn.utils.clip_grad_norm_(encoder_parameters + head_parameters, max_norm=1.0)
            optimizer.step()
            optimizer.zero_grad(set_to_none=True)
            steps += 1

        valid_csv = output_dir / f"epoch_{epoch}_validation_predictions.csv"
        valid_report = evaluate(
            valid_rows, encoder, head, feature_extractor, train_vocab,
            device, valid_csv, args.threads, args.max_valid_batches,
        )
        entry = {
            "epoch": epoch,
            "train_batches": epoch_batches,
            "optimizer_steps": steps,
            "mean_train_loss": statistics.mean(running_loss) if running_loss else None,
            "validation": valid_report,
        }
        history.append(entry)
        (output_dir / "training_history.json").write_text(
            json.dumps(history, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(json.dumps(entry, ensure_ascii=False), flush=True)
        if valid_report["wer"] < best_wer:
            best_wer = valid_report["wer"]
            best_epoch = epoch
            metadata = {
                "best_epoch": epoch,
                "validation_wer": best_wer,
                "data_audit": data_audit,
                "vocabulary_size": len(train_vocab.tokens),
                "optimizer_steps": steps,
                "epochs_completed": epoch,
                "train_batches_per_epoch_cap": args.max_train_batches,
            }
            save_adapter(
                output_dir,
                encoder,
                head,
                train_vocab,
                args.base_model,
                resolved_revision,
                args.unfreeze_last_layers,
                metadata,
            )

    checkpoint_path = output_dir / "xlsr_hindi_ctc_adapter.pt"
    if not checkpoint_path.is_file():
        raise RuntimeError("No XLS-R adapter checkpoint was produced")
    runtime_total = time.perf_counter() - started
    # Held-out reference manifests are opened only after training and best-checkpoint selection.
    fleurs_test_rows = read_jsonl(args.fleurs_test_manifest)
    commonvoice_test_rows = read_jsonl(args.commonvoice_test_manifest)
    checkpoint = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    for name, value in checkpoint["encoder_trainable_state"].items():
        current = dict(encoder.named_parameters()).get(name)
        if current is None:
            raise RuntimeError(f"Adapter references missing encoder parameter: {name}")
        current.data.copy_(value.to(dtype=current.dtype, device=device))
    head.load_state_dict(checkpoint["ctc_head_state"])
    vocab = GraphemeVocabulary(checkpoint["vocabulary"]["tokens"])
    metadata = {
        "base_model": args.base_model,
        "base_revision": resolved_revision,
        "base_license": "Apache-2.0",
        "architecture": "Wav2Vec2 XLS-R 300M multilingual pretrained encoder + SOVEREIGN grapheme CTC head",
        "student_encoder_trainable_parameters": sum(p.numel() for p in encoder_parameters),
        "total_parameters": sum(p.numel() for p in encoder.parameters()) + sum(p.numel() for p in head.parameters()),
        "adapter_bytes": checkpoint_path.stat().st_size,
        "data_audit": data_audit,
        "training_seconds": round(runtime_total, 3),
        "training_steps": steps,
        "best_epoch": best_epoch,
        "best_validation_wer": best_wer,
        "vocabulary_size": len(vocab.tokens),
        "pseudo_label_weight_cap": args.pseudo_label_weight,
        "training_policy": "human labels weight 1.0; three-teacher consensus labels weight <=0.25*agreement",
        "test_manifests_opened_only_after_training": True,
    }
    (output_dir / "xlsr_student_metadata.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    fleurs_report = evaluate(
        fleurs_test_rows, encoder, head, feature_extractor, vocab,
        device, output_dir / "xlsr_fleurs_test_predictions.csv", args.threads,
    )
    commonvoice_report = evaluate(
        commonvoice_test_rows, encoder, head, feature_extractor, vocab,
        device, output_dir / "xlsr_commonvoice_test_predictions.csv", args.threads,
    )
    result = {
        "metadata": metadata,
        "fleurs_test": fleurs_report,
        "commonvoice_test": commonvoice_report,
    }
    (output_dir / "xlsr_student_test_report.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(result, ensure_ascii=False, indent=2), flush=True)
    if not fleurs_report["complete_coverage"] or not commonvoice_report["complete_coverage"]:
        raise SystemExit("XLS-R held-out evaluation is incomplete; do not publish the score")


if __name__ == "__main__":
    main()
