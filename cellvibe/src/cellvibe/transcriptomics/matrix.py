"""Conservative inspection of gene-by-sample expression matrices.

This module validates table shape and sample metadata only. It does not perform
normalization, differential expression, pathway enrichment or biological inference.
"""

from __future__ import annotations

import csv
import gzip
import hashlib
import math
from collections import Counter
from pathlib import Path
from typing import Any, TextIO


class TranscriptomicsValidationError(ValueError):
    """Raised when an expression matrix or sample sheet fails validation."""


_ALLOWED_DATA_KINDS = {"raw_counts", "estimated_counts", "normalized_expression", "unverified_expression"}



def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _open_text(path: Path) -> TextIO:
    """Open a plain-text or gzip-compressed matrix as UTF-8 text."""
    if path.suffix.lower() == ".gz":
        return gzip.open(path, "rt", encoding="utf-8-sig", newline="")
    return path.open("r", encoding="utf-8-sig", newline="")


def _table_rows(handle: TextIO):
    """Yield non-comment data rows, supporting GEO series-matrix sentinels."""
    in_geo_table = False
    saw_geo_begin = False
    for line_number, line in enumerate(handle, start=1):
        stripped = line.rstrip("\r\n")
        if not stripped:
            continue
        if stripped.strip() == "!series_matrix_table_begin":
            in_geo_table = True
            saw_geo_begin = True
            continue
        if stripped.strip() == "!series_matrix_table_end":
            break
        if stripped.startswith("#"):
            continue
        if stripped.startswith("!"):
            if saw_geo_begin and not in_geo_table:
                continue
            if not saw_geo_begin:
                continue
        if saw_geo_begin and not in_geo_table:
            continue
        yield line_number, stripped


