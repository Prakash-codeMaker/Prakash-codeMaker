from __future__ import annotations

import csv
import hashlib
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

# The repository's scripts directory is intentionally not an installed package.
# Add the project root so the test can import the standalone audit entry point.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.validate_dataverse_u251_sample import (
    DEFAULT_EXCLUDED_IDS,
    ManifestValidationError,
    download_and_verify,
    load_eligible_manifest_rows,
    select_contiguous_batch,
    select_systematic_time_sample,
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


def write_manifest(path: Path, rows: list[dict[str, str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    return path


def manifest_row(file_id: str, minute: int, *, restricted: str = "false") -> dict[str, str]:
    return {
        "file_id": file_id,
        "filename": f"force-save-2025.01.14-15.{minute:02d}.00.000.txt",
        "directory_label": "U251 Glioblastoma Recordings",
        "file_size_bytes": "1234",
        "md5": "a" * 32,
        "restricted": restricted,
        "dataverse_api_download_url": f"https://dataverse.harvard.edu/api/access/datafile/{file_id}",
        "dataset_doi": "10.7910/DVN/G7ZSG7",
        "dataset_version": "1",
    }


def test_manifest_loader_excludes_previously_checked_and_restricted_rows(tmp_path):
    rows = [manifest_row(str(i), i) for i in range(8)]
    rows.append(manifest_row("900", 9, restricted="true"))
    path = write_manifest(tmp_path / "manifest.tsv", rows)

    eligible, stats = load_eligible_manifest_rows(
        path,
        excluded_file_ids={"2", "6"},
    )

    assert len(eligible) == 6
    assert [row["file_id"] for row in eligible] == ["0", "1", "3", "4", "5", "7"]
    assert stats["manifest_public_rows"] == 8
    assert stats["restricted_rows_skipped"] == 1
    assert stats["previously_validated_rows_excluded"] == 2


def test_systematic_sample_spans_sorted_recording_timeline():
    rows = [manifest_row(str(i), i) for i in range(11)]

    selected = select_systematic_time_sample(rows, 4)

    assert [row["file_id"] for row in selected] == ["0", "3", "7", "10"]
    assert selected[0]["filename"] < selected[-1]["filename"]


def test_one_file_sample_selects_middle_recording():
    rows = [manifest_row(str(i), i) for i in range(5)]

    selected = select_systematic_time_sample(rows, 1)

    assert [row["file_id"] for row in selected] == ["2"]


def test_sample_size_must_fit_eligible_rows():
    with pytest.raises(ValueError, match="only 2 eligible"):
        select_systematic_time_sample(
            [manifest_row("1", 1), manifest_row("2", 2)],
            3,
        )


def test_manifest_loader_rejects_invalid_md5(tmp_path):
    row = manifest_row("1", 1)
    row["md5"] = "not-a-checksum"
    path = write_manifest(tmp_path / "manifest.tsv", [row])

    with pytest.raises(ManifestValidationError, match="invalid MD5"):
        load_eligible_manifest_rows(path)


class FakeResponse:
    def __init__(self, payload: bytes):
        self.payload = payload
        self.offset = 0

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        return False

    def read(self, size: int) -> bytes:
        chunk = self.payload[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


def test_download_verifies_expected_size_and_md5(tmp_path):
    payload = b"public synthetic fixture"
    expected_md5 = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    destination = tmp_path / "fixture.txt"

    with patch(
        "scripts.validate_dataverse_u251_sample.urlopen",
        return_value=FakeResponse(payload),
    ):
        result = download_and_verify(
            "https://dataverse.harvard.edu/api/access/datafile/1",
            destination,
            expected_size=len(payload),
            expected_md5=expected_md5,
            retries=0,
        )

    assert destination.read_bytes() == payload
    assert result["bytes_downloaded"] == len(payload)
    assert result["md5_verified"] is True
    assert result["md5"] == expected_md5


def test_download_rejects_byte_count_mismatch(tmp_path):
    payload = b"short"
    destination = tmp_path / "fixture.txt"

    with patch(
        "scripts.validate_dataverse_u251_sample.urlopen",
        return_value=FakeResponse(payload),
    ):
        with pytest.raises(RuntimeError, match="Byte-count mismatch"):
            download_and_verify(
                "https://dataverse.harvard.edu/api/access/datafile/1",
                destination,
                expected_size=len(payload) + 1,
                expected_md5=hashlib.md5(payload, usedforsecurity=False).hexdigest(),
                retries=0,
            )

    assert not destination.exists()


def test_sample_size_respects_runner_safety_cap():
    rows = [manifest_row(str(i), i) for i in range(21)]

    with pytest.raises(ValueError, match="safety limit of 20"):
        select_systematic_time_sample(rows, 21)



def test_manifest_loader_rejects_path_traversal_filename(tmp_path):
    row = manifest_row("1", 1)
    row["filename"] = "../outside.txt"
    path = write_manifest(tmp_path / "manifest.tsv", [row])

    with pytest.raises(ManifestValidationError, match="unsafe or unexpected filename"):
        load_eligible_manifest_rows(path)


def test_manifest_loader_requires_file_id_to_match_download_endpoint(tmp_path):
    row = manifest_row("1", 1)
    row["dataverse_api_download_url"] = "https://dataverse.harvard.edu/api/access/datafile/2"
    path = write_manifest(tmp_path / "manifest.tsv", [row])

    with pytest.raises(ManifestValidationError, match="unexpected Dataverse download URL"):
        load_eligible_manifest_rows(path)


def test_manifest_loader_rejects_duplicate_filenames(tmp_path):
    rows = [manifest_row("1", 1), manifest_row("2", 1)]
    path = write_manifest(tmp_path / "manifest.tsv", rows)

    with pytest.raises(ManifestValidationError, match="Duplicate Dataverse filename"):
        load_eligible_manifest_rows(path)


def test_download_rejects_negative_retries_before_network_access(tmp_path):
    with pytest.raises(ValueError, match="retries must be a non-negative"):
        download_and_verify(
            "https://dataverse.harvard.edu/api/access/datafile/1",
            tmp_path / "fixture.txt",
            expected_size=1,
            expected_md5="a" * 32,
            retries=-1,
        )


def test_parser_failure_preserves_successful_checksum_verification(tmp_path):
    payload = b"public synthetic fixture"
    digest = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    manifest = write_manifest(
        tmp_path / "manifest.tsv",
        [manifest_row("1", 1)],
    )
    row = manifest_row("1", 1)
    row["file_size_bytes"] = str(len(payload))
    row["md5"] = digest
    manifest = write_manifest(tmp_path / "manifest.tsv", [row])

    def fake_download(url, destination, **kwargs):
        Path(destination).write_bytes(payload)
        return {"bytes_downloaded": len(payload), "md5_verified": True, "md5": digest}

    with patch("scripts.validate_dataverse_u251_sample.download_and_verify", side_effect=fake_download):
        with patch(
            "scripts.validate_dataverse_u251_sample.read_jpk_nanotracker_text",
            side_effect=ValueError("synthetic parser failure"),
        ):
            from scripts.validate_dataverse_u251_sample import validate_sample

            report = validate_sample(
                manifest,
                sample_size=1,
                excluded_file_ids=set(),
            )

    file_record = report["files"][0]
    assert file_record["download_status"] == "downloaded"
    assert file_record["integrity_status"] == "verified"
    assert file_record["integrity"]["md5_verified"] is True
    assert file_record["parser_status"] == "failed"
    assert file_record["failure_stage"] == "parser"
    assert report["summary"]["integrity_verified_files"] == 1
    assert report["summary"]["parser_failures_after_verified_download"] == 1
    assert report["summary"]["download_or_integrity_failures"] == 0



def test_missing_declared_point_count_is_not_misreported_as_mismatch(tmp_path):
    from scripts.validate_dataverse_u251_sample import validate_sample

    payload = b"public synthetic fixture"
    digest = hashlib.md5(payload, usedforsecurity=False).hexdigest()
    row = manifest_row("1", 1)
    row["file_size_bytes"] = str(len(payload))
    row["md5"] = digest
    manifest = write_manifest(tmp_path / "manifest.tsv", [row])

    def fake_download(url, destination, **kwargs):
        Path(destination).write_bytes(payload)
        return {"bytes_downloaded": len(payload), "md5_verified": True, "md5": digest}

    parsed_report = {
        "source": {"sha256": "b" * 64},
        "declared_point_count": None,
        "actual_point_count": 5,
        "warnings": [],
        "instrument": "synthetic test fixture",
        "source_software": None,
        "acquisition_date": None,
        "columns": ["time", "signal"],
        "units": {"time": "s", "signal": "N"},
        "declared_duration_s": None,
        "time": {
            "elapsed_time_span_s": 0.4,
            "estimated_sampling_rate_hz": 10.0,
            "sample_interval_cv": 0.0,
        },
    }

    class FakeParseResult:
        def to_dict(self):
            return parsed_report

    with patch("scripts.validate_dataverse_u251_sample.download_and_verify", side_effect=fake_download):
        with patch(
            "scripts.validate_dataverse_u251_sample.read_jpk_nanotracker_text",
            return_value=FakeParseResult(),
        ):
            report = validate_sample(manifest, sample_size=1, excluded_file_ids=set())

    assert report["files"][0]["parser_status"] == "parsed"
    assert report["manifest_sha256"] == hashlib.sha256(manifest.read_bytes()).hexdigest()
    assert report["files"][0]["declared_point_count_matches"] is None
    assert report["summary"]["declared_point_count_mismatches"] == 0
    assert report["summary"]["missing_declared_point_counts"] == 1



def test_contiguous_batches_cover_rows_exactly_once_without_overlap():
    rows = [manifest_row(str(i), i) for i in range(43)]

    batches = [
        select_contiguous_batch(rows, batch_size=20, batch_index=index)
        for index in range(3)
    ]
    flattened = [row["file_id"] for batch in batches for row in batch]

    assert [len(batch) for batch in batches] == [20, 20, 3]
    assert flattened == [str(i) for i in range(43)]
    assert len(set(flattened)) == 43


def test_contiguous_batch_rejects_out_of_range_index():
    rows = [manifest_row(str(i), i) for i in range(21)]

    with pytest.raises(ValueError, match="outside the 2 available batches"):
        select_contiguous_batch(rows, batch_size=20, batch_index=2)


def test_contiguous_batch_rejects_negative_index():
    rows = [manifest_row(str(i), i) for i in range(5)]

    with pytest.raises(ValueError, match="batch_index must be non-negative"):
        select_contiguous_batch(rows, batch_size=2, batch_index=-1)



def test_repository_manifest_partitions_all_remaining_public_files_once():
    repo_root = Path(__file__).resolve().parents[1]
    manifest_path = (
        repo_root
        / "references"
        / "harvard_dataverse_u251_optical_tweezers_manifest.tsv"
    )
    rows, stats = load_eligible_manifest_rows(
        manifest_path,
        excluded_file_ids=set(DEFAULT_EXCLUDED_IDS),
    )

    batches = [
        select_contiguous_batch(rows, batch_size=20, batch_index=index)
        for index in range((len(rows) + 19) // 20)
    ]
    audited_ids = [row["file_id"] for batch in batches for row in batch]

    assert stats["manifest_public_rows"] == 403
    assert stats["previously_validated_rows_excluded"] == 3
    assert len(rows) == 400
    assert len(batches) == 20
    assert [len(batch) for batch in batches] == [20] * 20
    assert audited_ids == [row["file_id"] for row in rows]
    assert len(set(audited_ids)) == 400



def test_manifest_loader_rejects_oversized_individual_file(tmp_path):
    row = manifest_row("1", 1)
    row["file_size_bytes"] = str(512 * 1024 * 1024 + 1)
    path = write_manifest(tmp_path / "manifest.tsv", [row])

    with pytest.raises(ManifestValidationError, match="per-file size limit"):
        load_eligible_manifest_rows(path)



def test_selected_batch_cannot_exceed_transfer_byte_ceiling(tmp_path):
    from scripts.validate_dataverse_u251_sample import MAX_BATCH_BYTES, validate_sample

    oversized_batch = [
        manifest_row(str(index + 1), index) for index in range(9)
    ]
    for row in oversized_batch:
        row["file_size_bytes"] = str(512 * 1024 * 1024)
    manifest = write_manifest(tmp_path / "manifest.tsv", oversized_batch)

    with pytest.raises(ValueError, match="per-run transfer limit"):
        validate_sample(
            manifest,
            sample_size=9,
            excluded_file_ids=set(),
            selection_mode="time_spaced",
        )
