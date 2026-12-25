from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import soundfile as sf
from datasets import Audio, load_dataset
from huggingface_hub import HfApi

from sovereign.text import graphemes


def decode_audio(value):
    """Decode a FLEURS Audio(decode=False) value without librosa/torchcodec."""
    if not isinstance(value, dict):
        return None, 0
    rate = 0
    payload = value.get("bytes")
    path = value.get("path")
    try:
        if payload:
            samples, rate = sf.read(io.BytesIO(payload), dtype="float32", always_2d=True)
        elif path and Path(path).is_file():
            samples, rate = sf.read(str(path), dtype="float32", always_2d=True)
        elif value.get("array") is not None:
            samples = np.asarray(value["array"], dtype=np.float32)
            rate = int(value.get("sampling_rate") or 0)
        else:
            return None, 0
    except Exception as exc:
        print(f"Skipping undecodable audio row: {type(exc).__name__}: {exc}")
        return None, 0

    samples = np.asarray(samples, dtype=np.float32)
    if samples.ndim == 2:
        # soundfile(always_2d=True) gives [frames, channels].
        if samples.shape[1] <= 8:
            samples = samples.mean(axis=1)
        elif samples.shape[0] <= 8:
            samples = samples.mean(axis=0)
        else:
            return None, int(rate)
    return (samples if samples.ndim == 1 else None), int(rate)


def export_split(split: str, limit: int, output: Path, revision: str):
    dataset = load_dataset(
        "google/fleurs", "hi_in", split=split, streaming=True, revision=revision
    )
    # Disable optional decoders (librosa/torchcodec) and decode the original
    # audio bytes with soundfile so the experiment has a smaller CPU-only stack.
    dataset = dataset.cast_column("audio", Audio(decode=False))
    if split == "train":
        dataset = dataset.shuffle(seed=42, buffer_size=1024)

    audio_dir = output / "audio" / split
    audio_dir.mkdir(parents=True, exist_ok=True)
    manifest = output / f"{split}.jsonl"
    written = 0
    actual_speaker_ids = 0
    with manifest.open("w", encoding="utf-8") as handle:
        for row in dataset:
            if written >= limit:
                break
            text = str(row.get("transcription") or "").strip()
            if not text:
                continue
            samples, rate = decode_audio(row.get("audio"))
            if samples is None or rate <= 0 or not samples.size or not np.isfinite(samples).all():
                continue
            duration = samples.size / rate
            if duration < 2.5 or duration > 25:
                continue

            # The SvaraGrid frontend emits roughly ceil(ceil(T/2)/2) frames.
            input_frames = int(np.ceil(duration * rate / 160.0))
            output_frames = int(np.ceil(np.ceil(input_frames / 2) / 2))
            tokens = graphemes(text)
            repeats = sum(a == b for a, b in zip(tokens, tokens[1:]))
            if output_frames < len(tokens) + repeats:
                continue

            digest = hashlib.sha256(samples.tobytes()).hexdigest()
            row_id = row.get("id", written)
            sample_id = f"fleurs_hi_in_{split}_{row_id}_{digest[:12]}"
            audio_path = audio_dir / f"{sample_id}.flac"
            sf.write(str(audio_path), np.clip(samples, -1.0, 1.0), rate, format="FLAC")

            raw_speaker = row.get("speaker_id")
            if raw_speaker not in (None, "", -1, "-1"):
                speaker_id = str(raw_speaker)
                speaker_source = "dataset"
                actual_speaker_ids += 1
            else:
                # FLEURS' dataset card documents disjoint train vs dev/test speakers.
                # Its public Parquet schema does not expose per-row speaker IDs.
                speaker_id = f"fleurs-official-split:{split}"
                speaker_source = "official_split_sentinel"

            item = {
                "sample_id": sample_id,
                "audio_path": str(audio_path.resolve()),
                "text": text,
                "label_source": "human",
                "speaker_id": speaker_id,
                "speaker_id_source": speaker_source,
                "language": "hi",
                "duration_seconds": round(duration, 4),
                "sample_rate": rate,
                "source_dataset": "google/fleurs",
                "source_dataset_license": "CC-BY-4.0",
                "source_dataset_credit": "Google Research / FLEURS contributors",
                "data_kind": "real_dataset",
                "source_config": "hi_in",
                "source_split": split,
                "source_revision": revision,
                "audio_sha256": digest,
                "original_row_id": row_id,
                "speaker_bootstrap_eligible": speaker_source == "dataset",
            }
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
            written += 1

    if written == 0:
        raise RuntimeError(
            f"No valid samples exported from FLEURS split={split}; "
            "check dataset schema, audio bytes and CTC-feasibility filtering."
        )
    print(json.dumps({
        "split": split,
        "records": written,
        "limit": limit,
        "dataset_speaker_ids_available": actual_speaker_ids,
        "speaker_note": "Per-row speaker IDs are absent from FLEURS Parquet schema; official split disjointness is used.",
    }))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--train-limit", type=int, default=256)
    parser.add_argument("--validation-limit", type=int, default=64)
    parser.add_argument("--test-limit", type=int, default=100)
    args = parser.parse_args()

    info = HfApi().dataset_info("google/fleurs", revision="main")
    revision = info.sha or "main"
    root = Path(args.output_dir)
    root.mkdir(parents=True, exist_ok=True)
    for split, limit in [
        ("train", args.train_limit),
        ("validation", args.validation_limit),
        ("test", args.test_limit),
    ]:
        export_split(split, limit, root, revision)

    provenance = {
        "dataset": "google/fleurs",
        "config": "hi_in",
        "license": "CC-BY-4.0",
        "credit": "Google Research / FLEURS contributors",
        "revision": revision,
        "limits": {
            "train": args.train_limit,
            "validation": args.validation_limit,
            "test": args.test_limit,
        },
        "split_policy": "official FLEURS train/validation/test; publisher documents disjoint train vs dev/test speakers",
        "speaker_ids": "per-row speaker IDs are not present in public Parquet schema; cluster-bootstrap intervals omitted unless actual IDs are supplied",
        "audio_decode": "Audio(decode=False) bytes decoded directly with SoundFile; no librosa/torchcodec dependency",
    }
    (root / "dataset_provenance.json").write_text(
        json.dumps(provenance, indent=2), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
