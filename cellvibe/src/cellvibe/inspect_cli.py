"""Command-line interface for inspecting unknown scientific exports."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cellvibe.inspect import (
    FileInspectionError,
    inspect_delimited_file,
    inspect_excel_file,
    inspect_hdf5_file,
    inspect_mat_file,
)
from cellvibe.modalities.microscopy import inspect_tiff_metadata


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inspect delimited text, Excel, TIFF/OME-TIFF, MATLAB or HDF5 file structure. "
            "No columns are selected and no large scientific arrays are loaded."
        )
    )
    parser.add_argument(
        "input",
        type=Path,
        help="Input .csv/.tsv/.txt/.xlsx/.xlsm/.tif/.tiff/.mat/.h5/.hdf5 file",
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
        "--max-objects",
        type=int,
        default=1000,
        help="Maximum MATLAB/HDF5 variables or objects to list (default: 1000)",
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
        elif suffix in {".tif", ".tiff"}:
            if args.include_preview:
                raise FileInspectionError(
                    "--include-preview is not supported for microscopy image files"
                )
            report = inspect_tiff_metadata(args.input)
        elif suffix == ".mat":
            if args.include_preview:
                raise FileInspectionError(
                    "--include-preview is not supported for MATLAB array files"
                )
            report = inspect_mat_file(args.input, max_objects=args.max_objects)
        elif suffix in {".h5", ".hdf5"}:
            if args.include_preview:
                raise FileInspectionError(
                    "--include-preview is not supported for HDF5 array files"
                )
            report = inspect_hdf5_file(args.input, max_objects=args.max_objects)
        else:
            raise FileInspectionError(
                "Unsupported format. Use UTF-8 CSV/TSV/TXT, .xlsx/.xlsm, .tif/.tiff, .mat or .h5/.hdf5."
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
    print("No columns were selected and no biological interpretation was performed.")
    if args.include_preview:
        print("Warning: the report includes raw preview values.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
