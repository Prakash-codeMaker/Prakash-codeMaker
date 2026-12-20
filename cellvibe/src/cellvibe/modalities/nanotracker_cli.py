"""CLI for read-only JPK NanoTracker 2 optical-tweezers text exports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cellvibe.modalities.acoustic import ModalityValidationError
from cellvibe.modalities.jpk_nanotracker import read_jpk_nanotracker_text


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect a JPK NanoTracker 2 TEXT EXPORT. Preserves native units and "
            "writes descriptive metadata/statistics only."
        )
    )
    parser.add_argument("file", type=Path, help="JPK NanoTracker 2 text export")
    parser.add_argument(
        "--time-column",
        default="time",
        help="Declared elapsed-time column (default: time)",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("cellvibe_nanotracker_qc.json"),
        help="JSON report path",
    )
    args = parser.parse_args()

    try:
        if args.output.resolve() == args.file.resolve():
            raise ModalityValidationError(
                "Output path must differ from source file; raw data are never overwritten"
            )
        report = read_jpk_nanotracker_text(args.file, time_column=args.time_column)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report.to_dict(), indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (ModalityValidationError, OSError) as exc:
        print(f"cellvibe-nanotracker-inspect: {exc}", file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "filename": report.source_filename,
                "point_count": report.actual_point_count,
                "estimated_sampling_rate_hz": report.estimated_sampling_rate_hz,
                "warnings": list(report.warnings),
                "output": str(args.output),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
