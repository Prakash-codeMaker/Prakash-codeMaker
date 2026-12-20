"""Command-line interface for descriptive CellVibe signal QC."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from cellvibe import __version__
from cellvibe.analysis import SignalValidationError, read_signal_csv, summarise_samples


def sha256_file(path: Path) -> str:
    """Return the SHA-256 digest of a file without changing it."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_report(input_path: Path) -> dict[str, object]:
    """Validate a CSV and construct a scope-labelled descriptive report."""
    samples = read_signal_csv(input_path)
    return {
        "report_schema_version": "1.0",
        "tool": "cellvibe-qc",
        "tool_version": __version__,
        "input": {
            "filename": input_path.name,
            "sha256": sha256_file(input_path),
            "sample_count": len(samples),
        },
        "summary": summarise_samples(samples).to_dict(),
        "scope": {
            "analysis_type": "descriptive_signal_quality_control",
            "biological_interpretation_performed": False,
            "biological_effect_demonstrated": False,
            "synthetic_or_experimental_data": "not_inferred_from_file",
            "limitations": [
                "This report contains descriptive file-level statistics only.",
                "No filtering, normalization, calibration or biological metric is applied.",
                "The report does not establish a cellular response or treatment effect.",
                "Signal units and acquisition validity must be established separately.",
            ],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate a time_s,signal CSV and write a descriptive QC report."
    )
    parser.add_argument("input", type=Path, help="Input CSV; it is never modified")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("cellvibe_qc_report.json"),
        help="Output JSON report path (default: cellvibe_qc_report.json)",
    )
    args = parser.parse_args()

    try:
        if args.output.resolve() == args.input.resolve():
            raise SignalValidationError(
                "Output path must differ from input path; raw input is never overwritten"
            )
        report = build_report(args.input)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (SignalValidationError, OSError) as exc:
        print(f"cellvibe-qc: error: {exc}", file=sys.stderr)
        return 2

    print(f"QC report written to {args.output}")
    print("Descriptive statistics only; no biological interpretation was performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
