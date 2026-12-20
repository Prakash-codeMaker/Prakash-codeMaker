"""Command-line interface for inspecting unknown delimited and Excel exports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cellvibe.inspect import (
    FileInspectionError,
    inspect_delimited_file,
    inspect_excel_file,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect a CSV/TSV or Excel export's headers and value shapes. "
            "No columns are selected and no data are transformed."
        )
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Input .csv/.tsv/.txt/.xlsx/.xlsm file; it is never modified",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("cellvibe_file_inspection.json"),
        help="Output JSON report path",
    )
    parser.add_argument(
        "--include-preview",
        action="store_true",
        help="Include up to five raw rows in the report; may expose sensitive values",
    )
    parser.add_argument(
        "--header-row",
        type=int,
        default=1,
        help="1-based header row for Excel files (default: 1)",
    )
    parser.add_argument(
        "--max-rows",
        type=int,
        default=250_000,
        help="Maximum Excel worksheet rows to inspect (default: 250000)",
    )
    args = parser.parse_args()

    try:
        if args.output.resolve() == args.input.resolve():
            raise FileInspectionError(
                "Output path must differ from input path; raw input is never overwritten"
            )

        suffix = args.input.suffix.lower()
        if suffix in {".xlsx", ".xlsm"}:
            report = inspect_excel_file(
                args.input,
                include_preview=args.include_preview,
                header_row=args.header_row,
                max_rows=args.max_rows,
            )
        elif suffix in {".csv", ".tsv", ".txt"}:
            if args.header_row != 1:
                raise FileInspectionError(
                    "--header-row is supported only for Excel files"
                )
            report = inspect_delimited_file(
                args.input,
                include_preview=args.include_preview,
            )
        else:
            raise FileInspectionError(
                "Unsupported format. Use UTF-8 CSV/TSV/TXT or .xlsx/.xlsm."
            )

        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (FileInspectionError, OSError) as exc:
        print(f"cellvibe-inspect: error: {exc}", file=sys.stderr)
        return 2

    print(f"File inspection written to {args.output}")
    print("No columns were selected; units and biological meaning were not inferred.")
    if args.include_preview:
        print("Warning: the report includes raw preview values.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
