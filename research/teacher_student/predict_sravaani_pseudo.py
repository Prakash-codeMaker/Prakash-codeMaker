from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np
import soundfile as sf


EXPECTED_MODEL_SHA256 = "5d0214e174bdf30a8f67286e5beea625d2e80f636587c2d64695ea1b8812f778"
EXPECTED_RUNTIME_SHA256 = "3e77eb6950d8230be94150ea0306a280f736e4c9eba769b821ba25a248d9fc33"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_jsonl(path: Path) -> list[dict]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    ids = [str(row.get("sample_id") or "") for row in rows]
    if not ids or any(not sample_id for sample_id in ids):
        raise ValueError("Manifest must contain non-empty sample_id fields")
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate sample IDs in audio manifest")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Create SraVaani 1.0 Q5_K_M pseudo transcripts for train-only Hindi audio."
    )
    parser.add_argument("--cli", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--model-id", default="V3SPER/sravaani-1.0-gguf")
    parser.add_argument("--model-revision", required=True)
    parser.add_argument("--source-model-revision", default="a7254684e699e464fb70d10ad301e28fa0330cad")
    parser.add_argument("--runtime-source-revision", default="af4ea6d44ebf23ab6b70b6d698b8bb50d2ec3982")
    parser.add_argument("--model-license", default="MIT")
    parser.add_argument("--output", required=True)
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--skip-hash-check", action="store_true")
    args = parser.parse_args()

    cli, model, manifest = Path(args.cli).resolve(), Path(args.model).resolve(), Path(args.manifest).resolve()
    if not cli.is_file() or not model.is_file():
        raise FileNotFoundError("transcribe-cli or SraVaani GGUF file is missing")
    if args.model_license.lower() != "mit":
        raise RuntimeError("SraVaani model card no longer declares the expected MIT license")
    cli_sha = sha256_file(cli)
    model_sha = sha256_file(model)
    if not args.skip_hash_check:
        if cli_sha != EXPECTED_RUNTIME_SHA256:
            raise RuntimeError(f"transcribe.cpp CLI SHA-256 mismatch: {cli_sha}")
        if model_sha != EXPECTED_MODEL_SHA256:
            raise RuntimeError(f"SraVaani Q5_K_M SHA-256 mismatch: {model_sha}")

    rows = read_jsonl(manifest)
    for row in rows:
        if str(row.get("text") or "").strip():
            raise ValueError(f"Refusing to pseudo-label human-labelled audio: {row['sample_id']}")
        if str(row.get("source_split") or "") not in {"train_audio_only_no_transcript", "train_audio_only"}:
            raise ValueError(f"Only train-side audio-only rows are allowed: {row.get('source_split')!r}")
        if not Path(row["audio_path"]).is_file():
            raise FileNotFoundError(row["audio_path"])

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    failures: list[dict] = []
    emitted: dict[str, dict] = {}

    with tempfile.TemporaryDirectory(prefix="sovereign-sravaani-") as tmp:
        temp_root = Path(tmp)
        wav_root = temp_root / "wav"
        wav_root.mkdir()
        path_to_row: dict[str, dict] = {}
        paths: list[str] = []
        conversion_seconds = 0.0
        for index, row in enumerate(rows, start=1):
            started = time.perf_counter()
            source = Path(row["audio_path"])
            audio, sample_rate = sf.read(source, dtype="float32", always_2d=True)
            if sample_rate != 16_000 or audio.shape[1] != 1:
                raise ValueError(
                    f"Expected mono 16 kHz audio for {row['sample_id']}; "
                    f"got {sample_rate} Hz/{audio.shape[1]} channels"
                )
            waveform = np.asarray(audio[:, 0], dtype=np.float32)
            if waveform.size == 0 or not np.isfinite(waveform).all():
                raise ValueError(f"Empty/non-finite audio: {row['sample_id']}")
            wav = wav_root / f"{index:05d}_{row['sample_id']}.wav"
            sf.write(wav, waveform, sample_rate, subtype="PCM_16", format="WAV")
            absolute = str(wav.resolve())
            path_to_row[absolute] = row
            paths.append(absolute)
            conversion_seconds += time.perf_counter() - started

        batch = temp_root / "batch.txt"
        batch.write_text("".join(path + "\n" for path in paths), encoding="utf-8")
        stderr_path = temp_root / "stderr.log"
        stdout_path = temp_root / "stdout.jsonl"
        command = [
            "/usr/bin/time", "-v", str(cli),
            "--model", str(model),
            "--batch", str(batch),
            "--batch-jsonl",
            "--batch-size", "1",
            "--threads", str(args.threads),
            "--backend", "cpu",
            "--timestamps", "none",
            "--quiet",
        ]
        started = time.perf_counter()
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        inference_seconds = time.perf_counter() - started
        stdout_path.write_text(completed.stdout, encoding="utf-8")
        stderr_path.write_text(completed.stderr, encoding="utf-8")
        if completed.returncode != 0:
            raise RuntimeError(
                f"transcribe-cli exited {completed.returncode}: {completed.stderr[-4000:]}"
            )

        header = None
        for line_number, line in enumerate(completed.stdout.splitlines(), start=1):
            if not line.strip():
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"Non-JSON CLI output line {line_number}: {line[:250]!r}") from exc
            if item.get("type") == "batch_header":
                if header is not None:
                    raise RuntimeError("Duplicate SraVaani batch header")
                header = item
                continue
            file_path = str(Path(item.get("file") or "").resolve())
            base = path_to_row.get(file_path)
            if base is None:
                raise RuntimeError(f"Unexpected audio path from SraVaani CLI: {file_path}")
            sample_id = base["sample_id"]
            if sample_id in emitted:
                raise RuntimeError(f"Duplicate SraVaani prediction: {sample_id}")
            error = str(item.get("error") or "")
            if error:
                failures.append({"sample_id": sample_id, "error": error[:500]})
            transcript = str(item.get("text") or "").strip()
            emitted[sample_id] = {
                "sample_id": sample_id,
                "prediction": transcript,
                "teacher_id": args.model_id,
                "teacher_revision": args.model_revision,
                "source_model_revision": args.source_model_revision,
                "runtime_source_revision": args.runtime_source_revision,
                "teacher_license": args.model_license,
                "teacher_family": "sravaani_fastconformer_tdt",
                "audio_sha256": base.get("audio_sha256"),
                "model_sha256": model_sha,
                "runtime_cli_sha256": cli_sha,
            }

    missing = sorted({row["sample_id"] for row in rows} - set(emitted))
    if missing:
        failures.extend({"sample_id": sid, "error": "missing CLI prediction"} for sid in missing)
    if failures or len(emitted) != len(rows):
        raise RuntimeError(
            f"Incomplete SraVaani teacher output: {len(emitted)}/{len(rows)}; failures={len(failures)}"
        )

    output.write_text(
        "".join(json.dumps(emitted[row["sample_id"]], ensure_ascii=False) + "\n" for row in rows),
        encoding="utf-8",
    )
    rss_match = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", completed.stderr)
    report = {
        "model_id": args.model_id,
        "model_revision": args.model_revision,
        "source_model_revision": args.source_model_revision,
        "runtime_source_revision": args.runtime_source_revision,
        "model_license_declared": args.model_license,
        "model_sha256": model_sha,
        "runtime_cli_sha256": cli_sha,
        "input_records": len(rows),
        "predictions_written": len(emitted),
        "inference_failures": len(failures),
        "empty_predictions": sum(not bool(item["prediction"]) for item in emitted.values()),
        "conversion_seconds": round(conversion_seconds, 3),
        "inference_seconds": round(inference_seconds, 3),
        "model_load_ms": header.get("load_ms") if header else None,
        "process_peak_rss_mib": (int(rss_match.group(1)) / 1024.0) if rss_match else None,
        "device": "CPU",
        "threads": args.threads,
        "dataset_usage": "Common Voice Hindi train audio-only rows",
        "test_references_read": False,
        "warning": "SraVaani transcripts are fallible teacher predictions, not human labels or calibrated confidence.",
        "output": str(output),
        "stderr_tail": completed.stderr[-1000:],
    }
    output.with_suffix(".report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
