from __future__ import annotations

import numpy as np
import pytest

from cellvibe.modalities.nanotracker_spectrum import compute_x_force_periodogram


def test_periodogram_recovers_known_sinusoid_and_frequency_grid():
    sample_rate = 100_000.0
    count = 150_000
    time_values = np.arange(count) / sample_rate
    force = 2e-12 + 3e-13 * np.sin(2 * np.pi * 1234.0 * time_values)

    report = compute_x_force_periodogram(time_values, force)

    assert report["estimated_sampling_rate_hz"] == pytest.approx(sample_rate)
    assert report["nyquist_frequency_hz"] == pytest.approx(50_000)
    assert report["frequency_resolution_hz"] == pytest.approx(sample_rate / count)
    assert report["top_local_peaks"][0]["frequency_hz"] == pytest.approx(1234.0, abs=1.0)
    assert report["power_spectral_density_unit"] == "force_unit^2/Hz"
    assert report["scope"]["single_recording_only"] is True
    assert report["scope"]["cohort_comparison_performed"] is False


def test_periodogram_rejects_non_monotonic_timestamps():
    with pytest.raises(ValueError, match="strictly increasing"):
        compute_x_force_periodogram(
            [0, 1, 2, 1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15],
            [0.0] * 16,
        )


def test_periodogram_rejects_irregular_timebase():
    times = np.arange(100, dtype=float) * 1e-5
    times[50:] += np.linspace(0, 0.01, 50)
    with pytest.raises(ValueError, match="too irregular"):
        compute_x_force_periodogram(times, np.sin(np.arange(100)))


def test_periodogram_power_matches_time_domain_variance():
    sample_rate = 10_000.0
    count = 10_000
    times = np.arange(count) / sample_rate
    force = 1e-12 * np.sin(2 * np.pi * 100.0 * times)

    report = compute_x_force_periodogram(times, force)

    assert report["spectral_power_parseval_relative_difference"] < 1e-10
    assert report["hann_windowed_signal_power_native_squared"] == pytest.approx(
        report["integrated_spectral_power_native_squared"], rel=1e-10
    )


def test_band_integrals_include_exact_nyquist_bin():
    sample_rate = 100_000.0
    count = 20_000
    times = np.arange(count) / sample_rate
    # An exact Nyquist-frequency signal ensures the final PSD bin is non-zero.
    force = 1e-12 * np.power(-1.0, np.arange(count))

    report = compute_x_force_periodogram(times, force)

    summed_bands = sum(
        item["integrated_power_force_squared"]
        for item in report["band_integrated_power"].values()
    )
    assert report["nyquist_frequency_hz"] == pytest.approx(50_000.0)
    assert summed_bands == pytest.approx(
        report["integrated_spectral_power_native_squared"], rel=1e-12, abs=1e-30
    )


def test_periodogram_rejects_multidimensional_inputs():
    times = np.arange(16, dtype=float) * 1e-4
    force = np.zeros((16, 1), dtype=float)

    with pytest.raises(ValueError, match="one-dimensional"):
        compute_x_force_periodogram(times, force)
