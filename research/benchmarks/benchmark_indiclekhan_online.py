from __future__ import annotations

import argparse
import hashlib
import json
import math
import resource
import statistics
import time
import unicodedata
from pathlib import Path

import numpy as np
import regex
import sherpa_onnx
import soundfile as sf


EXPECTED_TEST_IDS_SHA256 = "8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911"


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", str(text or ""))


def normalize_for_scoring(text: str) -> str:
    text = normalize(text).casefold()
    out = []
    for char in text:
        category = unicodedata.category(char)
        out.append(" " if category.startswith(("P", "S")) else char)
    return " ".join("".join(out).split())


def graphemes(text: str) -> list[str]:
    return regex.findall(r"\X", normalize(text))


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
    ref = normalize_for_scoring(reference)
    hyp = normalize_for_scoring(hypothesis)
    ref_words, hyp_words = ref.split(), hyp.split()
    ref_chars = [x for x in graphemes(ref) if not x.isspace()]
    hyp_chars = [x for x in graphemes(hyp) if not x.isspace()]
    return {
        "word_errors": edit_distance(ref_words, hyp_words),
        "word_count": len(ref_words),
        "char_errors": edit_distance(ref_chars, hyp_chars),
        "char_count": len(ref_chars),
    }


def strip_language_tokens(text: str) -> str:
    import re
    return re.sub(r"<(?:hi|ta|te|ur)>", "", str(text or "")).strip()


def read_manifest(path: Path) -> list[dict]:
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(rows) != 200:
        raise RuntimeError(f"Expected 200 FLEURS test samples, got {len(rows)}")
    ids = [str(row.get("sample_id") or "") for row in rows]
    if len(ids) != len(set(ids)):
        raise RuntimeError("Duplicate sample IDs in FLEURS test manifest")
    actual = hashlib.sha256("\n".join(ids).encode()).hexdigest()
    if actual != EXPECTED_TEST_IDS_SHA256:
        raise RuntimeError(f"FLEURS sample-ID sequence mismatch: {actual}")
    return rows


