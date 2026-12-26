from __future__ import annotations

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import sherpa_onnx

MODEL_SHA256 = "00da0b531b40ca5e85047d228be4737d3d2b2a7c3b02cb47b43c74a512a7db3e"
TOKENS_SHA256 = "152e58dc9469feb8f74fb006245616ad7cd91b3f7a5ace72ec53f970db10c981"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [str(row.get("sample_id") or "") for row in rows]
    if not ids or any(not value for value in ids):
        raise ValueError("Input manifest must contain non-empty sample_id values")
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate sample_id values in input manifest")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate an independent IndicConformer Hindi teacher transcript for train-only audio."
    )
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--tokens-path", required=True)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--model-revision", required=True)
    parser.add_argument("--model-license", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()

    if args.model_license.lower() != "mit":
        raise RuntimeError(f"Expected MIT model-card declaration, got {args.model_license!r}")
    model_path, tokens_path = Path(args.model_path), Path(args.tokens_path)
    if not model_path.is_file() or not tokens_path.is_file():
        raise FileNotFoundError("IndicConformer ONNX model or tokenizer is missing")
    model_hash, token_hash = sha256(model_path), sha256(tokens_path)
    if model_hash != MODEL_SHA256:
        raise RuntimeError(f"IndicConformer model hash mismatch: {model_hash}")
    if token_hash != TOKENS_SHA256:
        raise RuntimeError(f"IndicConformer tokenizer hash mismatch: {token_hash}")

    rows = read_jsonl(Path(args.manifest))
    for row in rows:
        if str(row.get("text") or "").strip():
            raise ValueError(f"Refusing to teacher-label a row that already has human text: {row['sample_id']}")
        if str(row.get("source_split") or "") not in {"train_audio_only_no_transcript", "train_audio_only"}:
            raise ValueError(
                f"Only train-only audio may be pseudo-labelled; got {row.get('source_split')!r}"
            )
        if not Path(row["audio_path"]).is_file():
            raise FileNotFoundError(row["audio_path"])

    recognizer = sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
        model=str(model_path),
        tokens=str(tokens_path),
        num_threads=args.threads,
        sample_rate=16000,
        feature_dim=80,
        decoding_method="greedy_search",
        provider="cpu",
        debug=False,
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    failures = []
    emitted = 0
    audio_seconds = 0.0
    with output.open("w", encoding="utf-8") as handle:
        for index, row in enumerate(rows, start=1):
            try:
                audio, sample_rate = sf.read(row["audio_path"], dtype="float32", always_2d=True)
                if sample_rate != 16000 or audio.shape[1] != 1:
                    raise ValueError(f"Expected mono 16 kHz audio; got {sample_rate} Hz, {audio.shape[1]} channels")
                waveform = np.ascontiguousarray(audio[:, 0], dtype=np.float32)
                if waveform.size == 0 or not np.isfinite(waveform).all():
                    raise ValueError("Audio is empty or contains non-finite samples")
                stream = recognizer.create_stream()
                stream.accept_waveform(sample_rate, waveform)
                recognizer.decode_stream(stream)
                prediction = str(stream.result.text or "").strip()
                if not prediction:
                    raise ValueError("IndicConformer returned an empty transcript")
                duration = float(row.get("duration_seconds") or (waveform.size / sample_rate))
                audio_seconds += duration
                result = {
                    "sample_id": row["sample_id"],
                    "prediction": prediction,
                    "teacher_id": args.model_id,
                    "teacher_revision": args.model_revision,
                    "teacher_license": args.model_license,
                    "teacher_family": "indicconformer_ctc",
                    "audio_sha256": row.get("audio_sha256"),
                }
                handle.write(json.dumps(result, ensure_ascii=False) + "\n")
                emitted += 1
            except Exception as exc:
                failures.append({
                    "sample_id": row.get("sample_id"),
                    "error": f"{type(exc).__name__}: {exc}"[:500],
                })
            if index == 1 or index % 100 == 0 or index == len(rows):
                print(json.dumps({
                    "processed": index,
                    "total": len(rows),
                    "emitted": emitted,
                    "failures": len(failures),
                }), flush=True)

    report = {
        "model_id": args.model_id,
        "model_revision": args.model_revision,
        "model_license_declared": args.model_license,
        "model_sha256": model_hash,
        "tokens_sha256": token_hash,
        "input_samples": len(rows),
        "predictions_written": emitted,
        "inference_failures": len(failures),
        "audio_seconds": round(audio_seconds, 3),
        "inference_seconds": round(time.perf_counter() - started, 3),
        "device": "CPU",
        "threads": args.threads,
        "training_audio_only": True,
        "warning": "Transcript predictions are fallible teacher outputs, not human labels or calibrated confidence scores.",
        "failure_examples": failures[:20],
    }
    report_path = output.with_suffix(".report.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    if failures or emitted != len(rows):
        raise SystemExit(
            f"Refusing incomplete teacher predictions: {emitted}/{len(rows)}; failures={len(failures)}"
        )


if __name__ == "__main__":
    main()
