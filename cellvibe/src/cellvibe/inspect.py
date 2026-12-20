"""Schema inspection for unknown UTF-8 CSV/TSV instrument exports.

This module reports file structure only. It does not select columns, infer units,
convert values, or apply biological interpretation.
"""

from __future__ import annotations

import csv
import hashlib
import math
import re
import zipfile
from pathlib import Path
from typing import Any


_TIME_TERMS = ("time", "timestamp", "elapsed", "sample_index", "frame")
_SIGNAL_TERMS = (
    "signal",
    "amplitude",
    "voltage",
    "pressure",
    "force",
    "displacement",
    "acceleration",
    "current",
    "sensor",
    "channel",
)
_ALLOWED_DELIMITERS = ",\t;|"


class FileInspectionError(ValueError):
    """Raised when a delimited text file cannot be safely inspected."""


def _normalise_header(value: str) -> str:
    """Normalise a header for candidate-name matching only."""
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def _header_matches(header: str, terms: tuple[str, ...]) -> bool:
    normalised = _normalise_header(header)
    tokens = set(normalised.split("_"))
    return any(term in tokens or term in normalised for term in terms)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _detect_delimiter(sample: str) -> tuple[str, str]:
    """Return delimiter and human-readable label without changing the file."""
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=_ALLOWED_DELIMITERS)
        delimiter = dialect.delimiter
    except csv.Error:
        counts = {candidate: sample.count(candidate) for candidate in _ALLOWED_DELIMITERS}
        delimiter = max(counts, key=counts.get) if counts and max(counts.values()) else ","

    labels = {",": "comma", "\t": "tab", ";": "semicolon", "|": "pipe"}
    return delimiter, labels[delimiter]


def inspect_delimited_file(
    path: str | Path, *, include_preview: bool = False, preview_rows: int = 5
) -> dict[str, Any]:
    """Inspect headers and value shapes in a UTF-8 delimited text file.

    The input is read-only. Candidate column names are suggestions based only on
    header text; no column is automatically selected as time or signal.
    """
    source = Path(path)
    if not source.is_file():
        raise FileInspectionError(f"Input file does not exist: {source}")
    if preview_rows < 0 or preview_rows > 20:
        raise FileInspectionError("preview_rows must be between 0 and 20")

    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            sample = handle.read(65536)
            if not sample.strip():
                raise FileInspectionError("Input file is empty")
            delimiter, delimiter_name = _detect_delimiter(sample)
            handle.seek(0)
            reader = csv.reader(handle, delimiter=delimiter, quotechar='"')
            headers = next(reader, None)
            if not headers:
                raise FileInspectionError("Could not find a header row")

            headers = [header.strip() for header in headers]
            columns: list[dict[str, Any]] = [
                {
                    "index": index,
                    "name": name,
                    "nonempty_values": 0,
                    "missing_values": 0,
                    "numeric_values": 0,
                    "non_numeric_values": 0,
                    "non_finite_numeric_values": 0,
                    "numeric_min": None,
                    "numeric_max": None,
                }
                for index, name in enumerate(headers)
            ]

            row_count = 0
            blank_row_count = 0
            malformed_row_count = 0
            preview: list[list[str]] = []

            for row in reader:
                if not row or not any(value.strip() for value in row):
                    blank_row_count += 1
                    continue

                row_count += 1
                if len(row) != len(headers):
                    malformed_row_count += 1

                if include_preview and len(preview) < preview_rows:
                    preview.append(row[: len(headers)])

                for index, column in enumerate(columns):
                    raw_value = row[index].strip() if index < len(row) else ""
                    if not raw_value:
                        column["missing_values"] += 1
                        continue

                    column["nonempty_values"] += 1
                    try:
                        numeric_value = float(raw_value)
                    except ValueError:
                        column["non_numeric_values"] += 1
                        continue

                    if not math.isfinite(numeric_value):
                        column["non_finite_numeric_values"] += 1
                        continue

                    column["numeric_values"] += 1
                    current_min = column["numeric_min"]
                    current_max = column["numeric_max"]
                    column["numeric_min"] = (
                        numeric_value if current_min is None else min(current_min, numeric_value)
                    )
                    column["numeric_max"] = (
                        numeric_value if current_max is None else max(current_max, numeric_value)
                    )

    except UnicodeDecodeError as exc:
        raise FileInspectionError(
            "Input is not valid UTF-8 text. Export a UTF-8 copy for inspection; "
            "keep the original acquisition file unchanged."
        ) from exc
    except OSError as exc:
        raise FileInspectionError(f"Could not read input file: {exc}") from exc
    except csv.Error as exc:
        raise FileInspectionError(f"Could not parse delimited text: {exc}") from exc

    time_candidates = [
        {"index": column["index"], "name": column["name"]}
        for column in columns
        if _header_matches(column["name"], _TIME_TERMS)
    ]
    signal_candidates = [
        {"index": column["index"], "name": column["name"]}
        for column in columns
        if _header_matches(column["name"], _SIGNAL_TERMS)
    ]

    warnings: list[str] = []
    if len(set(headers)) != len(headers):
        warnings.append("Duplicate header names detected; column index is needed to distinguish them.")
    if malformed_row_count:
        warnings.append("Some data rows have a different number of fields from the header.")
    if not time_candidates:
        warnings.append("No time-like column name was recognised; this is not proof that no time field exists.")
    if not signal_candidates:
        warnings.append("No signal-like column name was recognised; inspect all headers manually.")
    if not row_count:
        warnings.append("No non-empty data rows were found.")

    report: dict[str, Any] = {
        "inspection_schema_version": "1.0",
        "tool": "cellvibe-inspect",
        "input": {
            "filename": source.name,
            "size_bytes": source.stat().st_size,
            "sha256": _sha256(source),
            "encoding": "utf-8-sig (UTF-8 with optional BOM)",
        },
        "format": {
            "type": "delimited_text",
            "delimiter": delimiter_name,
            "delimiter_character": "\t" if delimiter == "\t" else delimiter,
            "header_count": len(headers),
            "data_row_count": row_count,
            "blank_row_count": blank_row_count,
            "malformed_row_count": malformed_row_count,
        },
        "columns": columns,
        "name_based_candidates_only": {
            "time_columns": time_candidates,
            "signal_columns": signal_candidates,
        },
        "warnings": warnings,
        "scope": {
            "units_inferred": False,
            "time_column_selected": False,
            "signal_column_selected": False,
            "data_transformed": False,
            "biological_interpretation_performed": False,
            "note": (
                "Header-name matches are suggestions only. Confirm the instrument manual, "
                "export settings, units and acquisition metadata before configuring an importer."
            ),
        },
    }
    if include_preview:
        report["preview_rows"] = preview
        report["scope"]["preview_may_contain_sensitive_values"] = True
    return report