def run_variant(
    *,
    variant: str,
    manifest: list[dict],
    model_dir: Path,
    revision: str,
    num_threads: int,
    chunk_ms: int,
    output_dir: Path,
) -> dict:
    encoder = model_dir / "encoder.int8.onnx"
    decoder = model_dir / "decoder.int8.onnx"
    joiner = model_dir / "joiner-hi.int8.onnx"
    tokens = model_dir / "tokens.txt"
    for path in (encoder, decoder, joiner, tokens):
        if not path.is_file():
            raise FileNotFoundError(f"Missing {variant} file: {path}")

    file_meta = {
        path.name: {"bytes": path.stat().st_size, "sha256": digest(path)}
        for path in (encoder, decoder, joiner, tokens)
    }
    model_bytes = sum(item["bytes"] for item in file_meta.values())
    recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
        tokens=str(tokens),
        encoder=str(encoder),
        decoder=str(decoder),
        joiner=str(joiner),
        num_threads=num_threads,
        sample_rate=16_000,
        feature_dim=80,
        decoding_method="greedy_search",
        enable_endpoint_detection=False,
        provider="cpu",
    )

    chunk_samples = int(16_000 * chunk_ms / 1000)
    totals = {"word_errors": 0, "word_count": 0, "char_errors": 0, "char_count": 0}
    rows_out: list[dict] = []
    clip_latencies: list[float] = []
    first_partial_latencies: list[float] = []
    final_flush_latencies: list[float] = []
    audio_seconds = 0.0
    failures: list[dict] = []
    empty_predictions = 0

    for index, row in enumerate(manifest, start=1):
        sample_id = row["sample_id"]
        waveform, sample_rate = sf.read(
            row["audio_path"], dtype="float32", always_2d=False
        )
        waveform = np.asarray(waveform, dtype=np.float32)
        if waveform.ndim != 1:
            raise RuntimeError(f"Expected mono waveform for {sample_id}, got {waveform.shape}")
        if sample_rate != 16_000:
            raise RuntimeError(f"Expected 16 kHz audio for {sample_id}, got {sample_rate}")
        if waveform.size == 0 or not np.isfinite(waveform).all():
            raise RuntimeError(f"Empty or invalid audio for {sample_id}")

        stream = recognizer.create_stream()
        started = time.perf_counter()
        first_partial_ms = None
        last_partial = ""
        for offset in range(0, waveform.size, chunk_samples):
            chunk = waveform[offset : offset + chunk_samples]
            stream.accept_waveform(16_000, np.ascontiguousarray(chunk))
            while recognizer.is_ready(stream):
                recognizer.decode_stream(stream)
            partial = strip_language_tokens(recognizer.get_result(stream))
            if partial and first_partial_ms is None:
                first_partial_ms = (time.perf_counter() - started) * 1000.0
            last_partial = partial

        # One second of trailing silence follows the model card's documented
        # endpoint/finalization pattern; it is included in flush latency.
        flush_started = time.perf_counter()
        stream.accept_waveform(16_000, np.zeros(16_000, dtype=np.float32))
        stream.input_finished()
        while recognizer.is_ready(stream):
            recognizer.decode_stream(stream)
        final_text = strip_language_tokens(recognizer.get_result(stream))
        flush_ms = (time.perf_counter() - flush_started) * 1000.0
        elapsed_ms = (time.perf_counter() - started) * 1000.0
        duration = float(row.get("duration_seconds") or (waveform.size / 16_000))
        counts = error_counts(str(row["text"]), final_text)
        for key in totals:
            totals[key] += counts[key]
        audio_seconds += duration
        clip_latencies.append(elapsed_ms)
        final_flush_latencies.append(flush_ms)
        if first_partial_ms is not None:
            first_partial_latencies.append(first_partial_ms)
        if not final_text:
            empty_predictions += 1
        rows_out.append({
            "sample_id": sample_id,
            "reference": row["text"],
            "prediction": final_text,
            "partial_at_first_output_ms": round(first_partial_ms, 3) if first_partial_ms is not None else None,
            "final_flush_ms": round(flush_ms, 3),
            "clip_wall_ms": round(elapsed_ms, 3),
            "audio_seconds": round(duration, 4),
        })
        if index == 1 or index % 25 == 0 or index == len(manifest):
            print(json.dumps({
                "variant": variant,
                "completed": index,
                "total": len(manifest),
                "first_partials": len(first_partial_latencies),
            }), flush=True)

    output_dir.mkdir(parents=True, exist_ok=True)
    predictions_path = output_dir / f"{variant}_predictions.jsonl"
    predictions_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows_out),
        encoding="utf-8",
    )
    process_peak_mib = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0
    report = {
        "model_id": "Henil1/indic-lekhan",
        "model_revision": revision,
        "license_declared": "CC-BY-4.0",
        "variant": variant,
        "chunk_duration_ms": chunk_ms,
        "model_files": file_meta,
        "model_total_bytes": model_bytes,
        "model_total_mib": round(model_bytes / (1024 * 1024), 3),
        "device": "CPU",
        "threads": num_threads,
        "dataset": "google/fleurs hi_in",
        "dataset_revision": "70bb2e84b976b7e960aa89f1c648e09c59f894dd",
        "sample_id_sequence_sha256": EXPECTED_TEST_IDS_SHA256,
        "evaluated_samples": len(rows_out),
        "inference_failures": len(failures),
        "empty_predictions": empty_predictions,
        "wer": totals["word_errors"] / max(1, totals["word_count"]),
        "cer": totals["char_errors"] / max(1, totals["char_count"]),
        "word_errors": totals["word_errors"],
        "reference_words": totals["word_count"],
        "char_errors": totals["char_errors"],
        "reference_graphemes": totals["char_count"],
        "mean_first_partial_compute_ms": statistics.mean(first_partial_latencies) if first_partial_latencies else None,
        "p50_first_partial_compute_ms": float(np.percentile(first_partial_latencies, 50)) if first_partial_latencies else None,
        "p95_first_partial_compute_ms": float(np.percentile(first_partial_latencies, 95)) if first_partial_latencies else None,
        "estimated_first_token_p50_ms": (
            chunk_ms + float(np.percentile(first_partial_latencies, 50))
            if first_partial_latencies else None
        ),
        "estimated_first_token_p95_ms": (
            chunk_ms + float(np.percentile(first_partial_latencies, 95))
            if first_partial_latencies else None
        ),
        "first_partial_timing_boundary": (
            "measured decode compute after the first complete chunk is available; "
            "estimated first-token time adds the configured chunk accumulation time and excludes network buffering"
        ),
        "first_partial_missing_count": len(manifest) - len(first_partial_latencies),
        "p50_final_flush_ms": float(np.percentile(final_flush_latencies, 50)),
        "p95_final_flush_ms": float(np.percentile(final_flush_latencies, 95)),
        "p50_clip_wall_ms": float(np.percentile(clip_latencies, 50)),
        "p95_clip_wall_ms": float(np.percentile(clip_latencies, 95)),
        "overall_real_time_factor": sum(clip_latencies) / max(audio_seconds * 1000.0, 1e-9),
        "process_peak_rss_mib": round(process_peak_mib, 3),
        "streaming_method": "sherpa-onnx online Zipformer transducer; only new chunks fed; 1s tail silence before input_finished",
        "audio_persisted": False,
        "prediction_file": str(predictions_path),
        "warning": "WER/CER uses the same normalization and exact sample IDs as the SOVEREIGN fixed FLEURS CPU comparisons. Model-card streaming WER/CER was measured on IndicVoices validation, not this FLEURS subset.",
    }
    (output_dir / f"{variant}_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model-root", required=True)
    parser.add_argument("--model-revision", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()

    manifest = read_manifest(Path(args.manifest))
    root = Path(args.model_root)
    output = Path(args.output_dir)
    reports = {}
    for variant in ("320ms", "640ms"):
        reports[variant] = run_variant(
            variant=variant,
            manifest=manifest,
            model_dir=root / variant,
            revision=args.model_revision,
            num_threads=args.threads,
            chunk_ms=320 if variant == "320ms" else 640,
            output_dir=output,
        )
    comparison = {
        "model_id": "Henil1/indic-lekhan",
        "model_revision": args.model_revision,
        "variants": reports,
        "recommendation": (
            "Choose 320ms for lower first-partial latency if its WER/RTF tradeoff is acceptable; "
            "choose 640ms if accuracy improves enough to justify later partials."
        ),
        "note": "Neither variant is a SOVEREIGN-trained checkpoint. The model is a CC-BY-4.0 teacher/reference.",
    }
    (output / "comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(comparison, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
