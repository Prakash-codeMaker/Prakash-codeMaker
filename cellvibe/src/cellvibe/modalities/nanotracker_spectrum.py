"""Descriptive periodogram utilities for native NanoTracker force traces.

This is a single-recording exploratory spectrum, not a cohort model or a
reproduction of the publication's pooled PLS-DA pipeline.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy.signal import find_peaks, get_window, periodogram


DEFAULT_BANDS_HZ = (
    ("0_100_Hz", 0.0, 100.0),
    ("100_1000_Hz", 100.0, 1000.0),
    ("1000_15000_Hz", 1000.0, 15000.0),
    ("15000_50000_Hz", 15000.0, 50000.0),
)


def compute_x_force_periodogram(
    time_values: Sequence[float],
    force_values: Sequence[float],
    *,
    max_peaks: int = 20,
) -> dict:
    """Compute a Hann-windowed one-sided periodogram of one X-force trace.

    Values are kept in their declared native units. The reported spectral
    density has squared force units per hertz. The function does not convert
    or otherwise calibrate the force signal.
    """
    if len(time_values) != len(force_values):
        raise ValueError("time_values and force_values must have equal length")
    if len(time_values) < 16:
        raise ValueError("At least 16 samples are required for a useful spectrum")
    if isinstance(max_peaks, bool) or not isinstance(max_peaks, (int, np.integer)):
        raise TypeError("max_peaks must be an integer")
    if max_peaks < 1:
        raise ValueError("max_peaks must be positive")

    times = np.asarray(time_values, dtype=np.float64)
    signal = np.asarray(force_values, dtype=np.float64)
    if times.ndim != 1 or signal.ndim != 1:
        raise ValueError("time_values and force_values must be one-dimensional")
    if not np.all(np.isfinite(times)) or not np.all(np.isfinite(signal)):
        raise ValueError("time and force arrays must contain only finite values")

    intervals = np.diff(times)
    if np.any(intervals <= 0):
        raise ValueError("time values must be strictly increasing")
    mean_dt = float(np.mean(intervals))
    if mean_dt <= 0:
        raise ValueError("mean sample interval must be positive")
    sample_rate = 1.0 / mean_dt
    interval_cv = float(np.std(intervals, ddof=0) / mean_dt)
    nyquist = sample_rate / 2.0
    if interval_cv > 0.01:
        raise ValueError(
            f"Sampling intervals are too irregular for this periodogram (CV={interval_cv:.4g})"
        )

    centered_signal = signal - np.mean(signal)
    frequencies, psd = periodogram(
        centered_signal,
        fs=sample_rate,
        window="hann",
        detrend=False,
        return_onesided=True,
        scaling="density",
    )
    if frequencies.size < 2:
        raise ValueError("Periodogram did not return enough frequency bins")
    frequency_resolution = float(frequencies[1] - frequencies[0])

    peaks, _ = find_peaks(psd)
    peaks = [int(i) for i in peaks if frequencies[i] > 0]
    peaks.sort(key=lambda i: float(psd[i]), reverse=True)
    top_peaks = [
        {
            "frequency_hz": float(frequencies[i]),
            "psd_force_squared_per_hz": float(psd[i]),
        }
        for i in peaks[:max_peaks]
    ]

    band_power = {}
    has_nyquist_bin = bool(
        np.isclose(frequencies[-1], nyquist, rtol=1e-12, atol=0.0)
    )
    for band_index, (name, low, high) in enumerate(DEFAULT_BANDS_HZ):
        upper = min(high, nyquist)
        mask = (frequencies >= low) & (frequencies < upper)

        # Keep the bands half-open at internal boundaries so a boundary bin
        # belongs to the band starting at that frequency. Include the Nyquist
        # endpoint when it is inside a band, or when it is the final band edge.
        nyquist_belongs_here = (
            has_nyquist_bin
            and low <= nyquist
            and (
                nyquist < high
                or (
                    band_index == len(DEFAULT_BANDS_HZ) - 1
                    and nyquist <= high
                )
            )
        )
        if nyquist_belongs_here:
            mask[-1] = True

        power = float(np.sum(psd[mask]) * frequency_resolution) if np.any(mask) else 0.0
        band_power[name] = {
            "lower_hz": low,
            "upper_hz": upper,
            "integrated_power_force_squared": power,
            "bins": int(np.sum(mask)),
        }

    variance = float(np.mean(centered_signal * centered_signal))
    window = get_window("hann", centered_signal.size, fftbins=True)
    windowed_signal_power = float(
        np.sum((centered_signal * window) ** 2) / np.sum(window ** 2)
    )
    spectral_power_sum = float(np.sum(psd) * frequency_resolution)
    parseval_relative_difference = (
        abs(spectral_power_sum - windowed_signal_power) / windowed_signal_power
        if windowed_signal_power > 0 else 0.0
    )
    peak_indices_above_1hz = [i for i in peaks if frequencies[i] >= 1.0]
    top_peaks_above_1hz = [
        {
            "frequency_hz": float(frequencies[i]),
            "psd_force_squared_per_hz": float(psd[i]),
        }
        for i in peak_indices_above_1hz[:max_peaks]
    ]
    return {
        "sample_count": int(signal.size),
        "elapsed_time_span_s": float(times[-1] - times[0]),
        "estimated_sampling_rate_hz": sample_rate,
        "sample_interval_cv": interval_cv,
        "nyquist_frequency_hz": nyquist,
        "frequency_resolution_hz": frequency_resolution,
        "window": "Hann",
        "detrending": "constant removed before periodogram",
        "force_mean_native": float(np.mean(signal)),
        "force_sd_native": float(np.std(signal, ddof=0)),
        "force_peak_to_peak_native": float(np.max(signal) - np.min(signal)),
        "force_variance_native_squared": variance,
        "hann_windowed_signal_power_native_squared": windowed_signal_power,
        "integrated_spectral_power_native_squared": spectral_power_sum,
        "spectral_power_parseval_relative_difference": parseval_relative_difference,
        "power_spectral_density_unit": "force_unit^2/Hz",
        "band_integrated_power": band_power,
        "top_local_peaks": top_peaks,
        "top_local_peaks_at_or_above_1hz": top_peaks_above_1hz,
        "scope": {
            "single_recording_only": True,
            "cohort_comparison_performed": False,
            "statistical_inference_performed": False,
            "force_calibration_performed": False,
            "biological_interpretation_performed": False,
            "note": (
                "Exploratory spectrum of one native force channel. It is not the "
                "paper's population-median signal spectrum or its PLS-DA analysis."
            ),
        },
    }