def _excel_cell_text(value: Any) -> str:
    """Convert a cell value to a JSON-safe preview string."""
    from datetime import date, datetime, time

    if isinstance(value, (date, datetime, time)):
        return value.isoformat()
    return str(value)


def inspect_excel_file(
    path: str | Path,
    *,
    include_preview: bool = False,
    preview_rows: int = 5,
    header_row: int = 1,
    max_rows: int = 250_000,
) -> dict[str, Any]:
    """Inspect .xlsx/.xlsm workbook structure without changing the workbook.

    openpyxl is an optional dependency (install cellvibe-qc[excel]). Formulas
    are counted but never evaluated. The caller must confirm which worksheet,
    header row, units and signal semantics describe the acquisition.
    """
    source = Path(path)
    if not source.is_file():
        raise FileInspectionError(f"Input file does not exist: {source}")
    if source.suffix.lower() not in {".xlsx", ".xlsm"}:
        raise FileInspectionError("Excel inspection supports .xlsx and .xlsm files only")
    if preview_rows < 0 or preview_rows > 20:
        raise FileInspectionError("preview_rows must be between 0 and 20")
    if header_row < 1:
        raise FileInspectionError("header_row must be 1 or greater")
    if max_rows < header_row:
        raise FileInspectionError("max_rows must be at least header_row")

    try:
        import openpyxl
        from openpyxl.utils import get_column_letter
    except ImportError as exc:
        raise FileInspectionError(
            "Excel inspection requires openpyxl. Install with: "
            "python -m pip install -e \".[excel]\""
        ) from exc

    try:
        workbook = openpyxl.load_workbook(
            source,
            read_only=True,
            data_only=False,
            keep_links=False,
        )
    except (OSError, ValueError, zipfile.BadZipFile, openpyxl.utils.exceptions.InvalidFileException) as exc:
        raise FileInspectionError(f"Could not open Excel workbook: {exc}") from exc

    sheets: list[dict[str, Any]] = []
    try:
        for worksheet in workbook.worksheets:
            if worksheet.max_row and worksheet.max_row > max_rows:
                raise FileInspectionError(
                    f"Worksheet {worksheet.title!r} has {worksheet.max_row} rows, "
                    f"above the inspection limit of {max_rows}. Increase max_rows "
                    "only when you intend to inspect the full worksheet."
                )
            if not worksheet.max_row or not worksheet.max_column:
                sheets.append({
                    "name": worksheet.title,
                    "state": worksheet.sheet_state,
                    "header_row": header_row,
                    "data_row_count": 0,
                    "columns": [],
                    "warnings": ["Worksheet is empty."],
                })
                continue
            if header_row > worksheet.max_row:
                raise FileInspectionError(
                    f"Worksheet {worksheet.title!r} has no row {header_row}"
                )

            header_values = next(
                worksheet.iter_rows(
                    min_row=header_row,
                    max_row=header_row,
                    min_col=1,
                    max_col=worksheet.max_column,
                    values_only=True,
                )
            )
            headers = [
                str(value).strip() if value is not None and str(value).strip()
                else f"Column {get_column_letter(index)}"
                for index, value in enumerate(header_values, start=1)
            ]

            columns: list[dict[str, Any]] = [
                {
                    "index": index,
                    "name": name,
                    "nonempty_values": 0,
                    "missing_values": 0,
                    "numeric_values": 0,
                    "non_numeric_values": 0,
                    "non_finite_numeric_values": 0,
                    "formula_values": 0,
                    "numeric_min": None,
                    "numeric_max": None,
                }
                for index, name in enumerate(headers)
            ]

            row_count = 0
            blank_row_count = 0
            preview: list[list[str | None]] = []

            for row in worksheet.iter_rows(
                min_row=header_row + 1,
                max_row=worksheet.max_row,
                min_col=1,
                max_col=worksheet.max_column,
                values_only=True,
            ):
                if not any(value is not None and value != "" for value in row):
                    blank_row_count += 1
                    continue
                row_count += 1

                if include_preview and len(preview) < preview_rows:
                    preview.append([
                        None if value is None else _excel_cell_text(value)
                        for value in row
                    ])

                for index, column in enumerate(columns):
                    value = row[index] if index < len(row) else None
                    if value is None or value == "":
                        column["missing_values"] += 1
                        continue

                    column["nonempty_values"] += 1
                    if isinstance(value, str) and value.startswith("="):
                        column["formula_values"] += 1
                        continue
                    if isinstance(value, bool):
                        column["non_numeric_values"] += 1
                        continue
                    if isinstance(value, (int, float)):
                        numeric_value = float(value)
                        if not math.isfinite(numeric_value):
                            column["non_finite_numeric_values"] += 1
                            continue
                        column["numeric_values"] += 1
                        current_min = column["numeric_min"]
                        current_max = column["numeric_max"]
                        column["numeric_min"] = (
                            numeric_value if current_min is None
                            else min(current_min, numeric_value)
                        )
                        column["numeric_max"] = (
                            numeric_value if current_max is None
                            else max(current_max, numeric_value)
                        )
                        continue
                    column["non_numeric_values"] += 1

            time_candidates = [
                {"index": column["index"], "name": column["name"]}
                for column in columns
                if _header_matches(column["name"], _TIME_TERMS)
            ]
            signal_candidates = [
                {"index": column["index"], "name": column["name"]}
                for column in columns
                if _header_matches(column["name"], _SIGNAL_TERMS)
            ]
            warnings: list[str] = []
            if len(set(headers)) != len(headers):
                warnings.append(
                    "Duplicate header names detected; column index is needed to distinguish them."
                )
            if not time_candidates:
                warnings.append(
                    "No time-like column name was recognised; inspect all headers manually."
                )
            if not signal_candidates:
                warnings.append(
                    "No signal-like column name was recognised; inspect all headers manually."
                )
            if any(column["formula_values"] for column in columns):
                warnings.append(
                    "Formula cells were counted but not evaluated; cached values were not used."
                )

            sheet_report: dict[str, Any] = {
                "name": worksheet.title,
                "state": worksheet.sheet_state,
                "header_row": header_row,
                "data_row_count": row_count,
                "blank_row_count": blank_row_count,
                "columns": columns,
                "name_based_candidates_only": {
                    "time_columns": time_candidates,
                    "signal_columns": signal_candidates,
                },
                "warnings": warnings,
            }
            if include_preview:
                sheet_report["preview_rows"] = preview
            sheets.append(sheet_report)
    except OSError as exc:
        raise FileInspectionError(f"Could not read Excel workbook: {exc}") from exc
    finally:
        workbook.close()

    report: dict[str, Any] = {
        "inspection_schema_version": "1.0",
        "tool": "cellvibe-inspect",
        "input": {
            "filename": source.name,
            "size_bytes": source.stat().st_size,
            "sha256": _sha256(source),
        },
        "format": {
            "type": "excel_workbook",
            "extension": source.suffix.lower(),
            "worksheet_count": len(sheets),
            "formula_values_evaluated": False,
            "header_row": header_row,
        },
        "sheets": sheets,
        "scope": {
            "units_inferred": False,
            "time_column_selected": False,
            "signal_column_selected": False,
            "data_transformed": False,
            "biological_interpretation_performed": False,
            "note": (
                "Worksheet and header matches are suggestions only. Confirm the "
                "instrument manual, export settings, units and acquisition metadata "
                "before configuring an importer. Formula cells are not evaluated."
            ),
        },
    }
    if include_preview:
        report["scope"]["preview_may_contain_sensitive_values"] = True
    return report
