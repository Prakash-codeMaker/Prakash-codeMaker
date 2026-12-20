from __future__ import annotations

import json

import pytest

openpyxl = pytest.importorskip("openpyxl")

from cellvibe.inspect import FileInspectionError, inspect_excel_file


def make_workbook(path):
    workbook = openpyxl.Workbook()
    worksheet = workbook.active
    worksheet.title = "AFM export"
    worksheet.append(["Instrument: example export"])
    worksheet.append(["Elapsed Time (s)", "Force (nN)", "Condition", "Calculated"])
    worksheet.append([0.0, 1.2, "control", "=B3*2"])
    worksheet.append([0.1, 1.5, "control", "=B4*2"])
    worksheet.append([0.2, 1.1, "treated", "=B5*2"])
    workbook.save(path)
    workbook.close()


def test_inspects_xlsx_with_configurable_header_row(tmp_path):
    source = tmp_path / "afm_export.xlsx"
    make_workbook(source)

    report = inspect_excel_file(source, header_row=2)

    assert report["format"]["type"] == "excel_workbook"
    assert report["format"]["worksheet_count"] == 1
    sheet = report["sheets"][0]
    assert sheet["name"] == "AFM export"
    assert sheet["header_row"] == 2
    assert sheet["data_row_count"] == 3
    assert sheet["columns"][1]["numeric_values"] == 3
    assert sheet["columns"][1]["numeric_min"] == pytest.approx(1.1)
    assert sheet["columns"][1]["numeric_max"] == pytest.approx(1.5)
    assert sheet["columns"][3]["formula_values"] == 3
    assert report["format"]["formula_values_evaluated"] is False
    assert sheet["name_based_candidates_only"]["time_columns"] == [
        {"index": 0, "name": "Elapsed Time (s)"}
    ]
    assert sheet["name_based_candidates_only"]["signal_columns"] == [
        {"index": 1, "name": "Force (nN)"}
    ]
    assert "preview_rows" not in sheet


def test_excel_preview_is_opt_in(tmp_path):
    source = tmp_path / "afm_export.xlsx"
    make_workbook(source)

    report = inspect_excel_file(
        source,
        header_row=2,
        include_preview=True,
        preview_rows=2,
    )

    sheet = report["sheets"][0]
    assert sheet["preview_rows"] == [
        ["0", "1.2", "control", "=B3*2"],
        ["0.1", "1.5", "control", "=B4*2"],
    ]
    assert report["scope"]["preview_may_contain_sensitive_values"] is True


def test_rejects_header_row_outside_worksheet(tmp_path):
    source = tmp_path / "afm_export.xlsx"
    make_workbook(source)

    with pytest.raises(FileInspectionError, match="no row 99"):
        inspect_excel_file(source, header_row=99)


def test_rejects_worksheet_above_row_limit(tmp_path):
    source = tmp_path / "afm_export.xlsx"
    make_workbook(source)

    with pytest.raises(FileInspectionError, match="above the inspection limit"):
        inspect_excel_file(source, header_row=2, max_rows=3)


def test_rejects_non_excel_extension(tmp_path):
    source = tmp_path / "afm_export.xls"
    source.write_text("not an xlsx file", encoding="utf-8")

    with pytest.raises(FileInspectionError, match="supports .xlsx and .xlsm"):
        inspect_excel_file(source)


def test_excel_report_is_json_serialisable(tmp_path):
    source = tmp_path / "afm_export.xlsx"
    make_workbook(source)

    json.dumps(inspect_excel_file(source, header_row=2))


def test_rejects_corrupted_xlsx_container(tmp_path):
    source = tmp_path / "corrupted.xlsx"
    source.write_bytes(b"not a zip-based Excel workbook")

    with pytest.raises(FileInspectionError, match="Could not open Excel workbook"):
        inspect_excel_file(source)
