from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.summarize_dataverse_u251_batch_reports import (
    BatchReportValidationError,
    merge_batch_reports,
)
from scripts.validate_dataverse_u251_sample import (
    load_eligible_manifest_rows,
    select_contiguous_batch,
)


FIELDS = [
    "file_id",
    "filename",
    "directory_label",
    "file_size_bytes",
    "md5",
    "restricted",
    "dataverse_api_download_url",
    "dataset_doi",
    "dataset_version",
]


def manifest_row(index: int) -> dict[str, str]:
    file_id = str(index + 1)
    return {
        "file_id": file_id,
        "filename": f"force-save-2025.01.14-15.{index:02d}.00.000.txt",
        "directory_label": "U251 Glioblastoma Recordings",
        "file_size_bytes": "1234",
        "md5": "a" * 32,
        "restricted": "false",
        "dataverse_api_download_url": (
            f"https://dataverse.harvard.edu/api/access/datafile/{file_id}"
        ),
        "dataset_doi": "10.7910/DVN/G7ZSG7",
        "dataset_version": "1",
    }


def write_manifest(path: Path, rows: list[dict[str, str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    return path


def write_batch_report(
    manifest_path: Path,
    report_path: Path,
    *,
    batch_size: int,
    batch_index: int,
) -> Path:
    rows, _ = load_eligible_manifest_rows(manifest_path, excluded_file_ids=set())
    batch = select_contiguous_batch(rows, batch_size, batch_index)
    start = batch_index * batch_size
    end = start + len(batch)
    report = {
        "dataset_doi": "10.7910/DVN/G7ZSG7",
        "dataset_version": "1",
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "sample_design": {
            "mode": "contiguous_batch",
            "sample_size_requested": batch_size,
            "sample_size_selected": len(batch),
            "batch_index": batch_index,
            "batch_count": (len(rows) + batch_size - 1) // batch_size,
            "eligible_manifest_row_start_inclusive": start,
            "eligible_manifest_row_end_exclusive": end,
            "expected_download_bytes": sum(int(row["file_size_bytes"]) for row in batch),
            "max_batch_bytes": 4 * 1024 * 1024 * 1024,
        },
        "selected_file_ids": [row["file_id"] for row in batch],
        "files": [
            {
                "file_id": row["file_id"],
                "filename": row["filename"],
                "expected_bytes": int(row["file_size_bytes"]),
                "expected_md5": row["md5"],
                "integrity": {"md5_verified": True},
                "sha256": "b" * 64,
                "parser_status": "parsed",
                "download_and_parse_status": "parsed_no_parser_warnings",
                "declared_point_count_matches": True,
            }
            for row in batch
        ],
    }
    report_path.write_text(json.dumps(report), encoding="utf-8")
    return report_path


def test_merger_confirms_complete_inventory_and_file_qc(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(5)],
    )
    reports = [
        write_batch_report(
            manifest,
            tmp_path / f"batch-{index}.json",
            batch_size=2,
            batch_index=index,
        )
        for index in range(3)
    ]

    merged = merge_batch_reports(manifest, reports, excluded_file_ids=set())

    assert merged["coverage_design"]["expected_eligible_files"] == 5
    assert merged["coverage_design"]["files_reported"] == 5
    assert merged["coverage_design"]["missing_batch_indices"] == []
    assert merged["coverage_design"]["missing_file_ids"] == []
    assert merged["summary"]["coverage_complete"] is True
    assert merged["summary"]["integrity_verified_files"] == 5
    assert merged["summary"]["parsed_files"] == 5
    assert merged["summary"]["file_qc_pass"] is True
    assert merged["summary"]["biological_inference_performed"] is False


def test_merger_reports_incomplete_coverage_without_claiming_success(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(5)],
    )
    first_batch = write_batch_report(
        manifest,
        tmp_path / "batch-0.json",
        batch_size=2,
        batch_index=0,
    )

    merged = merge_batch_reports(manifest, [first_batch], excluded_file_ids=set())

    assert merged["summary"]["coverage_complete"] is False
    assert merged["coverage_design"]["missing_batch_indices"] == [1, 2]
    assert merged["coverage_design"]["missing_file_ids"] == ["3", "4", "5"]
    assert merged["summary"]["file_qc_pass"] is False


def test_merger_rejects_reports_from_another_manifest_snapshot(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(2)],
    )
    report_path = write_batch_report(
        manifest, tmp_path / "batch-0.json", batch_size=2, batch_index=0
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["manifest_sha256"] = "0" * 64
    report_path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(BatchReportValidationError, match="manifest SHA-256"):
        merge_batch_reports(manifest, [report_path], excluded_file_ids=set())


def test_merger_rejects_duplicate_batch_reports(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(2)],
    )
    report_path = write_batch_report(
        manifest, tmp_path / "batch-0.json", batch_size=2, batch_index=0
    )

    with pytest.raises(BatchReportValidationError, match="Duplicate batch index"):
        merge_batch_reports(
            manifest, [report_path, report_path], excluded_file_ids=set()
        )


def test_merger_rejects_per_file_checksum_metadata_mismatch(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(2)],
    )
    report_path = write_batch_report(
        manifest, tmp_path / "batch-0.json", batch_size=2, batch_index=0
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["files"][0]["expected_md5"] = "b" * 32
    report_path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(BatchReportValidationError, match="file metadata mismatch"):
        merge_batch_reports(manifest, [report_path], excluded_file_ids=set())



def test_merger_requires_sha256_for_each_parsed_file(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(2)],
    )
    report_path = write_batch_report(
        manifest, tmp_path / "batch-0.json", batch_size=2, batch_index=0
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["files"][0].pop("sha256")
    report_path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(BatchReportValidationError, match="missing a valid SHA-256"):
        merge_batch_reports(manifest, [report_path], excluded_file_ids=set())



def test_merger_rejects_manifest_batch_above_transfer_ceiling(tmp_path):
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row(index) for index in range(2)],
    )
    report_path = write_batch_report(
        manifest, tmp_path / "batch-0.json", batch_size=2, batch_index=0
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["sample_design"]["expected_download_bytes"] = 4 * 1024 * 1024 * 1024 + 1
    report_path.write_text(json.dumps(report), encoding="utf-8")

    with pytest.raises(BatchReportValidationError, match="planned download byte count"):
        merge_batch_reports(manifest, [report_path], excluded_file_ids=set())
