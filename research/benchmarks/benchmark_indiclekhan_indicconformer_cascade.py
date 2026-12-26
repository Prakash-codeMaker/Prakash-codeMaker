from __future__ import annotations

import argparse
import hashlib
import json
import resource
import statistics
import sys
import time
import unicodedata
from pathlib import Path

import numpy as np
import regex
import soundfile as sf

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from research.serving.session_engine import (
    SessionConfig,
    SessionJournal,
    SherpaOfflineCTCBackend,
    SherpaOnlineTransducerBackend,
    StreamingSessionManager,
)


EXPECTED_TEST_IDS_SHA256 = "8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911"


def file_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", str(text or "")).casefold()


def normalize_for_scoring(text: str) -> str:
    out = []
    for char in normalize(text):
        category = unicodedata.category(char)
        out.append(" " if category.startswith(("P", "S")) else char)
    return " ".join("".join(out).split())


def graphemes(text: str) -> list[str]:
    return [unit for unit in regex.findall(r"\X", normalize_for_scoring(text)) if not unit.isspace()]


def edit_distance(reference: list[str], hypothesis: list[str]) -> int:
    if len(reference) < len(hypothesis):
        reference, hypothesis = hypothesis, reference
    previous = list(range(len(hypothesis) + 1))
    for i, left in enumerate(reference, start=1):
        current = [i]
        for j, right in enumerate(hypothesis, start=1):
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
    return {
        "word_errors": edit_distance(ref.split(), hyp.split()),
        "word_count": len(ref.split()),
        "char_errors": edit_distance(graphemes(ref), graphemes(hyp)),
        "char_count": len(graphemes(ref)),
    }