def _read_metadata(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    if not path.is_file():
        raise TranscriptomicsValidationError(f"Sample metadata file does not exist: {path}")
    rows: list[dict[str, str]] = []
    try:
        with _open_text(path) as handle:
            reader = csv.DictReader(handle, delimiter="\t")
            fields = reader.fieldnames or []
            if "sample_id" not in fields:
                raise TranscriptomicsValidationError(
                    "Sample metadata must contain a 'sample_id' column"
                )
            for row_number, row in enumerate(reader, start=2):
                sample_id = (row.get("sample_id") or "").strip()
                if not sample_id:
                    raise TranscriptomicsValidationError(
                        f"Sample metadata row {row_number}: sample_id is blank"
                    )
                rows.append({key: (value or "").strip() for key, value in row.items()})
    except UnicodeDecodeError as exc:
        raise TranscriptomicsValidationError("Sample metadata must be UTF-8 TSV") from exc
    except OSError as exc:
        raise TranscriptomicsValidationError(f"Could not read sample metadata: {exc}") from exc

    ids = [row["sample_id"] for row in rows]
    duplicates = sorted(sample_id for sample_id, count in Counter(ids).items() if count > 1)
    if duplicates:
        raise TranscriptomicsValidationError(
            "Duplicate sample_id in metadata: " + ", ".join(duplicates)
        )
    return rows, fields


def inspect_expression_matrix(
    path: str | Path,
    *,
    data_kind: str,
    sample_metadata_path: str | Path | None = None,
    gene_id_column: str | None = None,
    series_accession: str | None = None,
    organism: str | None = None,
    blank_value_policy: str = "error",
    normalization_method: str | None = None,
) -> dict[str, Any]:
    """Validate a tab-delimited gene/feature-by-sample matrix.

    data_kind is mandatory because integer raw counts, estimated counts and
    normalized expression values are not interchangeable. GEO series-matrix
    sentinels and gzip-compressed TSV files are supported.
    """
    source = Path(path)
    if not source.is_file():
        raise TranscriptomicsValidationError(f"Expression matrix does not exist: {source}")
    if data_kind not in _ALLOWED_DATA_KINDS:
        raise TranscriptomicsValidationError(
            "data_kind must be one of: raw_counts, estimated_counts, normalized_expression, unverified_expression"
        )
    if blank_value_policy not in {"error", "skip", "zero"}:
        raise TranscriptomicsValidationError(
            "blank_value_policy must be 'error', 'skip' or 'zero'"
        )
    if normalization_method and data_kind != "normalized_expression":
        raise TranscriptomicsValidationError(
            "normalization_method may be supplied only when data_kind='normalized_expression'"
        )

    metadata_rows: list[dict[str, str]] = []
    metadata_fields: list[str] = []
    if sample_metadata_path is not None:
        metadata_rows, metadata_fields = _read_metadata(Path(sample_metadata_path))

    try:
        with _open_text(source) as handle:
            data_iterator = iter(_table_rows(handle))
            first = next(data_iterator, None)
            if first is None:
                raise TranscriptomicsValidationError("Expression matrix is empty")

            header_line, header_text = first
            headers = next(csv.reader([header_text], delimiter="\t"))
            headers = [header.strip() for header in headers]
            header_warnings: list[str] = []
            if headers and not headers[0]:
                headers[0] = "feature_id"
                header_warnings.append(
                    "The first matrix column had a blank header; it is named feature_id "
                    "for structural inspection only. Confirm the feature identifier type from the source."
                )
            if any(not name for name in headers):
                raise TranscriptomicsValidationError(
                    "Expression matrix contains a blank non-feature header"
                )
            if len(headers) < 2:
                raise TranscriptomicsValidationError(
                    "Expression matrix must have a feature ID column and at least one sample column"
                )
            if any(not name for name in headers):
                raise TranscriptomicsValidationError("Expression matrix contains a blank header")
            if len(headers) != len(set(headers)):
                raise TranscriptomicsValidationError("Expression matrix contains duplicate column names")
            warnings: list[str] = list(header_warnings)

            id_column = gene_id_column or headers[0]
            if id_column not in headers:
                raise TranscriptomicsValidationError(
                    f"gene_id_column {id_column!r} is not present in the matrix header"
                )
            id_index = headers.index(id_column)
            sample_columns = [
                name for index, name in enumerate(headers) if index != id_index
            ]
            if not sample_columns:
                raise TranscriptomicsValidationError("No sample columns were found")

            sample_index = {
                name: index for index, name in enumerate(headers) if index != id_index
            }
            metadata_ids = [row["sample_id"] for row in metadata_rows]
            matrix_id_set = set(sample_columns)
            sample_to_matrix_column = {
                row["sample_id"]: (
                    row.get("matrix_column", "").strip() or row["sample_id"]
                )
                for row in metadata_rows
            } if metadata_rows else {sample_id: sample_id for sample_id in sample_columns}

            mapped_columns = list(sample_to_matrix_column.values())
            duplicate_mappings = sorted(
                column for column, count in Counter(mapped_columns).items() if count > 1
            )
            if duplicate_mappings:
                raise TranscriptomicsValidationError(
                    "Multiple sample IDs map to the same matrix_column: "
                    + ", ".join(duplicate_mappings)
                )

            missing_from_matrix = sorted(
                sample_id
                for sample_id, matrix_column in sample_to_matrix_column.items()
                if matrix_column not in matrix_id_set
            )
            if missing_from_matrix:
                missing_details = [
                    f"{sample_id} -> {sample_to_matrix_column[sample_id]}"
                    for sample_id in missing_from_matrix
                ]
                raise TranscriptomicsValidationError(
                    "Metadata sample IDs/matrix_column labels are absent from the matrix: "
                    + ", ".join(missing_details)
                )

            selected_ids = metadata_ids if metadata_rows else sample_columns
            mapped_column_set = set(mapped_columns)
            unannotated_matrix_samples = (
                sorted(matrix_id_set - mapped_column_set) if metadata_rows else []
            )

            seen_features: set[str] = set()
            feature_count = 0
            zero_values = 0
            total_values = 0
            minimum: float | None = None
            maximum: float | None = None
            negative_values = 0
            fractional_values = 0
            missing_values = 0
            imputed_zero_values = 0
            sample_totals = {sample_id: 0.0 for sample_id in selected_ids}
            per_sample_qc = {
                sample_id: {
                    "observed_value_count": 0,
                    "included_value_count": 0,
                    "missing_value_count": 0,
                    "imputed_zero_count": 0,
                    "negative_value_count": 0,
                    "fractional_value_count": 0,
                    "minimum_value": None,
                    "maximum_value": None,
                }
                for sample_id in selected_ids
            }
            group_counts: Counter[str] = Counter(
                row.get("group", "").strip() or "UNSPECIFIED"
                for row in metadata_rows
            )
            # Keep header warnings collected before the matrix scan.

            for row_number, row_text in data_iterator:
                values = next(csv.reader([row_text], delimiter="\t"))
                if len(values) != len(headers):
                    raise TranscriptomicsValidationError(
                        f"Line {row_number}: expected {len(headers)} fields, found {len(values)}"
                    )

                feature_id = values[id_index].strip()
                if not feature_id:
                    raise TranscriptomicsValidationError(
                        f"Line {row_number}: feature ID is blank"
                    )
                if feature_id in seen_features:
                    raise TranscriptomicsValidationError(
                        f"Line {row_number}: duplicate feature ID {feature_id!r}"
                    )
                seen_features.add(feature_id)
                feature_count += 1

                for sample_id in selected_ids:
                    matrix_column = sample_to_matrix_column[sample_id]
                    raw_value = values[sample_index[matrix_column]].strip()
                    sample_stats = per_sample_qc[sample_id]
                    if not raw_value:
                        missing_values += 1
                        sample_stats["missing_value_count"] += 1
                        if blank_value_policy == "error":
                            raise TranscriptomicsValidationError(
                                f"Line {row_number}: blank value for sample {sample_id}"
                            )
                        if blank_value_policy == "skip":
                            continue
                        numeric_value = 0.0
                        imputed_zero_values += 1
                        sample_stats["imputed_zero_count"] += 1
                    else:
                        sample_stats["observed_value_count"] += 1
                        try:
                            numeric_value = float(raw_value)
                        except ValueError as exc:
                            raise TranscriptomicsValidationError(
                                f"Line {row_number}: non-numeric expression value {raw_value!r}"
                            ) from exc
                    if not math.isfinite(numeric_value):
                        raise TranscriptomicsValidationError(
                            f"Line {row_number}: expression values must be finite"
                        )
                    sample_stats["included_value_count"] += 1
                    if numeric_value < 0:
                        negative_values += 1
                        sample_stats["negative_value_count"] += 1
                        if data_kind in {"raw_counts", "estimated_counts"}:
                            raise TranscriptomicsValidationError(
                                f"Line {row_number}: count-like values must be non-negative"
                            )
                    if not numeric_value.is_integer():
                        fractional_values += 1
                        sample_stats["fractional_value_count"] += 1
                    if data_kind == "raw_counts" and not numeric_value.is_integer():
                        raise TranscriptomicsValidationError(
                            f"Line {row_number}: raw_counts must be integer-valued; "
                            "use estimated_counts or normalized_expression only when justified by the source"
                        )

                    total_values += 1
                    if numeric_value == 0:
                        zero_values += 1
                    minimum = numeric_value if minimum is None else min(minimum, numeric_value)
                    maximum = numeric_value if maximum is None else max(maximum, numeric_value)
                    sample_totals[sample_id] += numeric_value
                    current_min = sample_stats["minimum_value"]
                    current_max = sample_stats["maximum_value"]
                    sample_stats["minimum_value"] = (
                        numeric_value if current_min is None else min(current_min, numeric_value)
                    )
                    sample_stats["maximum_value"] = (
                        numeric_value if current_max is None else max(current_max, numeric_value)
                    )

    except UnicodeDecodeError as exc:
        raise TranscriptomicsValidationError(
            "Expression matrix must be UTF-8 text; retain the original source file"
        ) from exc
    except OSError as exc:
        raise TranscriptomicsValidationError(f"Could not read expression matrix: {exc}") from exc

    if feature_count == 0:
        raise TranscriptomicsValidationError("Expression matrix contains no feature rows")

    if metadata_rows and "group" not in metadata_fields:
        warnings.append(
            "Sample metadata has no 'group' column; group-wise sample counts are unavailable."
        )
    if metadata_rows:
        small_groups = sorted(
            group for group, count in group_counts.items() if group != "UNSPECIFIED" and count < 2
        )
        if small_groups:
            warnings.append(
                "Some annotated groups have fewer than two samples: "
                + ", ".join(small_groups)
                + ". This is not sufficient for a replicated group-level inference."
            )
        two_sample_groups = sorted(
            group for group, count in group_counts.items() if group != "UNSPECIFIED" and count == 2
        )
        if two_sample_groups:
            warnings.append(
                "Some annotated groups have only two samples: "
                + ", ".join(two_sample_groups)
                + ". Replication is limited; this QC report does not assess statistical power."
            )
        if unannotated_matrix_samples:
            warnings.append(
                f"{len(unannotated_matrix_samples)} matrix sample(s) were not included in the supplied metadata subset."
            )
    if data_kind == "normalized_expression":
        if normalization_method:
            warnings.append(
                f"Normalization method supplied by caller: {normalization_method}. "
                "This validator does not independently reproduce or verify that transformation."
            )
        else:
            warnings.append(
                "Values are labelled normalized expression by the caller; the normalization method was not supplied."
            )
        if negative_values and not (
            normalization_method and "log2" in normalization_method.lower()
        ):
            warnings.append(
                "Negative values were observed. Verify that the documented normalized scale permits negative values "
                "before downstream analysis."
            )
        elif negative_values:
            warnings.append(
                "Negative values are compatible with a documented log2-transformed expression scale; "
                "do not interpret them as negative molecule counts."
            )
    if data_kind == "unverified_expression":
        warnings.append(
            "Expression scale is unverified. Do not use this matrix for count-based or normalized-expression inference "
            "until its processing and units are confirmed from the submitter or analysis methods."
        )
    if missing_values:
        if blank_value_policy == "skip":
            warnings.append(
                f"{missing_values} blank matrix cells were skipped, not treated as zero; "
                "sample totals include only observed numeric entries."
            )
        elif blank_value_policy == "zero":
            warnings.append(
                f"{missing_values} blank matrix cells were explicitly filled with zero by request; "
                "review the source format before treating these as true zero counts."
            )
    if data_kind == "estimated_counts":
        warnings.append(
            "Estimated counts may be fractional; confirm the quantifier and downstream method before inference."
        )

    metadata_source = Path(sample_metadata_path) if sample_metadata_path is not None else None
    return {
        "report_schema_version": "1.0",
        "tool": "cellvibe-rnaseq-inspect",
        "input": {
            "filename": source.name,
            "size_bytes": source.stat().st_size,
            "sha256": _sha256(source),
            "series_accession": series_accession,
            "organism": organism,
        },
        "matrix": {
            "orientation": "features_by_samples",
            "feature_id_column": id_column,
            "feature_count": feature_count,
            "matrix_sample_count": len(sample_columns),
            "selected_sample_count": len(selected_ids),
            "data_kind": data_kind,
            "normalization_method": normalization_method,
            "minimum_value": minimum,
            "maximum_value": maximum,
            "zero_fraction": zero_values / total_values if total_values else None,
            "negative_value_count": negative_values,
            "negative_value_fraction": negative_values / total_values if total_values else None,
            "fractional_value_count": fractional_values,
            "fractional_value_fraction": fractional_values / total_values if total_values else None,
            "missing_value_count": missing_values,
            "missing_value_fraction": (
                missing_values / (feature_count * len(selected_ids))
                if feature_count and selected_ids else None
            ),
            "blank_value_policy": blank_value_policy,
            "imputed_zero_count": imputed_zero_values,
            "sample_totals": sample_totals,
            "sample_totals_semantics": (
                "Descriptive sums of included numeric matrix entries only; not interpreted as "
                "library sizes or biological endpoints. With blank_value_policy='skip', missing "
                "cells are excluded from these sums."
            ),
            "per_sample_qc": per_sample_qc,
            "selected_sample_ids": selected_ids,
            "selected_matrix_columns": {
                sample_id: sample_to_matrix_column[sample_id]
                for sample_id in selected_ids
            },
            "unannotated_matrix_samples": unannotated_matrix_samples,
        },
        "sample_metadata": {
            "provided": sample_metadata_path is not None,
            "filename": metadata_source.name if metadata_source else None,
            "sha256": _sha256(metadata_source) if metadata_source else None,
            "sample_count": len(metadata_rows),
            "fields": metadata_fields,
            "group_counts": dict(group_counts) if metadata_rows and "group" in metadata_fields else {},
        },
        "warnings": warnings,
        "scope": {
            "normalization_performed": False,
            "differential_expression_performed": False,
            "multiple_testing_correction_performed": False,
            "pathway_enrichment_performed": False,
            "biological_interpretation_performed": False,
            "note": (
                "This is matrix and sample-metadata QC only. It does not infer treatment effects. "
                "A normalized CPM/TPM/FPKM matrix is not raw integer counts."
            ),
        },
    }
