"""Build an exploratory single-recording NanoTracker X-force spectrum."""

from __future__ import annotations

import argparse
import array
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np

from cellvibe.modalities.acoustic import ModalityValidationError
from cellvibe.modalities.jpk_nanotracker import read_jpk_nanotracker_text
from cellvibe.modalities.nanotracker_spectrum import compute_x_force_periodogram


def read_time_and_xforce(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with path.open("rb") as handle:
        prefix = handle.read(4)
    encoding = "utf-16" if prefix.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"

    columns: list[str] | None = None
    units: list[str] | None = None
    time_values = array.array("d")
    force_values = array.array("d")

    with path.open("r", encoding=encoding, newline="") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith("#"):
                if columns is None and stripped[1:].strip().startswith("columns:"):
                    columns = stripped.split(":", 1)[1].split()
                if units is None and stripped[1:].strip().startswith("units:"):
                    units = stripped.split(":", 1)[1].split()
                continue
            if columns is None or units is None:
                raise ModalityValidationError("Missing JPK columns or units header")
            if "time" not in columns or "xSignal1" not in columns:
                raise ModalityValidationError("JPK export must contain time and xSignal1 columns")
            time_index = columns.index("time")
            force_index = columns.index("xSignal1")
            if units[time_index].lower() != "s" or units[force_index] != "N":
                raise ModalityValidationError(
                    "Expected time in seconds and xSignal1 in newtons for this analysis"
                )
            fields = stripped.split()
            if len(fields) != len(columns):
                raise ModalityValidationError(
                    f"Line {line_number}: expected {len(columns)} values, found {len(fields)}"
                )
            try:
                time_value = float(fields[time_index])
                force_value = float(fields[force_index])
            except ValueError as exc:
                raise ModalityValidationError(
                    f"Line {line_number}: time or xSignal1 is not numeric"
                ) from exc
            if not np.isfinite(time_value) or not np.isfinite(force_value):
                raise ModalityValidationError(
                    f"Line {line_number}: non-finite time or xSignal1 value"
                )
            time_values.append(time_value)
            force_values.append(force_value)

    return np.frombuffer(time_values, dtype=np.float64), np.frombuffer(force_values, dtype=np.float64)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate a single-recording Hann-windowed periodogram for the JPK xSignal1 force channel."
    )
    parser.add_argument("file", type=Path)
    parser.add_argument("--output", type=Path, default=Path("nanotracker_spectrum.json"))
    parser.add_argument("--max-peaks", type=int, default=20)
    args = parser.parse_args()

    try:
        if args.output.resolve() == args.file.resolve():
            raise ModalityValidationError("Output path must differ from source file")
        summary = read_jpk_nanotracker_text(args.file)
        times, x_force = read_time_and_xforce(args.file)
        result = compute_x_force_periodogram(times, x_force, max_peaks=args.max_peaks)
        digest = hashlib.sha256()
        with args.file.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        report = {
            "source_filename": args.file.name,
            "source_size_bytes": args.file.stat().st_size,
            "source_sha256": digest.hexdigest(),
            "instrument": summary.instrument,
            "source_software": summary.source_software,
            "declared_point_count": summary.declared_point_count,
            "parsed_point_count": summary.actual_point_count,
            "timebase_warnings": list(summary.warnings),
            "xSignal1_unit": summary.units[summary.columns.index("xSignal1")],
            "periodogram": result,
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (ModalityValidationError, OSError, ValueError) as exc:
        print(f"cellvibe-nanotracker-spectrum: {exc}", file=sys.stderr)
        return 2

    print(json.dumps({
        "filename": report["source_filename"],
        "points": result["sample_count"],
        "sample_rate_hz": result["estimated_sampling_rate_hz"],
        "frequency_resolution_hz": result["frequency_resolution_hz"],
        "top_peak": result["top_local_peaks"][0] if result["top_local_peaks"] else None,
        "output": str(args.output),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
