from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import statistics
import subprocess
import time
import unicodedata
from pathlib import Path

try:
    import regex as grapheme_regex
except ImportError as exc:
    raise SystemExit("Install the 'regex' package to preserve Indic grapheme clusters") from exc


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize_text(text: str, *, remove_punctuation: bool = False) -> str:
    text = unicodedata.normalize("NFC", str(text or ""))
    text = " ".join(text.split())
    if remove_punctuation:
        text = text.casefold()
        kept = []
        for char in text:
            category = unicodedata.category(char)
            kept.append(" " if category.startswith(("P", "S")) else char)
        text = " ".join("".join(kept).split())
    return text


def graphemes(text: str) -> list[str]:
    return grapheme_regex.findall(r"\X", normalize_text(text))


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


def error_counts(reference: str, hypothesis: str) -> dict[str, int]:
    ref = normalize_text(reference, remove_punctuation=True)
    hyp = normalize_text(hypothesis, remove_punctuation=True)
    ref_words, hyp_words = ref.split(), hyp.split()
    ref_chars = [x for x in graphemes(ref) if not x.isspace()]
    hyp_chars = [x for x in graphemes(hyp) if not x.isspace()]
    return {
        "word_errors": edit_distance(ref_words, hyp_words),
        "word_count": len(ref_words),
        "char_errors": edit_distance(ref_chars, hyp_chars),
        "char_count": len(ref_chars),
    }


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(p * (len(ordered) - 1)))]


