from __future__ import annotations

import json
from pathlib import Path

import pytest

from cellvibe.modalities.acoustic import ModalityValidationError
from cellvibe.modalities.jpk_nanotracker import read_jpk_nanotracker_text


HEADER = """# TEXT EXPORT
# data-description.instrument: JPK10039
# data-description.source-software: 6.1.201
# date: Fri Jan 31 18:12:11 MST 2025
# settings.segment.0.duration: 0.00009
# settings.segment.0.num-points: 10
# scanner: sample-scanner
# columns: xSignal1 ySignal1 zSignal1 xLaserOutput1 yLaserOutput1 time seriesTime distance trapDistance xPiezoOutput
# fancyNames: "X Signal 1" "Y Signal 1" "Z Signal 1" "X Trap 1" "Y Trap 1" "Time" "Series Time" "Displacement" "Trap Distance" "X Piezo"
# calibrationSlots: force force force distance distance elapsed elapsed distance distance distance
# units: N N N m m s s m m m
"""


def rows(times):
    result = []
    for i, t in enumerate(times):
        result.append(
            f"{1e-12 + i * 1e-14} {2e-12 + i * 1e-14} {3e-12 + i * 1e-14} "
            f"-2.5e-5 1.5e-5 {t} {t} 0.0 3.35e-5 -4.5e-6"
        )
    return "\n".join(result) + "\n"


def test_parse_jpk_nanotracker_text_and_units(tmp_path):
    path = tmp_path / "nanotracker.txt"
    path.write_text(
        HEADER + rows([i * 1e-5 for i in range(10)]),
        encoding="utf-8",
    )
    report = read_jpk_nanotracker_text(path)

    assert report.instrument == "JPK10039"
    assert report.source_software == "6.1.201"
    assert report.columns[0] == "xSignal1"
    assert report.units[0] == "N"
    assert report.actual_point_count == 10
    assert report.declared_point_count == 10
    assert report.estimated_sampling_rate_hz == pytest.approx(100_000)
    assert report.elapsed_time_span_s == pytest.approx(9e-5)
    assert report.channel_statistics["xSignal1"]["unit"] == "N"
    assert report.channel_statistics["xLaserOutput1"]["unit"] == "m"
    assert report.warnings == ()
    json.dumps(report.to_dict())


def test_warn_when_declared_points_do_not_match_export(tmp_path):
    path = tmp_path / "short.txt"
    path.write_text(HEADER + rows([i * 1e-5 for i in range(5)]), encoding="utf-8")
    report = read_jpk_nanotracker_text(path)
    assert any("Header declares 10 points but 5 rows" in item for item in report.warnings)


def test_reject_non_monotonic_nanotracker_time(tmp_path):
    path = tmp_path / "non_monotonic.txt"
    path.write_text(HEADER + rows([0.0, 1e-5, 2e-5, 2e-5, 4e-5]), encoding="utf-8")
    with pytest.raises(ModalityValidationError, match="strictly increasing"):
        read_jpk_nanotracker_text(path)


def test_reject_nanotracker_unit_mismatch(tmp_path):
    header = HEADER.replace(
        "# units: N N N m m s s m m m",
        "# units: N N N m m ms ms m m m",
    )
    path = tmp_path / "wrong_time_unit.txt"
    path.write_text(header + rows([i * 1e-5 for i in range(5)]), encoding="utf-8")
    with pytest.raises(ModalityValidationError, match="must declare seconds"):
        read_jpk_nanotracker_text(path)


def test_reject_malformed_nanotracker_row(tmp_path):
    path = tmp_path / "bad_row.txt"
    path.write_text(HEADER + "1 2 3\n", encoding="utf-8")
    with pytest.raises(ModalityValidationError, match="expected 10 numeric fields"):
        read_jpk_nanotracker_text(path)


def test_reject_non_finite_nanotracker_value(tmp_path):
    bad = rows([i * 1e-5 for i in range(10)]).replace("1e-12", "NaN", 1)
    path = tmp_path / "nan.txt"
    path.write_text(HEADER + bad, encoding="utf-8")
    with pytest.raises(ModalityValidationError, match="non-finite"):
        read_jpk_nanotracker_text(path)


def test_detect_utf16_export(tmp_path):
    path = tmp_path / "utf16.txt"
    path.write_bytes((HEADER + rows([i * 1e-5 for i in range(10)])).encode("utf-16"))
    report = read_jpk_nanotracker_text(path)
    assert report.actual_point_count == 10
    assert report.estimated_sampling_rate_hz == pytest.approx(100_000)


def test_actual_harvard_u251_public_excerpt_header_and_units():
    path = (
        Path(__file__).resolve().parents[1]
        / "examples"
        / "public-data"
        / "harvard_u251_nanotracker_excerpt.txt"
    )
    report = read_jpk_nanotracker_text(path)

    assert report.instrument == "JPK10039"
    assert report.source_software == "6.1.201"
    assert report.columns == (
        "xSignal1", "ySignal1", "zSignal1", "xLaserOutput1", "yLaserOutput1",
        "time", "seriesTime", "distance", "trapDistance", "xPiezoOutput",
    )
    assert report.units == ("N", "N", "N", "m", "m", "s", "s", "m", "m", "m")
    assert report.declared_point_count == 1_500_000
    assert report.actual_point_count == 5
    assert report.estimated_sampling_rate_hz == pytest.approx(100_000)
    assert any("Header declares 1500000 points but 5 rows" in item for item in report.warnings)
    assert any("differs from declared segment duration" in item for item in report.warnings)
