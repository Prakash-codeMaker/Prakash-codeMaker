from __future__ import annotations

import csv

import pytest

from cellvibe.analysis import (
    Sample,
    SignalValidationError,
    read_signal_csv,
    summarise_samples,
)


def write_csv(path, rows, fieldnames=("time_s", "signal")):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_reads_valid_csv(tmp_path):
    source = tmp_path / "valid.csv"
    write_csv(
        source,
        [
            {"time_s": "0.0", "signal": "1.0"},
            {"time_s": "0.1", "signal": "2.0"},
            {"time_s": "0.2", "signal": "3.0"},
        ],
    )

    samples = read_signal_csv(source)

    assert len(samples) == 3
    assert samples[0] == Sample(time_s=0.0, signal=1.0)


def test_rejects_non_increasing_timestamps(tmp_path):
    source = tmp_path / "unordered.csv"
    write_csv(
        source,
        [
            {"time_s": "0.0", "signal": "1.0"},
            {"time_s": "0.1", "signal": "2.0"},
            {"time_s": "0.1", "signal": "3.0"},
        ],
    )

    with pytest.raises(SignalValidationError, match="strictly increasing"):
        read_signal_csv(source)


def test_rejects_non_finite_values(tmp_path):
    source = tmp_path / "non-finite.csv"
    write_csv(
        source,
        [
            {"time_s": "0.0", "signal": "1.0"},
            {"time_s": "0.1", "signal": "nan"},
            {"time_s": "0.2", "signal": "3.0"},
        ],
    )

    with pytest.raises(SignalValidationError, match="finite"):
        read_signal_csv(source)


def test_rejects_missing_required_column(tmp_path):
    source = tmp_path / "missing-column.csv"
    write_csv(
        source,
        [{"time_s": "0.0", "value": "1.0"}],
        fieldnames=("time_s", "value"),
    )

    with pytest.raises(SignalValidationError, match="missing required column"):
        read_signal_csv(source)


def test_requires_at_least_three_samples(tmp_path):
    source = tmp_path / "short.csv"
    write_csv(
        source,
        [
            {"time_s": "0.0", "signal": "1.0"},
            {"time_s": "0.1", "signal": "2.0"},
        ],
    )

    with pytest.raises(SignalValidationError, match="At least 3"):
        read_signal_csv(source)


def test_summary_is_descriptive_and_correct_for_simple_values():
    summary = summarise_samples(
        [
            Sample(time_s=0.0, signal=1.0),
            Sample(time_s=0.5, signal=2.0),
            Sample(time_s=1.0, signal=3.0),
        ]
    )

    assert summary.sample_count == 3
    assert summary.duration_s == pytest.approx(1.0)
    assert summary.median_sample_interval_s == pytest.approx(0.5)
    assert summary.estimated_sampling_rate_hz == pytest.approx(2.0)
    assert summary.mean_signal == pytest.approx(2.0)
    assert summary.min_signal == pytest.approx(1.0)
    assert summary.max_signal == pytest.approx(3.0)
    assert summary.peak_to_peak == pytest.approx(2.0)
