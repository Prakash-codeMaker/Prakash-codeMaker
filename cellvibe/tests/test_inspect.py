from __future__ import annotations

import csv
import json

import pytest

from cellvibe.inspect import FileInspectionError, inspect_delimited_file


def test_inspects_csv_without_selecting_columns(tmp_path):
    source = tmp_path / "instrument.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["Elapsed Time (ms)", "Voltage (mV)", "Status"])
        writer.writerow(["0", "0.12", "ok"])
        writer.writerow(["10", "0.18", "ok"])
        writer.writerow(["20", "0.22", "ok"])

    report = inspect_delimited_file(source)

    assert report["format"]["delimiter"] == "comma"
    assert report["format"]["data_row_count"] == 3
    assert report["name_based_candidates_only"]["time_columns"] == [
        {"index": 0, "name": "Elapsed Time (ms)"}
    ]
    assert report["name_based_candidates_only"]["signal_columns"] == [
        {"index": 1, "name": "Voltage (mV)"}
    ]
    assert report["scope"]["time_column_selected"] is False
    assert report["scope"]["units_inferred"] is False
    assert "preview_rows" not in report


def test_inspects_tsv_and_reports_numeric_and_text_values(tmp_path):
    source = tmp_path / "instrument.tsv"
    source.write_text(
        "timestamp_s\\tchannel_1\\tcondition\\n"
        "0.0\\t1.5\\tcontrol\\n"
        "0.1\\t2.5\\tcontrol\\n",
        encoding="utf-8",
    )

    report = inspect_delimited_file(source)

    assert report["format"]["delimiter"] == "tab"
    assert report["columns"][1]["numeric_values"] == 2
    assert report["columns"][2]["non_numeric_values"] == 2


def test_preview_is_opt_in_and_limited(tmp_path):
    source = tmp_path / "preview.csv"
    source.write_text("time,signal\\n0,1\\n1,2\\n2,3\\n", encoding="utf-8")

    report = inspect_delimited_file(source, include_preview=True, preview_rows=2)

    assert report["preview_rows"] == [["0", "1"], ["1", "2"]]
    assert report["scope"]["preview_may_contain_sensitive_values"] is True


def test_rejects_empty_file(tmp_path):
    source = tmp_path / "empty.csv"
    source.write_text("", encoding="utf-8")

    with pytest.raises(FileInspectionError, match="empty"):
        inspect_delimited_file(source)


def test_rejects_non_utf8_text(tmp_path):
    source = tmp_path / "legacy.csv"
    source.write_bytes(b"timestamp,signal\\n\\xff,1.0\\n")

    with pytest.raises(FileInspectionError, match="UTF-8"):
        inspect_delimited_file(source)


def test_rejects_preview_count_above_limit(tmp_path):
    source = tmp_path / "small.csv"
    source.write_text("a,b\\n1,2\\n", encoding="utf-8")

    with pytest.raises(FileInspectionError, match="between 0 and 20"):
        inspect_delimited_file(source, preview_rows=21)


def test_report_is_json_serialisable(tmp_path):
    source = tmp_path / "valid.csv"
    source.write_text("time_s,signal\\n0,0.1\\n0.1,0.2\\n", encoding="utf-8")

    report = inspect_delimited_file(source)

    json.dumps(report)
