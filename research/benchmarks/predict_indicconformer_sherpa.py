from __future__ import annotations

import argparse
import csv
import hashlib
import json
import resource
import statistics
import time
from pathlib import Path

import numpy as np
import soundfile as sf
import sherpa_onnx


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def max_rss_mb() -> float:
    # Linux ru_maxrss is reported in KiB.
    return float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0


def percentile(values: list[float], p: float) -> float:
    return float(np.percentile(np.asarray(values, dtype=np.float64), p))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Benchmark the pinned INT8 IndicConformer Hindi sherpa-onnx CTC export on CPU."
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

    model_path = Path(args.model_path)
    tokens_path = Path(args.tokens_path)
    if not model_path.is_file() or not tokens_path.is_file():
        raise FileNotFoundError("The ONNX model and tokens.txt must both exist.")
    if args.model_license.lower() != "mit":
        raise RuntimeError(f"Expected reviewed MIT model declaration, got {args.model_license!r}")

    model_sha = sha256_file(model_path)
    tokens_sha = sha256_file(tokens_path)
    expected = {
        "model.int8.onnx": "00da0b531b40ca5e85047d228be4737d3d2b2a7c3b02cb47b43c74a512a7db3e",
        "tokens.txt": "152e58dc9469feb8f74fb006245616ad7cd91b3f7a5ace72ec53f970db10c981",
    }
    if model_sha != expected["model.int8.onnx"]:
        raise RuntimeError(f"Model hash mismatch: {model_sha}")
    if tokens_sha != expected["tokens.txt"]:
        raise RuntimeError(f"Tokenizer hash mismatch: {tokens_sha}")

    rows = [
        json.loads(line)
        for line in Path(args.manifest).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if not rows:
        raise RuntimeError("FLEURS test manifest is empty.")

    model_size_bytes = model_path.stat().st_size + tokens_path.stat().st_size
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
    fields = [
        "sample_id", "prediction", "model_id", "model_revision", "model_license",
        "latency_ms", "real_time_factor", "model_size_mb", "rss_mb_observed_max", "error",
    ]
    latencies: list[float] = []
    audio_seconds = 0.0
    inference_seconds = 0.0
    failures = 0

    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for index, row in enumerate(rows, start=1):
            started = time.perf_counter()
            prediction = ""
            error = ""
            duration = float(row.get("duration_seconds") or 0.0)
            try:
                audio, sample_rate = sf.read(
                    row["audio_path"], dtype="float32", always_2d=True
                )
                if sample_rate != 16000:
                    raise ValueError(f"Expected 16 kHz FLAC, got {sample_rate} Hz")
                if audio.shape[1] != 1:
                    raise ValueError(f"Expected mono audio, got {audio.shape[1]} channels")
                waveform = np.ascontiguousarray(audio[:, 0], dtype=np.float32)
                stream = recognizer.create_stream()
                stream.accept_waveform(sample_rate, waveform)
                recognizer.decode_stream(stream)
                prediction = str(stream.result.text or "").strip()
            except Exception as exc:
                failures += 1
                error = f"{type(exc).__name__}: {exc}"[:500]

            elapsed = time.perf_counter() - started
            audio_seconds += duration
            inference_seconds += elapsed
            latencies.append(elapsed * 1000.0)
            writer.writerow({
                "sample_id": row["sample_id"],
                "prediction": prediction,
                "model_id": args.model_id,
                "model_revision": args.model_revision,
                "model_license": args.model_license,
                "latency_ms": round(elapsed * 1000.0, 3),
                "real_time_factor": round(elapsed / max(duration, 1e-9), 6),
                "model_size_mb": round(model_size_bytes / (1024 * 1024), 3),
                "rss_mb_observed_max": round(max_rss_mb(), 3),
                "error": error,
            })
            if index == 1 or index % 10 == 0 or index == len(rows):
                print(json.dumps({
                    "completed": index,
                    "total": len(rows),
                    "failures": failures,
                    "elapsed_seconds": round(inference_seconds, 2),
                    "max_rss_mb": round(max_rss_mb(), 2),
                }), flush=True)

    summary = {
        "model_id": args.model_id,
        "model_revision": args.model_revision,
        "model_license": args.model_license,
        "model_sha256": model_sha,
        "tokens_sha256": tokens_sha,
        "evaluated_rows": len(rows),
        "inference_failures": failures,
        "audio_seconds": round(audio_seconds, 3),
        "inference_seconds": round(inference_seconds, 3),
        "real_time_factor_overall": round(inference_seconds / max(audio_seconds, 1e-9), 6),
        "latency_ms_p50": round(percentile(latencies, 50), 3),
        "latency_ms_p95": round(percentile(latencies, 95), 3),
        "model_size_mb": round(model_size_bytes / (1024 * 1024), 3),
        "process_max_rss_mb": round(max_rss_mb(), 3),
        "precision": "INT8 ONNX",
        "device": "CPU",
        "threads": args.threads,
        "timing_boundary": "FLAC read + validation + sherpa-onnx frontend + model inference + greedy CTC decode; excludes process/model startup",
        "output": str(output),
    }
    summary_path = output.with_suffix(".runtime.json")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)
    if failures:
        raise SystemExit(f"{failures} inference failures; do not publish this as a complete benchmark.")


if __name__ == "__main__":
    main()
