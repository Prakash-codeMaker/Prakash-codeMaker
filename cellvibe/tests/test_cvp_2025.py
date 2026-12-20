from __future__ import annotations

import csv
import json

import numpy as np
import pytest

from cellvibe.modalities.cvp_2025 import (
    CVP2025Config,
    _aggregate_peaks,
    _spectrum_and_peaks,
    analyze_csv_2025,
    write_feature_csv,
    write_peak_csv,
)


def test_profile_sampling_arithmetic():
    config = CVP2025Config()
    assert config.samples_per_segment == 100_000
    assert config.frequency_resolution_hz == pytest.approx(0.2)
    assert config.sampling_rate_hz / 2 == pytest.approx(10_000)


def test_spectrum_uses_paper_formula_and_hann_window():
    config = CVP2025Config()
    fs = config.sampling_rate_hz
    t = np.arange(config.samples_per_segment, dtype=np.float64) / fs
    signal = np.sin(2 * np.pi * 402.6 * t)

    segment, peaks = _spectrum_and_peaks(
        signal,
        config=config,
        segment_id=0,
        start_time_s=0.0,
    )

    assert segment["sample_count"] == 100_000
    assert segment["detected_peak_count"] >= 1
    assert any(abs(item["frequency_hz"] - 402.6) <= 0.2 for item in peaks)


def test_peak_aggregation_applies_prevalence_and_frequency_tolerance():
    config = CVP2025Config(
        minimum_segment_prevalence=0.75,
        aggregation_tolerance_hz=25.0,
    )
    segment_peaks = [
        [
            {"segment_id": 0, "frequency_hz": 400.0, "auc_ps_hz": 10.0},
            {"segment_id": 0, "frequency_hz": 1250.0, "auc_ps_hz": 3.0},
        ],
        [
            {"segment_id": 1, "frequency_hz": 410.0, "auc_ps_hz": 12.0},
            {"segment_id": 1, "frequency_hz": 2800.0, "auc_ps_hz": 2.0},
        ],
    ]

    peaks, raw, scaled = _aggregate_peaks(segment_peaks, config=config)

    assert len(peaks) == 1
    assert peaks[0]["frequency_hz"] == pytest.approx(405.0)
    assert peaks[0]["prevalence"] == pytest.approx(1.0)
    assert raw == [[10.0], [12.0]]
    assert np.asarray(scaled).mean() == pytest.approx(0.0)
    assert np.std(np.asarray(scaled), ddof=0) == pytest.approx(1.0)


def test_streaming_csv_analysis_emits_report_and_features(tmp_path):
    config = CVP2025Config()
    fs = config.sampling_rate_hz
    sample_count = config.samples_per_segment * 2
    times = np.arange(sample_count, dtype=np.float64) / fs
    signal = (
        np.sin(2 * np.pi * 402.6 * times)
        + 0.2 * np.sin(2 * np.pi * 1254.6 * times)
    )
    source = tmp_path / "fixture.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_s", "signal"])
        writer.writerows(zip(times, signal))

    report = analyze_csv_2025(source, config=config, signal_unit="N")

    assert report["source"]["format"] == "csv"
    assert report["acquisition"]["actual_sample_count"] == sample_count
    assert report["acquisition"]["complete_segment_count"] == 2
    assert report["acquisition"]["discarded_tail_sample_count"] == 0
    assert report["method"]["frequency_resolution_hz"] == pytest.approx(0.2)
    assert report["scope"]["official_vsas_reproduced"] is False
    assert any(abs(p["frequency_hz"] - 402.6) <= 0.2 for p in report["aggregate_peaks"])
    json.dumps(report, allow_nan=False)

    feature_path = tmp_path / "features.csv"
    peak_path = tmp_path / "peaks.csv"
    write_feature_csv(report, feature_path)
    write_peak_csv(report, peak_path)
    assert feature_path.exists()
    assert peak_path.exists()
    assert feature_path.read_text(encoding="utf-8").splitlines()[0].startswith("segment_id")


def test_csv_sampling_rate_mismatch_is_rejected(tmp_path):
    source = tmp_path / "wrong_rate.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_s", "signal"])
        for index in range(200):
            writer.writerow([index / 100_000, np.sin(index)])

    with pytest.raises(ValueError, match="Sampling interval does not match"):
        analyze_csv_2025(source, signal_unit="N")


def test_incomplete_tail_is_reported_not_padded(tmp_path):
    config = CVP2025Config()
    fs = config.sampling_rate_hz
    sample_count = config.samples_per_segment + 17
    times = np.arange(sample_count, dtype=np.float64) / fs
    signal = np.sin(2 * np.pi * 402.6 * times)
    source = tmp_path / "tail.csv"
    with source.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["time_s", "signal"])
        writer.writerows(zip(times, signal))

    report = analyze_csv_2025(source, signal_unit="N")
    assert report["acquisition"]["complete_segment_count"] == 1
    assert report["acquisition"]["discarded_tail_sample_count"] == 17


def test_too_short_csv_is_rejected(tmp_path):
    source = tmp_path / "short.csv"
    source.write_text("time_s,signal\n0,1\n0.00005,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="at least 100000"):
        analyze_csv_2025(source, signal_unit="N")



def _write_jpk_fixture(path, *, sample_rate_hz: int, sample_count: int):
    dt = 1.0 / sample_rate_hz
    duration = sample_count / sample_rate_hz
    header = (
        "# TEXT EXPORT\n"
        "# data-description.instrument: JPK10039\n"
        "# data-description.source-software: 6.1.201\n"
        f"# settings.segment.0.duration: {duration}\n"
        f"# settings.segment.0.num-points: {sample_count}\n"
        "# columns: xSignal1 ySignal1 zSignal1 xLaserOutput1 yLaserOutput1 time seriesTime distance trapDistance xPiezoOutput\n"
        "# calibrationSlots: force force force distance distance elapsed elapsed distance distance distance\n"
        "# units: N N N m m s s m m m\n"
    )
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(header)
        for index in range(sample_count):
            timestamp = index * dt
            value = 1e-12 * np.sin(2 * np.pi * 400.0 * timestamp)
            handle.write(
                f"{value} 0 0 -2.5e-5 1.5e-5 {timestamp} {timestamp} "
                "0 3.35e-5 -4.5e-6\n"
            )


def test_jpk_text_export_uses_declared_2025_rate_and_force_units(tmp_path):
    from cellvibe.modalities.cvp_2025 import analyze_jpk_nanotracker_2025

    source = tmp_path / "twenty_khz.txt"
    _write_jpk_fixture(source, sample_rate_hz=20_000, sample_count=1_000)
    config = CVP2025Config(segment_duration_s=0.05)

    report = analyze_jpk_nanotracker_2025(source, config=config)

    assert report["source"]["format"] == "jpk_nanotracker_text_export"
    assert report["acquisition"]["signal_unit"] == "N"
    assert report["acquisition"]["estimated_sampling_rate_hz"] == pytest.approx(20_000)
    assert report["acquisition"]["complete_segment_count"] == 1


def test_jpk_hundred_khz_export_is_rejected_by_2025_profile(tmp_path):
    from cellvibe.modalities.cvp_2025 import analyze_jpk_nanotracker_2025

    source = tmp_path / "hundred_khz.txt"
    _write_jpk_fixture(source, sample_rate_hz=100_000, sample_count=1_000)

    with pytest.raises(ValueError, match="the 2025 profile requires"):
        analyze_jpk_nanotracker_2025(source)