def read_jsonl(path: Path) -> list[dict]:
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model-id", required=True)
    parser.add_argument("--model-revision", required=True)
    parser.add_argument("--source-model-revision", required=True)
    parser.add_argument("--model-license", default="MIT")
    parser.add_argument("--runtime-source-revision", required=True)
    parser.add_argument("--quantization", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()

    cli = Path(args.cli).resolve()
    model = Path(args.model).resolve()
    manifest = Path(args.manifest).resolve()
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if not cli.is_file() or not os.access(cli, os.X_OK):
        raise FileNotFoundError(f"transcribe-cli not found or not executable: {cli}")
    if not model.is_file() or not manifest.is_file():
        raise FileNotFoundError("Model GGUF or FLEURS manifest is missing")

    refs = read_jsonl(manifest)
    if not refs:
        raise RuntimeError("FLEURS test manifest is empty")
    path_to_row = {str(Path(row["audio_path"]).resolve()): row for row in refs}
    if len(path_to_row) != len(refs):
        raise RuntimeError("Duplicate audio paths in the FLEURS test manifest")

    batch_file = output_dir / f"{args.quantization.lower()}_batch_paths.txt"
    batch_file.write_text(
        "".join(f"{Path(row['audio_path']).resolve()}\n" for row in refs),
        encoding="utf-8",
    )
    raw_jsonl = output_dir / f"{args.quantization.lower()}_transcribe_cpp.jsonl"
    stderr_log = output_dir / f"{args.quantization.lower()}_transcribe_cpp.stderr.log"

    command = [
        "/usr/bin/time", "-v",
        str(cli),
        "--model", str(model),
        "--batch", str(batch_file),
        "--batch-jsonl",
        "--batch-size", "1",
        "--threads", str(args.threads),
        "--backend", "cpu",
        "--timestamps", "none",
        "--quiet",
    ]
    started = time.perf_counter()
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    wall_seconds = time.perf_counter() - started
    raw_jsonl.write_text(completed.stdout, encoding="utf-8")
    stderr_log.write_text(completed.stderr, encoding="utf-8")
    if completed.returncode != 0:
        raise RuntimeError(
            f"transcribe-cli exited {completed.returncode}; stderr tail:\n"
            + completed.stderr[-5000:]
        )

    header = None
    predictions: dict[str, dict] = {}
    for line_number, line in enumerate(completed.stdout.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise RuntimeError(
                f"Non-JSON stdout on line {line_number}: {line[:300]!r}"
            ) from exc
        if row.get("type") == "batch_header":
            if header is not None:
                raise RuntimeError("Duplicate batch_header in transcribe.cpp output")
            header = row
            continue
        file_path = str(Path(row.get("file", "")).resolve())
        if file_path not in path_to_row:
            raise RuntimeError(f"Unexpected file in transcribe.cpp output: {file_path}")
        sample_id = path_to_row[file_path]["sample_id"]
        if sample_id in predictions:
            raise RuntimeError(f"Duplicate prediction for {sample_id}")
        predictions[sample_id] = row

    missing = sorted(set(row["sample_id"] for row in refs) - set(predictions))
    if header is None:
        raise RuntimeError("transcribe.cpp JSONL batch header is missing; refusing incomplete runtime metadata")
    if missing:
        raise RuntimeError(f"Missing {len(missing)} predictions; first IDs: {missing[:5]}")
    if len(predictions) != len(refs):
        raise RuntimeError(f"Expected {len(refs)} predictions, found {len(predictions)}")

    rss_match = re.search(
        r"Maximum resident set size \(kbytes\):\s*(\d+)",
        completed.stderr,
    )
    if rss_match is None:
        raise RuntimeError("GNU time did not report peak RSS")
    peak_rss_mib = int(rss_match.group(1)) / 1024.0
    model_bytes = model.stat().st_size
    model_mib = model_bytes / (1024.0 * 1024.0)
    model_sha = sha256_file(model)
    cli_sha = sha256_file(cli)

    fields = [
        "sample_id", "prediction", "model_id", "model_revision", "model_license",
        "quantization", "latency_ms", "real_time_factor", "model_size_mb",
        "rss_mb_observed_max", "error",
    ]
    csv_path = output_dir / f"{args.quantization.lower()}_predictions.csv"
    totals = {"word_errors": 0, "word_count": 0, "char_errors": 0, "char_count": 0}
    latency_values: list[float] = []
    rtf_values: list[float] = []
    audio_seconds = 0.0
    empty_predictions = 0
    per_language: dict[str, dict[str, int]] = {}

    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for ref in refs:
            sample_id = ref["sample_id"]
            prediction_row = predictions[sample_id]
            hypothesis = str(prediction_row.get("text") or "")
            error = str(prediction_row.get("error") or "")
            if error:
                raise RuntimeError(f"Model inference error for {sample_id}: {error}")
            if not hypothesis.strip():
                empty_predictions += 1

            counts = error_counts(str(ref["text"]), hypothesis)
            for key in totals:
                totals[key] += counts[key]
            lang_bucket = per_language.setdefault(
                str(ref.get("language", "unknown")),
                {"samples": 0, "word_errors": 0, "word_count": 0, "char_errors": 0, "char_count": 0},
            )
            lang_bucket["samples"] += 1
            for key in totals:
                lang_bucket[key] += counts[key]

            duration = float(ref.get("duration_seconds") or 0.0)
            audio_seconds += duration
            components = [
                float(prediction_row.get("mel_ms") or 0.0),
                float(prediction_row.get("encode_ms") or 0.0),
                float(prediction_row.get("decode_ms") or 0.0),
            ]
            latency_ms = sum(components)
            if latency_ms <= 0:
                raise RuntimeError(f"Missing or invalid timing for {sample_id}")
            rtf = latency_ms / max(duration * 1000.0, 1e-9)
            latency_values.append(latency_ms)
            rtf_values.append(rtf)
            writer.writerow({
                "sample_id": sample_id,
                "prediction": hypothesis,
                "model_id": args.model_id,
                "model_revision": args.model_revision,
                "model_license": args.model_license,
                "quantization": args.quantization,
                "latency_ms": round(latency_ms, 3),
                "real_time_factor": round(rtf, 6),
                "model_size_mb": round(model_mib, 3),
                "rss_mb_observed_max": round(peak_rss_mib, 3),
                "error": "",
            })

    sequence_sha = hashlib.sha256(
        "\n".join(row["sample_id"] for row in refs).encode()
    ).hexdigest()
    report = {
        "model_id": args.model_id,
        "model_revision": args.model_revision,
        "source_model_revision": args.source_model_revision,
        "model_license_declared": args.model_license,
        "quantization": args.quantization,
        "runtime": "transcribe.cpp v0.5.2 CPU",
        "runtime_source_revision": args.runtime_source_revision,
        "runtime_cli_sha256": cli_sha,
        "model_file": model.name,
        "model_file_sha256": model_sha,
        "model_file_bytes": model_bytes,
        "model_size_mib": round(model_mib, 3),
        "device": "CPU",
        "threads": args.threads,
        "precision": args.quantization,
        "dataset": "google/fleurs hi_in",
        "dataset_revision": "70bb2e84b976b7e960aa89f1c648e09c59f894dd",
        "sample_id_sequence_sha256": sequence_sha,
        "evaluated_samples": len(refs),
        "reference_samples": len(refs),
        "missing_predictions": len(missing),
        "unknown_prediction_ids": 0,
        "complete_coverage": True,
        "inference_errors": 0,
        "empty_predictions": empty_predictions,
        "wer": totals["word_errors"] / max(1, totals["word_count"]),
        "cer": totals["char_errors"] / max(1, totals["char_count"]),
        "word_errors": totals["word_errors"],
        "reference_words": totals["word_count"],
        "char_errors": totals["char_errors"],
        "reference_graphemes": totals["char_count"],
        "speaker_bootstrap_confidence_intervals": None,
        "speaker_independence_verified": False,
        "latency_ms_p50": statistics.median(latency_values) if latency_values else None,
        "latency_ms_p95": percentile(latency_values, 0.95),
        "real_time_factor_median": statistics.median(rtf_values) if rtf_values else None,
        "overall_real_time_factor": sum(latency_values) / max(audio_seconds * 1000.0, 1e-9),
        "process_peak_rss_mib": round(peak_rss_mib, 3),
        "model_load_ms": header.get("load_ms") if header else None,
        "process_wall_seconds": round(wall_seconds, 3),
        "audio_seconds": round(audio_seconds, 3),
        "audio_hours": round(audio_seconds / 3600.0, 5),
        "per_language": {
            lang: {
                "samples": values["samples"],
                "wer": values["word_errors"] / max(1, values["word_count"]),
                "cer": values["char_errors"] / max(1, values["char_count"]),
                "word_errors": values["word_errors"],
                "reference_words": values["word_count"],
                "char_errors": values["char_errors"],
                "reference_graphemes": values["char_count"],
            }
            for lang, values in sorted(per_language.items())
        },
        "normalization": "SOVEREIGN evaluator: NFC + whitespace collapse + casefold/punctuation-symbol removal for WER/CER; grapheme-based CER; original script retained",
        "timing_boundary": "transcribe.cpp per-clip mel + encoder + decoder timings; excludes process/model load, WAV file read and CSV writing",
        "output_csv": str(csv_path),
        "raw_runtime_jsonl": str(raw_jsonl),
        "stderr_log": str(stderr_log),
        "model_card_notes": [
            "SraVaani 1.0 has no language token; runtime auto-detects language and emits native script.",
            "The conversion model card notes punctuation is omitted and numbers are written as words; this can affect normalized WER/CER.",
            "Published 7.8% Hindi FLEURS result is a 9-clip phone spot-check, not a directly comparable 200-clip benchmark.",
        ],
    }
    report_path = output_dir / f"{args.quantization.lower()}_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
