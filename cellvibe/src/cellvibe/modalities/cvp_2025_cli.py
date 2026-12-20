"""Command-line runner for the independent 2025 CellVibe CVP profile."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cellvibe.modalities.cvp_2025 import (
    CVP2025Config,
    analyze_csv_2025,
    analyze_jpk_nanotracker_2025,
    write_feature_csv,
    write_peak_csv,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Run the 2025 five-second CVP spectral workflow. This is an "
            "independent research implementation, not the authors' VSAS software."
        )
    )
    parser.add_argument("input", type=Path, help="Input JPK NanoTracker TEXT EXPORT or CSV")
    parser.add_argument("--format", choices=("auto", "jpk", "csv"), default="auto")
    parser.add_argument("--time-column", default=None)
    parser.add_argument("--signal-column", default=None)
    parser.add_argument("--signal-unit", default=None, help="Required for CSV input; e.g. N")
    parser.add_argument("--sampling-rate-hz", type=float, default=20_000.0)
    parser.add_argument("--segment-duration-s", type=float, default=5.0)
    parser.add_argument("--frequency-min-hz", type=float, default=1.0)
    parser.add_argument("--frequency-max-hz", type=float, default=5_000.0)
    parser.add_argument("--aggregation-tolerance-hz", type=float, default=25.0)
    parser.add_argument("--minimum-segment-prevalence", type=float, default=0.30)
    parser.add_argument("--baseline-window-hz", type=float, default=50.0)
    parser.add_argument("--peak-z-threshold", type=float, default=5.0)
    parser.add_argument("--minimum-peak-distance-hz", type=float, default=5.0)
    parser.add_argument("--output", type=Path, default=Path("cellvibe_cvp_2025_report.json"))
    parser.add_argument("--features-output", type=Path, default=None)
    parser.add_argument("--peaks-output", type=Path, default=None)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if not args.input.is_file():
            raise ValueError(f"Input file does not exist: {args.input}")
        if args.output.resolve() == args.input.resolve():
            raise ValueError("Output path must differ from input path; raw data are never overwritten")

        input_format = args.format
        if input_format == "auto":
            input_format = "jpk" if args.input.suffix.lower() in {".txt", ".dat"} else "csv"

        config = CVP2025Config(
            sampling_rate_hz=args.sampling_rate_hz,
            segment_duration_s=args.segment_duration_s,
            frequency_min_hz=args.frequency_min_hz,
            frequency_max_hz=args.frequency_max_hz,
            aggregation_tolerance_hz=args.aggregation_tolerance_hz,
            minimum_segment_prevalence=args.minimum_segment_prevalence,
            baseline_window_hz=args.baseline_window_hz,
            peak_z_threshold=args.peak_z_threshold,
            minimum_peak_distance_hz=args.minimum_peak_distance_hz,
        )
        config.validate()

        if input_format == "jpk":
            report = analyze_jpk_nanotracker_2025(
                args.input,
                config=config,
                time_column=args.time_column or "time",
                signal_column=args.signal_column or "xSignal1",
            )
        else:
            if not args.signal_unit:
                raise ValueError("--signal-unit is required for CSV input")
            report = analyze_csv_2025(
                args.input,
                config=config,
                time_column=args.time_column or "time_s",
                signal_column=args.signal_column or "signal",
                signal_unit=args.signal_unit,
            )

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        if args.features_output:
            write_feature_csv(report, args.features_output)
        if args.peaks_output:
            write_peak_csv(report, args.peaks_output)

    except (OSError, ValueError, TypeError) as exc:
        print(f"cellvibe-cvp-2025: error: {exc}", file=sys.stderr)
        return 2

    print(
        json.dumps(
            {
                "report": str(args.output),
                "format": report["source"]["format"],
                "samples": report["acquisition"]["actual_sample_count"],
                "segments": report["acquisition"]["complete_segment_count"],
                "retained_peaks": len(report["aggregate_peaks"]),
                "discarded_tail_samples": report["acquisition"]["discarded_tail_sample_count"],
                "paper_equivalent_implementation_claimed": False,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
