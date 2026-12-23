#!/usr/bin/env python3
"""Reconcile bounded U251 Dataverse audit batches against one manifest snapshot.

This tool verifies file-inventory coverage and file-level QC only. It does not
infer biological replicates, experimental groups, or biological effects.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

try:
    from .validate_dataverse_u251_sample import (
        DEFAULT_EXCLUDED_IDS,
        MAX_BATCH_BYTES,
        MAX_SAMPLE_SIZE,
        load_eligible_manifest_rows,
        select_contiguous_batch,
    )
except ImportError:  # Support direct execution as a script from cellvibe/.
    from validate_dataverse_u251_sample import (  # type: ignore[no-redef]
        DEFAULT_EXCLUDED_IDS,
        MAX_SAMPLE_SIZE,
        load_eligible_manifest_rows,
        select_contiguous_batch,
    )


class BatchReportValidationError(ValueError):
    """Raised when a batch report cannot be reconciled to the manifest."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def merge_batch_reports(
    manifest_path: str | Path,
    report_paths: list[str | Path],
    *,
    excluded_file_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Verify batch provenance and build an aggregate file-level QC report."""
    if not report_paths:
        raise BatchReportValidationError("At least one batch report is required")

    manifest_path = Path(manifest_path)
    manifest_sha256 = sha256_file(manifest_path)
    excluded = set(DEFAULT_EXCLUDED_IDS) if excluded_file_ids is None else set(excluded_file_ids)
    rows, manifest_stats = load_eligible_manifest_rows(
        manifest_path,
        excluded_file_ids=excluded,
    )
    expected_by_id = {row["file_id"]: row for row in rows}

    batch_size: int | None = None
    batch_count: int | None = None
    seen_batch_indices: set[int] = set()
    seen_file_ids: set[str] = set()
    all_file_records: dict[str, dict[str, Any]] = {}
    report_summaries: list[dict[str, Any]] = []

    for raw_path in report_paths:
        report_path = Path(raw_path)
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise BatchReportValidationError(
                f"Could not read batch report {report_path}: {exc}"
            ) from exc

        if report.get("dataset_doi") != "10.7910/DVN/G7ZSG7":
            raise BatchReportValidationError(f"{report_path}: unexpected dataset DOI")
        if str(report.get("dataset_version")) != "1":
            raise BatchReportValidationError(f"{report_path}: unexpected dataset version")
        if report.get("manifest_sha256") != manifest_sha256:
            raise BatchReportValidationError(
                f"{report_path}: manifest SHA-256 does not match the current manifest"
            )

        design = report.get("sample_design") or {}
        if design.get("mode") != "contiguous_batch":
            raise BatchReportValidationError(
                f"{report_path}: only contiguous_batch reports can be merged"
            )
        current_size = design.get("sample_size_requested")
        current_index = design.get("batch_index")
        if isinstance(current_size, bool) or not isinstance(current_size, int):
            raise BatchReportValidationError(f"{report_path}: invalid batch size")
        if current_size < 1 or current_size > MAX_SAMPLE_SIZE:
            raise BatchReportValidationError(f"{report_path}: batch size exceeds the safety cap")
        if isinstance(current_index, bool) or not isinstance(current_index, int):
            raise BatchReportValidationError(f"{report_path}: invalid batch index")
        if current_index < 0:
            raise BatchReportValidationError(f"{report_path}: negative batch index")

        if batch_size is None:
            batch_size = current_size
            batch_count = (len(rows) + batch_size - 1) // batch_size
        elif current_size != batch_size:
            raise BatchReportValidationError(
                f"{report_path}: batch size differs from other reports"
            )

        assert batch_count is not None
        if current_index >= batch_count:
            raise BatchReportValidationError(
                f"{report_path}: batch index {current_index} is outside 0..{batch_count - 1}"
            )
        if current_index in seen_batch_indices:
            raise BatchReportValidationError(
                f"Duplicate batch index {current_index}; refusing to double-count a batch"
            )

        expected_batch = select_contiguous_batch(rows, batch_size, current_index)
        expected_ids = [row["file_id"] for row in expected_batch]
        expected_download_bytes = sum(int(row["file_size_bytes"]) for row in expected_batch)
        if expected_download_bytes > MAX_BATCH_BYTES:
            raise BatchReportValidationError(
                f"{report_path}: manifest slice exceeds the per-run transfer ceiling"
            )
        if design.get("max_batch_bytes") != MAX_BATCH_BYTES:
            raise BatchReportValidationError(
                f"{report_path}: batch report does not declare the required transfer ceiling"
            )
        if design.get("expected_download_bytes") != expected_download_bytes:
            raise BatchReportValidationError(
                f"{report_path}: planned download byte count does not match manifest"
            )
        reported_ids = report.get("selected_file_ids")
        if reported_ids != expected_ids:
            raise BatchReportValidationError(
                f"{report_path}: selected file IDs do not match the expected manifest slice"
            )

        start = current_index * batch_size
        expected_end = start + len(expected_batch)
        if (
            design.get("eligible_manifest_row_start_inclusive") != start
            or design.get("eligible_manifest_row_end_exclusive") != expected_end
            or design.get("batch_count") != batch_count
        ):
            raise BatchReportValidationError(
                f"{report_path}: batch row interval/count does not match the manifest"
            )

        file_records = report.get("files")
        if not isinstance(file_records, list):
            raise BatchReportValidationError(f"{report_path}: missing files array")
        record_ids = [record.get("file_id") for record in file_records]
        if record_ids != expected_ids:
            raise BatchReportValidationError(
                f"{report_path}: per-file records do not match selected file IDs"
            )

        for record in file_records:
            file_id = record["file_id"]
            if file_id in seen_file_ids:
                raise BatchReportValidationError(
                    f"Duplicate Dataverse file ID {file_id} across batch reports"
                )
            expected = expected_by_id[file_id]
            if (
                record.get("filename") != expected["filename"]
                or record.get("expected_bytes") != int(expected["file_size_bytes"])
                or record.get("expected_md5") != expected["md5"]
            ):
                raise BatchReportValidationError(
                    f"{report_path}: file metadata mismatch for Dataverse ID {file_id}"
                )
            if record.get("parser_status") == "parsed":
                source_sha256 = record.get("sha256")
                if not isinstance(source_sha256, str) or not re.fullmatch(
                    r"[0-9a-f]{64}", source_sha256
                ):
                    raise BatchReportValidationError(
                        f"{report_path}: parsed file {file_id} is missing a valid SHA-256"
                    )
            seen_file_ids.add(file_id)
            all_file_records[file_id] = record

        seen_batch_indices.add(current_index)
        report_summaries.append(
            {
                "report": report_path.name,
                "batch_index": current_index,
                "files_reported": len(file_records),
            }
        )

    assert batch_size is not None and batch_count is not None
    missing_batch_indices = sorted(set(range(batch_count)) - seen_batch_indices)
    missing_file_ids = [row["file_id"] for row in rows if row["file_id"] not in seen_file_ids]
    ordered_records = [
        all_file_records[row["file_id"]]
        for row in rows
        if row["file_id"] in all_file_records
    ]

    integrity_verified = sum(
        1 for item in ordered_records if item.get("integrity", {}).get("md5_verified") is True
    )
    parsed = sum(1 for item in ordered_records if item.get("parser_status") == "parsed")
    sha256_recorded = sum(
        1
        for item in ordered_records
        if item.get("parser_status") == "parsed"
        and isinstance(item.get("sha256"), str)
        and re.fullmatch(r"[0-9a-f]{64}", item["sha256"])
    )
    parsed_without_warnings = sum(
        1
        for item in ordered_records
        if item.get("download_and_parse_status") == "parsed_no_parser_warnings"
    )
    parsed_with_warnings = sum(
        1
        for item in ordered_records
        if item.get("download_and_parse_status") == "parsed_with_warnings"
    )
    failed = sum(1 for item in ordered_records if item.get("download_and_parse_status") == "failed")
    point_count_mismatches = sum(
        1
        for item in ordered_records
        if item.get("parser_status") == "parsed"
        and item.get("declared_point_count_matches") is False
    )
    missing_point_counts = sum(
        1
        for item in ordered_records
        if item.get("parser_status") == "parsed"
        and item.get("declared_point_count_matches") is None
    )

    coverage_complete = not missing_batch_indices and not missing_file_ids
    integrity_complete = integrity_verified == len(rows)
    parsing_complete = parsed == len(rows)
    warning_free = parsed_with_warnings == 0
    point_counts_complete = point_count_mismatches == 0 and missing_point_counts == 0
    file_qc_pass = (
        coverage_complete
        and integrity_complete
        and parsing_complete
        and sha256_recorded == parsed
        and warning_free
        and failed == 0
        and point_counts_complete
    )

    return {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_doi": "10.7910/DVN/G7ZSG7",
        "dataset_version": "1",
        "manifest_sha256": manifest_sha256,
        "manifest": manifest_stats,
        "coverage_design": {
            "mode": "contiguous_batch_enumeration",
            "batch_size": batch_size,
            "expected_batches": batch_count,
            "batch_indices_present": sorted(seen_batch_indices),
            "missing_batch_indices": missing_batch_indices,
            "expected_eligible_files": len(rows),
            "files_reported": len(ordered_records),
            "missing_file_ids": missing_file_ids,
            "excluded_previously_validated_file_ids": sorted(excluded),
        },
        "batch_reports": sorted(report_summaries, key=lambda item: item["batch_index"]),
        "summary": {
            "coverage_complete": coverage_complete,
            "integrity_verified_files": integrity_verified,
            "parsed_files": parsed,
            "sha256_recorded_files": sha256_recorded,
            "parsed_without_warnings": parsed_without_warnings,
            "parsed_with_warnings": parsed_with_warnings,
            "failed_files": failed,
            "declared_point_count_mismatches": point_count_mismatches,
            "missing_declared_point_counts": missing_point_counts,
            "file_qc_pass": file_qc_pass,
            "biological_inference_performed": False,
            "biological_replicate_count_estimated": False,
        },
        "files": ordered_records,
        "interpretation_limit": (
            "This report reconciles public file-level integrity and parser-QC evidence only. "
            "It does not establish biological sample identity, biological replicate count, "
            "experimental conditions, phenotype, diagnostic performance or AMI validity."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Reconcile contiguous U251 Dataverse batch reports against one manifest."
    )
    parser.add_argument(
        "--manifest",
        type=Path,
        default=(
            Path(__file__).resolve().parents[1]
            / "references"
            / "harvard_dataverse_u251_optical_tweezers_manifest.tsv"
        ),
    )
    parser.add_argument("--reports", nargs="+", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        report = merge_batch_reports(args.manifest, args.reports)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except (OSError, BatchReportValidationError, ValueError, TypeError) as exc:
        print(f"CellVibe U251 batch reconciliation failed: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 0 if report["summary"]["file_qc_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
