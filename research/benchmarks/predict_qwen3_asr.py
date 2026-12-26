from __future__ import annotations

import argparse
import csv
import json
import os
import resource
import time
from pathlib import Path

import torch
from transformers import AutoModelForMultimodalLM, AutoProcessor


def max_rss_mb() -> float:
    # Linux ru_maxrss is reported in KiB.
    return float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model-path", required=True)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--model-revision", required=True)
    parser.add_argument("--model-license", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--max-new-tokens", type=int, default=512)
    args = parser.parse_args()

    torch.set_num_threads(args.threads)
    try:
        torch.set_num_interop_threads(1)
    except RuntimeError:
        pass

    rows = [
        json.loads(line)
        for line in Path(args.manifest).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    model_path = Path(args.model_path)
    disk_bytes = sum(p.stat().st_size for p in model_path.rglob("*") if p.is_file())

    # Keep all weights on CPU in FP32. This is deliberately an unquantized
    # reference run; the follow-up can test quantized CPU deployment separately.
    processor = AutoProcessor.from_pretrained(str(model_path), trust_remote_code=False)
    model = AutoModelForMultimodalLM.from_pretrained(
        str(model_path),
        torch_dtype=torch.float32,
        trust_remote_code=False,
    )
    model.to("cpu")
    model.eval()

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = [
        "sample_id", "prediction", "model_id", "model_revision", "model_license",
        "latency_ms", "real_time_factor", "model_size_mb", "rss_mb_observed_max",
        "error",
    ]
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
            try:
                inputs = processor.apply_transcription_request(
                    audio=str(row["audio_path"]),
                    language="Hindi",
                ).to(model.device, model.dtype)
                with torch.inference_mode():
                    output_ids = model.generate(
                        **inputs,
                        max_new_tokens=args.max_new_tokens,
                        do_sample=False,
                    )
                generated_ids = output_ids[:, inputs["input_ids"].shape[1]:]
                prediction = processor.decode(
                    generated_ids,
                    return_format="transcription_only",
                )[0].strip()
            except Exception as exc:  # preserve row coverage and surface failures
                failures += 1
                error = f"{type(exc).__name__}: {exc}"[:500]

            elapsed = time.perf_counter() - started
            duration = float(row.get("duration_seconds") or 0.0)
            audio_seconds += duration
            inference_seconds += elapsed
            writer.writerow({
                "sample_id": row["sample_id"],
                "prediction": prediction,
                "model_id": args.model_id,
                "model_revision": args.model_revision,
                "model_license": args.model_license,
                "latency_ms": round(elapsed * 1000.0, 3),
                "real_time_factor": round(elapsed / max(duration, 1e-9), 6),
                "model_size_mb": round(disk_bytes / (1024 * 1024), 3),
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
        "evaluated_rows": len(rows),
        "inference_failures": failures,
        "audio_seconds": round(audio_seconds, 3),
        "inference_seconds": round(inference_seconds, 3),
        "real_time_factor_overall": round(inference_seconds / max(audio_seconds, 1e-9), 6),
        "model_size_mb": round(disk_bytes / (1024 * 1024), 3),
        "process_max_rss_mb": round(max_rss_mb(), 3),
        "precision": "float32",
        "device": "cpu",
        "threads": args.threads,
        "output": str(output),
    }
    summary_path = output.with_suffix(".runtime.json")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == "__main__":
    main()
