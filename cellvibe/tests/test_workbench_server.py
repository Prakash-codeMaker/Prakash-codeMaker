from __future__ import annotations

from pathlib import Path

import pytest

from cellvibe.workbench_server import analyse_file


def test_csv_bridge_uses_existing_descriptive_qc(tmp_path: Path) -> None:
    source = tmp_path / "simple.csv"
    source.write_text(
        "time_s,signal\n0.0,1.0\n0.1,2.0\n0.2,3.0\n",
        encoding="utf-8",
    )

    report = analyse_file(source, mode="csv")

    assert report["tool"] == "cellvibe-python-workbench"
    assert report["summary"]["sample_count"] == 3
    assert report["input"]["size_bytes"] == source.stat().st_size
    assert report["summary"]["estimated_sampling_rate_hz"] == pytest.approx(10.0)
    assert report["execution"]["processing_location"] == "researcher_local_machine"
    assert report["scope"]["biological_effect_demonstrated"] is False


def test_nanotracker_bridge_uses_streaming_instrument_parser(tmp_path: Path) -> None:
    source = tmp_path / "nanotracker.txt"
    header = """# TEXT EXPORT
# data-description.instrument: JPK10039
# data-description.source-software: 6.1.201
# settings.segment.0.duration: 0.00019
# settings.segment.0.num-points: 20
# columns: xSignal1 ySignal1 time
# fancyNames: "X Signal 1" "Y Signal 1" "Time"
# calibrationSlots: force force elapsed
# units: N N s
"""
    rows = "".join(
        f"{1e-12 + i * 1e-14} {2e-12 + i * 1e-14} {i * 1e-5}\n"
        for i in range(20)
    )
    source.write_text(header + rows, encoding="utf-8")

    report = analyse_file(source, mode="nanotracker")

    assert report["analysis_type"] == "jpk_nanotracker_text_export_quality_control"
    assert report["summary"]["instrument"] == "JPK10039"
    assert report["summary"]["actual_point_count"] == 20
    assert report["summary"]["units"] == ["N", "N", "s"]
    assert report["spectrum"]["status"] == "not_requested"
    assert report["scope"]["biological_interpretation_performed"] is False


def test_bridge_rejects_unknown_mode(tmp_path: Path) -> None:
    source = tmp_path / "file.csv"
    source.write_text("time_s,signal\n0,0\n1,1\n2,2\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Unsupported analysis mode"):
        analyse_file(source, mode="unsupported")
