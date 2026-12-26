from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import unicodedata
from pathlib import Path

import numpy as np
import soundfile as sf
from datasets import Audio, load_dataset

DATASET_REVISION = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
EXPECTED_SAMPLE_SEQUENCE_SHA256 = "8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911"


def ctc_units(text: str) -> list[str]:
    return list(" ".join(unicodedata.normalize("NFC", str(text or "")).split()))


def decode_audio(value: dict) -> tuple[np.ndarray | None, int]:
    if not isinstance(value, dict):
        return None, 0
    payload, path = value.get("bytes"), value.get("path")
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
        print(json.dumps({"skip_audio": type(exc).__name__, "detail": str(exc)[:300]}), flush=True)
        return None, 0

    samples = np.asarray(samples, dtype=np.float32)
    if samples.ndim == 2:
        if samples.shape[1] <= 8:
            samples = samples.mean(axis=1)
        elif samples.shape[0] <= 8:
            samples = samples.mean(axis=0)
        else:
            return None, int(rate)
    return (samples if samples.ndim == 1 else None), int(rate)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--test-limit", type=int, default=200)
    args = parser.parse_args()

    root = Path(args.output_dir)
    wav_dir = root / "audio"
    wav_dir.mkdir(parents=True, exist_ok=True)
    manifest = root / "test.jsonl"
    dataset = load_dataset(
        "google/fleurs",
        "hi_in",
        split="test",
        streaming=True,
        revision=DATASET_REVISION,
    )
    dataset = dataset.cast_column("audio", Audio(decode=False))

    written = 0
    rows: list[dict] = []
    with manifest.open("w", encoding="utf-8") as handle:
        for row in dataset:
            if written >= args.test_limit:
                break
            text = str(row.get("transcription") or "").strip()
            if not text:
                continue
            samples, rate = decode_audio(row.get("audio"))
            if samples is None or rate != 16000 or not samples.size or not np.isfinite(samples).all():
                continue
            duration = samples.size / rate
            if duration < 2.5 or duration > 25:
                continue

            input_frames = int(math.ceil(duration * rate / 160.0))
            output_frames = int(math.ceil(math.ceil(input_frames / 2) / 2))
            tokens = ctc_units(text)
            repeats = sum(a == b for a, b in zip(tokens, tokens[1:]))
            if output_frames < len(tokens) + repeats:
                continue

            audio_sha = hashlib.sha256(samples.tobytes()).hexdigest()
            row_id = row.get("id", written)
            sample_id = f"fleurs_hi_in_test_{row_id}_{audio_sha[:12]}"
            audio_path = wav_dir / f"{sample_id}.wav"
            sf.write(str(audio_path), np.clip(samples, -1.0, 1.0), rate, format="WAV", subtype="PCM_16")

            item = {
                "sample_id": sample_id,
                "audio_path": str(audio_path.resolve()),
                "text": text,
                "language": "hi",
                "duration_seconds": round(duration, 4),
                "sample_rate": rate,
                "source_dataset": "google/fleurs",
                "source_dataset_license": "CC-BY-4.0",
                "source_dataset_credit": "Google Research / FLEURS contributors",
                "source_config": "hi_in",
                "source_split": "test",
                "source_revision": DATASET_REVISION,
                "audio_sha256": audio_sha,
                "original_row_id": row_id,
            }
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
            rows.append(item)
            written += 1
            if written % 25 == 0:
                print(json.dumps({"exported": written, "limit": args.test_limit}), flush=True)

    sequence_sha = hashlib.sha256("\n".join(x["sample_id"] for x in rows).encode()).hexdigest()
    if written != args.test_limit:
        raise RuntimeError(f"Expected {args.test_limit} eligible test clips; exported {written}")
    if sequence_sha != EXPECTED_SAMPLE_SEQUENCE_SHA256:
        raise RuntimeError(
            "Pinned FLEURS test sample sequence changed: "
            f"expected {EXPECTED_SAMPLE_SEQUENCE_SHA256}, got {sequence_sha}"
        )

    provenance = {
        "dataset": "google/fleurs",
        "config": "hi_in",
        "revision": DATASET_REVISION,
        "license": "CC-BY-4.0",
        "credit": "Google Research / FLEURS contributors",
        "test_records": written,
        "audio_seconds": round(sum(x["duration_seconds"] for x in rows), 3),
        "sample_id_sequence_sha256": sequence_sha,
        "selection": "same pinned 200-record FLEURS Hindi test subset used by the SOVEREIGN IndicConformer and Qwen3-ASR CPU benchmarks",
        "split_usage": "sealed evaluation only; no model training or tuning",
        "audio_format": "16 kHz mono PCM16 WAV created from the pinned FLEURS audio payload",
    }
    (root / "dataset_provenance.json").write_text(
        json.dumps(provenance, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(provenance, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