def read_manifest(path: Path) -> list[dict]:
    rows = [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    ids = [str(row.get("sample_id") or "") for row in rows]
    if len(rows) != 200 or len(set(ids)) != len(ids):
        raise RuntimeError(f"Expected 200 unique FLEURS rows, got {len(rows)}")
    digest = hashlib.sha256("\n".join(ids).encode()).hexdigest()
    if digest != EXPECTED_TEST_IDS_SHA256:
        raise RuntimeError(f"FLEURS sample-ID order mismatch: {digest}")
    return rows


def percentile(values: list[float], pct: float) -> float:
    return float(np.percentile(np.asarray(values, dtype=np.float64), pct))


def run_cascade(
    *,
    variant: str,
    chunk_ms: int,
    rows: list[dict],
    model_variant: str | None = None,
    online_root: Path,
    offline_model: Path,
    offline_tokens: Path,
    offline_model_revision: str,
    output_dir: Path,
    threads: int,
) -> dict:
    online_dir = online_root / (model_variant or variant)
    online_files = [
        online_dir / "encoder.int8.onnx",
        online_dir / "decoder.int8.onnx",
        online_dir / "joiner-hi.int8.onnx",
        online_dir / "tokens.txt",
    ]
    for path in online_files:
        if not path.is_file():
            raise FileNotFoundError(path)
    if file_digest(offline_model) != "00da0b531b40ca5e85047d228be4737d3d2b2a7c3b02cb47b43c74a512a7db3e":
        raise RuntimeError("IndicConformer ONNX SHA-256 mismatch")
    if file_digest(offline_tokens) != "152e58dc9469feb8f74fb006245616ad7cd91b3f7a5ace72ec53f970db10c981":
        raise RuntimeError("IndicConformer token SHA-256 mismatch")

    online_backend = SherpaOnlineTransducerBackend(
        encoder_path=str(online_files[0]),
        decoder_path=str(online_files[1]),
        joiner_path=str(online_files[2]),
        tokens_path=str(online_files[3]),
        threads=threads,
        tail_padding_seconds=1.0,
    )
    final_backend = SherpaOfflineCTCBackend(
        model_path=str(offline_model),
        tokens_path=str(offline_tokens),
        threads=threads,
    )
    online_bytes = sum(path.stat().st_size for path in online_files)
    offline_bytes = offline_model.stat().st_size + offline_tokens.stat().st_size
    model_size_mib = (online_bytes + offline_bytes) / (1024 * 1024)

    journal = SessionJournal(":memory:")
    manager = StreamingSessionManager(
        online_backend,
        journal,
        SessionConfig(
            sample_rate=16_000,
            max_chunk_seconds=0.8,
            max_utterance_seconds=30.0,
            max_session_seconds=8 * 60 * 60,
            max_active_sessions=1,
        ),
        final_backend=final_backend,
    )

    totals = {
        "online_word_errors": 0,
        "online_word_count": 0,
        "online_char_errors": 0,
        "online_char_count": 0,
        "final_word_errors": 0,
        "final_word_count": 0,
        "final_char_errors": 0,
        "final_char_count": 0,
    }
    first_partial_compute: list[float] = []
    estimated_first_token: list[float] = []
    online_finalize_latencies: list[float] = []
    offline_refine_latencies: list[float] = []
    total_finalize_latencies: list[float] = []
    total_clip_wall: list[float] = []
    audio_seconds = 0.0
    prediction_rows: list[dict] = []

    try:
        chunk_samples = int(16_000 * chunk_ms / 1000)
        for index, row in enumerate(rows, start=1):
            audio, sample_rate = sf.read(
                row["audio_path"],
                dtype="float32",
                always_2d=True,
            )
            if sample_rate != 16_000 or audio.shape[1] != 1:
                raise RuntimeError(
                    f"Expected mono 16 kHz audio for {row['sample_id']}, got {sample_rate}/{audio.shape[1]}"
                )
            waveform = np.ascontiguousarray(audio[:, 0], dtype=np.float32)
            if waveform.size == 0 or not np.isfinite(waveform).all():
                raise RuntimeError(f"Invalid audio for {row['sample_id']}")

            sid = str(row["sample_id"])
            manager.create_session(sid)
            first_compute_ms = None
            first_estimated_ms = None
            online_final = ""
            refined_final = ""
            start = time.perf_counter()
            sequence = 0

            for offset in range(0, waveform.size, chunk_samples):
                chunk = waveform[offset: offset + chunk_samples]
                end = offset + chunk_samples >= waveform.size
                result = manager.push_chunk(
                    sid,
                    sequence,
                    chunk,
                    sample_rate=16_000,
                    end_of_utterance=end,
                )
                if first_compute_ms is None and result.get("partial_text"):
                    first_compute_ms = float(result.get("partial_latency_ms") or 0.0)
                    elapsed_audio_ms = min(
                        waveform.size,
                        offset + chunk.size,
                    ) / 16.0
                    # Include every earlier chunk's processing time, not just the
                    # call that happened to emit the first non-empty hypothesis.
                    first_estimated_ms = elapsed_audio_ms + (time.perf_counter() - start) * 1000.0
                sequence += 1
                if end:
                    online_final = str(result.get("online_final_text") or "")
                    refined_final = str(result.get("final_text") or "")
                    online_finalize = float(result.get("online_finalize_latency_ms") or 0.0)
                    offline_refine = float(result.get("final_refine_latency_ms") or 0.0)
                    total_finalize = float(result.get("final_latency_ms") or 0.0)

            clip_wall_ms = (time.perf_counter() - start) * 1000.0
            duration = float(row.get("duration_seconds") or (waveform.size / 16_000))
            audio_seconds += duration
            online_counts = error_counts(str(row["text"]), online_final)
            final_counts = error_counts(str(row["text"]), refined_final)
            for key, value in online_counts.items():
                totals["online_" + key] += value
            for key, value in final_counts.items():
                totals["final_" + key] += value

            if first_compute_ms is not None:
                first_partial_compute.append(first_compute_ms)
                estimated_first_token.append(first_estimated_ms or 0.0)
            online_finalize_latencies.append(online_finalize)
            offline_refine_latencies.append(offline_refine)
            total_finalize_latencies.append(total_finalize)
            total_clip_wall.append(clip_wall_ms)
            prediction_rows.append({
                "sample_id": sid,
                "reference": row["text"],
                "online_final": online_final,
                "refined_final": refined_final,
                "estimated_first_token_ms": round(first_estimated_ms, 3) if first_estimated_ms is not None else None,
                "online_finalize_ms": round(online_finalize, 3),
                "offline_refine_ms": round(offline_refine, 3),
                "total_finalize_ms": round(total_finalize, 3),
                "clip_compute_wall_ms": round(clip_wall_ms, 3),
                "audio_seconds": round(duration, 4),
            })
            manager.close_session(sid, flush=False)

            if index == 1 or index % 25 == 0 or index == len(rows):
                print(json.dumps({
                    "variant": variant,
                    "completed": index,
                    "total": len(rows),
                    "first_partial_count": len(first_partial_compute),
                }), flush=True)
    finally:
        journal.close()

    output_dir.mkdir(parents=True, exist_ok=True)
    predictions_path = output_dir / f"hybrid_{variant}_predictions.jsonl"
    predictions_path.write_text(
        "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in prediction_rows),
        encoding="utf-8",
    )
    rss_mib = float(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) / 1024.0

    report = {
        "variant": variant,
        "chunk_duration_ms": chunk_ms,
        "online_model_variant": model_variant or variant,
        "streaming_model": "Henil1/indic-lekhan",
        "streaming_model_revision": "d13a34654cf84f5db266d3e36737f9f22e1183f4",
        "streaming_model_license": "CC-BY-4.0",
        "final_model": "daxpatel235/sherpa-onnx-indicconformer-hi-ctc-int8",
        "final_model_revision": "a8ffc1367991f55519533c4f83f5bc383a7a35a4",
        "final_model_license": "MIT model-card declaration",
        "final_model_base": "ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large",
        "final_model_sha256": file_digest(offline_model),
        "final_tokens_sha256": file_digest(offline_tokens),
        "streaming_model_files": {
            str(path.name): {"bytes": path.stat().st_size, "sha256": file_digest(path)}
            for path in online_files
        },
        "combined_model_size_mib": round(model_size_mib, 3),
        "peak_process_rss_mib": round(rss_mib, 3),
        "device": "CPU",
        "threads": threads,
        "dataset": "google/fleurs hi_in",
        "dataset_revision": "70bb2e84b976b7e960aa89f1c648e09c59f894dd",
        "sample_id_sequence_sha256": EXPECTED_TEST_IDS_SHA256,
        "evaluated_samples": len(prediction_rows),
        "online_final_wer": totals["online_word_errors"] / max(1, totals["online_word_count"]),
        "online_final_cer": totals["online_char_errors"] / max(1, totals["online_char_count"]),
        "refined_final_wer": totals["final_word_errors"] / max(1, totals["final_word_count"]),
        "refined_final_cer": totals["final_char_errors"] / max(1, totals["final_char_count"]),
        "p50_estimated_first_token_ms": percentile(estimated_first_token, 50),
        "p95_estimated_first_token_ms": percentile(estimated_first_token, 95),
        "p50_online_finalize_ms": percentile(online_finalize_latencies, 50),
        "p95_online_finalize_ms": percentile(online_finalize_latencies, 95),
        "p50_offline_refine_ms": percentile(offline_refine_latencies, 50),
        "p95_offline_refine_ms": percentile(offline_refine_latencies, 95),
        "p50_total_finalize_ms": percentile(total_finalize_latencies, 50),
        "p95_total_finalize_ms": percentile(total_finalize_latencies, 95),
        "p50_clip_compute_wall_ms": percentile(total_clip_wall, 50),
        "p95_clip_compute_wall_ms": percentile(total_clip_wall, 95),
        "overall_compute_rtf": sum(total_clip_wall) / max(1.0, audio_seconds * 1000.0),
        "timing_note": "Audio chunks are fed immediately rather than wall-clock paced; estimated first token adds cumulative audio-arrival time to total per-utterance processing elapsed up to the first partial, including all preceding chunks; no network buffering included.",
        "audio_persisted": False,
        "prediction_file": str(predictions_path),
        "interpretation": "Online model provides initial/final streaming transcript; offline IndicConformer rewrites the final transcript at end-of-utterance. This is a two-stage cascade benchmark, not a SOVEREIGN-trained result.",
    }
    (output_dir / f"hybrid_{variant}_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    return report


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    return float(np.percentile(np.asarray(values, dtype=np.float64), pct))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--online-model-root", required=True)
    parser.add_argument("--offline-model", required=True)
    parser.add_argument("--offline-tokens", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--threads", type=int, default=2)
    args = parser.parse_args()

    rows = read_manifest(Path(args.manifest))
    reports = {}
    profiles = (
        ("160ms", 160, "320ms"),
        ("320ms", 320, "320ms"),
        ("640ms", 640, "640ms"),
    )
    for variant, chunk_ms, model_variant in profiles:
        reports[variant] = run_cascade(
            variant=variant,
            chunk_ms=chunk_ms,
            model_variant=model_variant,
            rows=rows,
            online_root=Path(args.online_model_root),
            offline_model=Path(args.offline_model),
            offline_tokens=Path(args.offline_tokens),
            offline_model_revision="a8ffc1367991f55519533c4f83f5bc383a7a35a4",
            output_dir=Path(args.output_dir),
            threads=args.threads,
        )
    comparison = {
        "variants": reports,
        "recommended_streaming_profile": (
            "Choose 160ms only if it materially improves measured first-token latency without reducing coverage or worsening WER; otherwise use 320ms when first-token speed matters and 640ms only when its lower compute RTF is more valuable."
        ),
        "warning": "Offline refinement is not instantaneous; report online partial/first-token latency and final-refinement latency separately.",
    }
    (Path(args.output_dir) / "hybrid_comparison.json").write_text(
        json.dumps(comparison, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(comparison, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
