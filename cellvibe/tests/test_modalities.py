from __future__ import annotations

import pytest

from cellvibe.modalities.acoustic import (
    ModalityValidationError,
    summarize_acoustic_trace,
)
from cellvibe.modalities.afm import (
    read_jpk_four_column_text,
    summarise_jpk_text_curve,
)


def test_acoustic_trace_converts_explicit_ms_to_seconds():
    report = summarize_acoustic_trace(
        [0, 10, 20, 30],
        [0.1, -0.2, 0.3, 0.0],
        time_unit="ms",
        signal_unit="mV",
        declared_sampling_rate_hz=100,
    )

    assert report.duration_s == pytest.approx(0.03)
    assert report.estimated_sampling_rate_hz == pytest.approx(100)
    assert report.signal_peak_to_peak_native == pytest.approx(0.5)
    assert report.pressure_pa_computed is False
    assert report.warnings == ()


def test_acoustic_trace_warns_when_sampling_rate_disagrees():
    report = summarize_acoustic_trace(
        [0, 0.01, 0.02, 0.03],
        [1, 2, 3, 4],
        time_unit="s",
        signal_unit="V",
        declared_sampling_rate_hz=1000,
    )

    assert report.declared_rate_relative_difference == pytest.approx(0.9)
    assert any("differs from the declared sampling rate" in item for item in report.warnings)


def test_acoustic_trace_warns_for_irregular_intervals():
    report = summarize_acoustic_trace(
        [0, 0.01, 0.025, 0.035],
        [1, 2, 1, 0],
        time_unit="s",
        signal_unit="V",
    )

    assert any("not near-uniform" in item for item in report.warnings)


def test_acoustic_trace_requires_explicit_units():
    with pytest.raises(ModalityValidationError, match="time_unit"):
        summarize_acoustic_trace([0, 1, 2], [1, 2, 3], time_unit="", signal_unit="V")


def test_acoustic_trace_rejects_non_monotonic_time():
    with pytest.raises(ModalityValidationError, match="strictly increasing"):
        summarize_acoustic_trace(
            [0, 1, 1],
            [1, 2, 3],
            time_unit="s",
            signal_unit="V",
        )


def test_acoustic_trace_rejects_non_finite_values():
    with pytest.raises(ModalityValidationError, match="finite"):
        summarize_acoustic_trace(
            [0, 1, 2],
            [1, float("nan"), 3],
            time_unit="s",
            signal_unit="V",
        )


def test_jpk_text_reader_skips_comments_and_parses_four_columns(tmp_path):
    source = tmp_path / "curve.txt"
    source.write_text(
        "# JPK text export example\n"
        "# Column order documented by the source repository\n"
        "0.0 0.10 0.00 0.00\n"
        "0.1 0.12 0.01 0.01\n"
        "0.2 0.15 0.02 0.02\n",
        encoding="utf-8",
    )

    curve = read_jpk_four_column_text(source)
    report = summarise_jpk_text_curve(curve)

    assert curve.sample_count == 3
    assert curve.comment_lines[0] == "JPK text export example"
    assert curve.cantilever_height_m == pytest.approx((0.0, 0.1, 0.2))
    assert report["columns"]["series_time_s"]["maximum"] == pytest.approx(0.02)
    assert report["scope"]["youngs_modulus_computed"] is False


def test_jpk_text_reader_accepts_tab_and_comma_delimiters(tmp_path):
    source = tmp_path / "curve.txt"
    source.write_text(
        "0.0,0.1,0.00,0.00\n"
        "0.1,0.2,0.01,0.01\n"
        "0.2,0.3,0.02,0.02\n",
        encoding="utf-8",
    )
    assert read_jpk_four_column_text(source).sample_count == 3


def test_jpk_text_reader_rejects_wrong_column_count(tmp_path):
    source = tmp_path / "bad.txt"
    source.write_text("0 1 2\n", encoding="utf-8")

    with pytest.raises(ModalityValidationError, match="expected exactly 4"):
        read_jpk_four_column_text(source)


def test_jpk_text_reader_rejects_non_finite_values(tmp_path):
    source = tmp_path / "bad.txt"
    source.write_text("0 1 0 0\n1 nan 1 1\n2 3 2 2\n", encoding="utf-8")

    with pytest.raises(ModalityValidationError, match="finite"):
        read_jpk_four_column_text(source)


def test_jpk_text_reader_rejects_decreasing_series_time(tmp_path):
    source = tmp_path / "bad.txt"
    source.write_text(
        "0 1 0.0 0\n"
        "1 2 0.1 0.1\n"
        "2 3 0.05 0.05\n",
        encoding="utf-8",
    )

    with pytest.raises(ModalityValidationError, match="non-decreasing"):
        read_jpk_four_column_text(source)
