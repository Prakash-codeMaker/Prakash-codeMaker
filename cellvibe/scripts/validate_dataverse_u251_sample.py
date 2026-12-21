#!/usr/bin/env python3
"""Checksum-first, timestamp-spaced validation of a bounded Dataverse U251 sample.

This is a file-integrity and parser-QC workflow. It is not a random sample,
does not estimate cohort-wide failure prevalence, and performs no biological
or cohort-level statistical inference.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from cellvibe.modalities.jpk_nanotracker import read_jpk_nanotracker_text


DEFAULT_EXCLUDED_IDS = ("13106613", "13106148", "13106474")
MAX_SAMPLE_SIZE = 20  # Hard cap on files processed by one runner.
MAX_FILE_SIZE_BYTES = 512 * 1024 * 1024  # Reject implausibly large individual exports.
MAX_BATCH_BYTES = 4 * 1024 * 1024 * 1024  # Keep one run's transfer below 4 GiB.
MD5_PATTERN = re.compile(r"^[0-9a-fA-F]{32}$")
FILENAME_PATTERN = re.compile(
    r"^force-save-\d{4}\.\d{2}\.\d{2}-\d{2}\.\d{2}\.\d{2}\.\d{3}\.txt$"
)
REQUIRED_COLUMNS = {
    "file_id",
    "filename",
    "file_size_bytes",
    "md5",
    "restricted",
    "dataverse_api_download_url",
}


class ManifestValidationError(ValueError):
    """Raised when the source manifest cannot safely define a public sample."""


def load_eligible_manifest_rows(
    manifest_path: str | Path,
    *,
    excluded_file_ids: set[str] | None = None,
) -> tuple[list[dict[str, str]], dict[str, int]]:
    """Load public, well-formed file rows from the TSV manifest."""
    excluded_file_ids = excluded_file_ids or set()
    rows: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    seen_filenames: set[str] = set()
    restricted_count = 0
    previously_validated_count = 0

    with Path(manifest_path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        columns = set(reader.fieldnames or [])
        missing = REQUIRED_COLUMNS - columns
        if missing:
            raise ManifestValidationError(
                "Manifest is missing required columns: " + ", ".join(sorted(missing))
            )

        for line_number, raw in enumerate(reader, start=2):
            file_id = (raw.get("file_id") or "").strip()
            filename = (raw.get("filename") or "").strip()
            if not re.fullmatch(r"\d+", file_id):
                raise ManifestValidationError(
                    f"Manifest line {line_number} has a non-numeric Dataverse file ID"
                )
            if (
                not FILENAME_PATTERN.fullmatch(filename)
                or "/" in filename
                or "\\" in filename
                or Path(filename).name != filename
            ):
                raise ManifestValidationError(
                    f"Manifest line {line_number} has an unsafe or unexpected filename"
                )
            try:
                datetime.strptime(
                    filename.removeprefix("force-save-").removesuffix(".txt"),
                    "%Y.%m.%d-%H.%M.%S.%f",
                )
            except ValueError as exc:
                raise ManifestValidationError(
                    f"Manifest line {line_number} has an invalid timestamp filename"
                ) from exc
            if file_id in seen_ids:
                raise ManifestValidationError(
                    f"Duplicate Dataverse file ID {file_id!r} on line {line_number}"
                )
            seen_ids.add(file_id)
            if filename in seen_filenames:
                raise ManifestValidationError(
                    f"Duplicate Dataverse filename {filename!r} on line {line_number}"
                )
            seen_filenames.add(filename)

            restricted = (raw.get("restricted") or "").strip().lower()
            if restricted == "true":
                restricted_count += 1
                continue
            if restricted != "false":
                raise ManifestValidationError(
                    f"Manifest line {line_number} has unrecognized restricted value "
                    f"{restricted!r}"
                )

            try:
                size = int((raw.get("file_size_bytes") or "").strip())
            except ValueError as exc:
                raise ManifestValidationError(
                    f"Manifest line {line_number} has invalid file_size_bytes"
                ) from exc
            if size <= 0:
                raise ManifestValidationError(
                    f"Manifest line {line_number} must have a positive file size"
                )
            if size > MAX_FILE_SIZE_BYTES:
                raise ManifestValidationError(
                    f"Manifest line {line_number} exceeds the per-file size limit "
                    f"of {MAX_FILE_SIZE_BYTES} bytes"
                )

            md5 = (raw.get("md5") or "").strip().lower()
            if not MD5_PATTERN.fullmatch(md5):
                raise ManifestValidationError(
                    f"Manifest line {line_number} has an invalid MD5 checksum"
                )

            download_url = (raw.get("dataverse_api_download_url") or "").strip()
            parsed_url = urlparse(download_url)
            if (
                parsed_url.scheme != "https"
                or parsed_url.netloc.lower() != "dataverse.harvard.edu"
                or parsed_url.path != f"/api/access/datafile/{file_id}"
                or parsed_url.query
                or parsed_url.fragment
            ):
                raise ManifestValidationError(
                    f"Manifest line {line_number} has an unexpected Dataverse download URL"
                )

            if file_id in excluded_file_ids:
                previously_validated_count += 1
                continue

            rows.append(
                {
                    "file_id": file_id,
                    "filename": filename,
                    "file_size_bytes": str(size),
                    "md5": md5,
                    "dataverse_api_download_url": download_url,
                    "directory_label": (raw.get("directory_label") or "").strip(),
                    "dataset_doi": (raw.get("dataset_doi") or "").strip(),
                    "dataset_version": (raw.get("dataset_version") or "").strip(),
                }
            )

    rows.sort(key=lambda item: item["filename"])
    return rows, {
        "manifest_public_rows": len(rows) + previously_validated_count,
        "restricted_rows_skipped": restricted_count,
        "previously_validated_rows_excluded": previously_validated_count,
    }


def select_systematic_time_sample(
    rows: list[dict[str, str]], sample_size: int
) -> list[dict[str, str]]:
    """Select equally spaced filename-time positions; this is not random sampling."""
    if isinstance(sample_size, bool) or not isinstance(sample_size, int):
        raise TypeError("sample_size must be an integer")
    if sample_size < 1:
        raise ValueError("sample_size must be at least 1")
    if sample_size > MAX_SAMPLE_SIZE:
        raise ValueError(f"sample_size cannot exceed the safety limit of {MAX_SAMPLE_SIZE}")
    if sample_size > len(rows):
        raise ValueError(
            f"Requested {sample_size} files, but only {len(rows)} eligible files remain"
        )
    if sample_size == 1:
        indices = [len(rows) // 2]
    else:
        indices = [
            round(index * (len(rows) - 1) / (sample_size - 1))
            for index in range(sample_size)
        ]
    if len(set(indices)) != sample_size:
        raise ValueError("Could not construct unique sample positions")
    return [rows[index] for index in indices]



def select_contiguous_batch(
    rows: list[dict[str, str]],
    batch_size: int,
    batch_index: int,
) -> list[dict[str, str]]:
    """Select one non-overlapping, zero-based batch from the sorted manifest."""
    if isinstance(batch_size, bool) or not isinstance(batch_size, int):
        raise TypeError("batch_size must be an integer")
    if batch_size < 1 or batch_size > MAX_SAMPLE_SIZE:
        raise ValueError(f"batch_size must be between 1 and {MAX_SAMPLE_SIZE}")
    if isinstance(batch_index, bool) or not isinstance(batch_index, int):
        raise TypeError("batch_index must be an integer")
    if batch_index < 0:
        raise ValueError("batch_index must be non-negative")
    start = batch_index * batch_size
    if start >= len(rows):
        batch_count = (len(rows) + batch_size - 1) // batch_size
        raise ValueError(
            f"batch_index {batch_index} is outside the {batch_count} available batches"
        )
    return rows[start : start + batch_size]

def download_and_verify(
    url: str,
    destination: str | Path,
    *,
    expected_size: int,
    expected_md5: str,
    timeout_seconds: int = 120,
    retries: int = 4,
) -> dict[str, Any]:
    """Stream one public file to disk and verify its exact size and Dataverse MD5."""
    if (
        isinstance(expected_size, bool)
        or not isinstance(expected_size, int)
        or expected_size <= 0
        or expected_size > MAX_FILE_SIZE_BYTES
    ):
        raise ValueError(
            f"expected_size must be a positive integer no greater than "
            f"{MAX_FILE_SIZE_BYTES} bytes"
        )
    if not MD5_PATTERN.fullmatch(expected_md5):
        raise ValueError("expected_md5 must be a 32-character hexadecimal digest")
    if (
        isinstance(timeout_seconds, bool)
        or not isinstance(timeout_seconds, (int, float))
        or timeout_seconds <= 0
    ):
        raise ValueError("timeout_seconds must be a positive number")
    if (
        isinstance(retries, bool)
        or not isinstance(retries, int)
        or retries < 0
    ):
        raise ValueError("retries must be a non-negative integer")
    parsed_url = urlparse(url)
    if (
        parsed_url.scheme != "https"
        or parsed_url.netloc.lower() != "dataverse.harvard.edu"
        or not re.fullmatch(r"/api/access/datafile/[0-9]+", parsed_url.path)
        or parsed_url.query
        or parsed_url.fragment
    ):
        raise ValueError("download URL is not an approved Harvard Dataverse file endpoint")

    target = Path(destination)
    target.parent.mkdir(parents=True, exist_ok=True)
    last_error: Exception | None = None

    for attempt in range(retries + 1):
        partial = target.with_suffix(target.suffix + ".part")
        try:
            digest = hashlib.md5(usedforsecurity=False)
            byte_count = 0
            request = Request(
                url,
                headers={
                    "User-Agent": "CellVibe-public-dataset-validation/0.1",
                    "Accept-Encoding": "identity",
                },
            )
            with urlopen(request, timeout=timeout_seconds) as response:
                with partial.open("wb") as output:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        byte_count += len(chunk)
                        if byte_count > expected_size:
                            raise ValueError(
                                f"Downloaded bytes exceed manifest size ({expected_size})"
                            )
                        digest.update(chunk)
                        output.write(chunk)

            observed_md5 = digest.hexdigest()
            if byte_count != expected_size:
                raise ValueError(
                    f"Byte-count mismatch: expected {expected_size}, received {byte_count}"
                )
            if observed_md5.lower() != expected_md5.lower():
                raise ValueError(
                    f"MD5 mismatch: expected {expected_md5}, received {observed_md5}"
                )
            partial.replace(target)
            return {
                "bytes_downloaded": byte_count,
                "md5_verified": True,
                "md5": observed_md5,
            }
        except Exception as exc:
            last_error = exc
            partial.unlink(missing_ok=True)
            target.unlink(missing_ok=True)
            if attempt < retries:
                time.sleep(min(2 ** attempt, 15))

    raise RuntimeError(
        f"Download or integrity verification failed after {retries + 1} attempts: "
        f"{last_error}"
    ) from last_error


def validate_sample(
    manifest_path: str | Path,
    *,
    sample_size: int,
    excluded_file_ids: set[str],
    timeout_seconds: int = 120,
    retries: int = 4,
    selection_mode: str = "time_spaced",
    batch_index: int = 0,
) -> dict[str, Any]:
    """Download, checksum, parse and report each selected public file in turn."""
    manifest_path = Path(manifest_path)
    manifest_sha256 = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
    rows, manifest_stats = load_eligible_manifest_rows(
        manifest_path, excluded_file_ids=excluded_file_ids
    )
    if selection_mode == "time_spaced":
        sample = select_systematic_time_sample(rows, sample_size)
        sample_design = {
            "mode": "time_spaced",
            "method": "systematic, equally spaced positions after filename-time sorting",
            "sample_size": sample_size,
            "max_sample_size": MAX_SAMPLE_SIZE,
            "sort_key": "filename (contains acquisition timestamp)",
            "randomized": False,
            "batch_index": None,
            "batch_count": None,
            "warning": (
                "This time-spaced engineering sample is not a probability sample. "
                "It must not be used to estimate cohort-wide error prevalence or "
                "to make biological/statistical claims."
            ),
        }
    elif selection_mode == "contiguous_batch":
        sample = select_contiguous_batch(rows, sample_size, batch_index)
        batch_count = (len(rows) + sample_size - 1) // sample_size
        row_start = batch_index * sample_size
        sample_design = {
            "mode": "contiguous_batch",
            "method": "non-overlapping contiguous slices of the filename-time-sorted manifest",
            "sample_size_requested": sample_size,
            "sample_size_selected": len(sample),
            "max_sample_size": MAX_SAMPLE_SIZE,
            "sort_key": "filename (contains acquisition timestamp)",
            "randomized": False,
            "batch_index": batch_index,
            "batch_count": batch_count,
            "eligible_manifest_row_start_inclusive": row_start,
            "eligible_manifest_row_end_exclusive": row_start + len(sample),
            "warning": (
                "This is a complete file-inventory partition only when every batch is run. "
                "It is not a probability sample and does not establish independent "
                "biological replicates or support biological inference."
            ),
        }
    else:
        raise ValueError("selection_mode must be 'time_spaced' or 'contiguous_batch'")

    planned_batch_bytes = sum(int(item["file_size_bytes"]) for item in sample)
    if planned_batch_bytes > MAX_BATCH_BYTES:
        raise ValueError(
            f"Selected batch requires {planned_batch_bytes} bytes, exceeding the "
            f"{MAX_BATCH_BYTES}-byte per-run transfer limit"
        )

    sample_design["expected_download_bytes"] = planned_batch_bytes
    sample_design["max_file_size_bytes"] = MAX_FILE_SIZE_BYTES
    sample_design["max_batch_bytes"] = MAX_BATCH_BYTES

    result: dict[str, Any] = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "dataset_doi": "10.7910/DVN/G7ZSG7",
        "dataset_version": "1",
        "manifest_sha256": manifest_sha256,
        "sample_design": {
            **sample_design,
            "excluded_previously_validated_file_ids": sorted(excluded_file_ids),
        },
        "manifest": manifest_stats,
        "eligible_rows_after_exclusions": len(rows),
        "selected_file_ids": [item["file_id"] for item in sample],
        "files": [],
    }

    for ordinal, item in enumerate(sample, start=1):
        record: dict[str, Any] = {
            "sample_position": ordinal,
            "file_id": item["file_id"],
            "filename": item["filename"],
            "directory_label": item["directory_label"],
            "expected_bytes": int(item["file_size_bytes"]),
            "expected_md5": item["md5"],
            "download_and_parse_status": "started",
            "download_status": "not_started",
            "integrity_status": "not_checked",
            "parser_status": "not_started",
        }
        integrity: dict[str, Any] | None = None
        try:
            with tempfile.TemporaryDirectory(prefix="cellvibe-u251-") as temp_dir:
                local_path = Path(temp_dir) / item["filename"]
                integrity = download_and_verify(
                    item["dataverse_api_download_url"],
                    local_path,
                    expected_size=int(item["file_size_bytes"]),
                    expected_md5=item["md5"],
                    timeout_seconds=timeout_seconds,
                    retries=retries,
                )
                record.update(
                    {
                        "download_status": "downloaded",
                        "integrity_status": "verified",
                        "integrity": integrity,
                    }
                )
                report = read_jpk_nanotracker_text(local_path).to_dict()
                declared_points = report.get("declared_point_count")
                actual_points = report.get("actual_point_count")
                warnings = report.get("warnings", [])
                record.update(
                    {
                        "download_and_parse_status": (
                            "parsed_no_parser_warnings" if not warnings else "parsed_with_warnings"
                        ),
                        "parser_status": "parsed",
                        "sha256": report["source"]["sha256"],
                        "instrument": report.get("instrument"),
                        "source_software": report.get("source_software"),
                        "acquisition_date": report.get("acquisition_date"),
                        "columns": report.get("columns"),
                        "units": report.get("units"),
                        "declared_duration_s": report.get("declared_duration_s"),
                        "declared_point_count": declared_points,
                        "actual_point_count": actual_points,
                        "elapsed_time_span_s": report["time"]["elapsed_time_span_s"],
                        "estimated_sampling_rate_hz": report["time"][
                            "estimated_sampling_rate_hz"
                        ],
                        "sample_interval_cv": report["time"]["sample_interval_cv"],
                        "warnings": warnings,
                        "declared_point_count_matches": (
                            None if declared_points is None else actual_points == declared_points
                        ),
                    }
                )
        except Exception as exc:  # continue so one bad export does not hide later findings
            record["download_and_parse_status"] = "failed"
            if integrity is not None:
                record["download_status"] = "downloaded"
                record["integrity_status"] = "verified"
                record["parser_status"] = "failed"
                record["failure_stage"] = "parser"
            else:
                record["download_status"] = "failed"
                record["integrity_status"] = "failed"
                record["failure_stage"] = "download_or_integrity"
            record["error"] = f"{type(exc).__name__}: {exc}"
        result["files"].append(record)

    result["summary"] = {
        "selected_files": len(sample),
        "downloaded_files": sum(
            1 for item in result["files"] if item.get("download_status") == "downloaded"
        ),
        "integrity_verified_files": sum(
            1 for item in result["files"] if item.get("integrity", {}).get("md5_verified")
        ),
        "parsed_files": sum(
            1 for item in result["files"] if item.get("parser_status") == "parsed"
        ),
        "parser_failures_after_verified_download": sum(
            1 for item in result["files"] if item.get("failure_stage") == "parser"
        ),
        "download_or_integrity_failures": sum(
            1 for item in result["files"] if item.get("failure_stage") == "download_or_integrity"
        ),
        "parsed_without_warnings": sum(
            1 for item in result["files"]
            if item["download_and_parse_status"] == "parsed_no_parser_warnings"
        ),
        "parsed_with_warnings": sum(
            1 for item in result["files"]
            if item["download_and_parse_status"] == "parsed_with_warnings"
        ),
        "failed_files": sum(
            1 for item in result["files"] if item["download_and_parse_status"] == "failed"
        ),
        "declared_point_count_mismatches": sum(
            1 for item in result["files"]
            if item.get("parser_status") == "parsed"
            and item.get("declared_point_count_matches") is False
        ),
        "missing_declared_point_counts": sum(
            1 for item in result["files"]
            if item.get("parser_status") == "parsed"
            and item.get("declared_point_count_matches") is None
        ),
        "biological_inference_performed": False,
        "cohort_prevalence_estimated": False,
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Checksum-first QC audit of a systematic, time-spaced subset of public "
            "Harvard Dataverse U251 NanoTracker files."
        )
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
    parser.add_argument("--sample-size", type=int, default=10)
    parser.add_argument(
        "--selection-mode",
        choices=("time_spaced", "contiguous_batch"),
        default="time_spaced",
        help="Use an engineering coverage sample or a non-overlapping manifest batch.",
    )
    parser.add_argument(
        "--batch-index",
        type=int,
        default=0,
        help="Zero-based batch index; used only with --selection-mode contiguous_batch.",
    )
    parser.add_argument(
        "--exclude-file-ids",
        default=",".join(DEFAULT_EXCLUDED_IDS),
        help="Comma-separated IDs already audited individually; excluded from this batch.",
    )
    parser.add_argument("--timeout-seconds", type=int, default=120)
    parser.add_argument("--retries", type=int, default=4)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    excluded = {value.strip() for value in args.exclude_file_ids.split(",") if value.strip()}
    try:
        report = validate_sample(
            args.manifest,
            sample_size=args.sample_size,
            excluded_file_ids=excluded,
            timeout_seconds=args.timeout_seconds,
            retries=args.retries,
            selection_mode=args.selection_mode,
            batch_index=args.batch_index,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (OSError, ManifestValidationError, TypeError, ValueError, RuntimeError) as exc:
        print(f"CellVibe Dataverse sample validation failed: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(report["summary"], indent=2, sort_keys=True))
    return 1 if report["summary"]["failed_files"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
