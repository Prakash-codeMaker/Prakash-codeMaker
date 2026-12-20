"""Acoustic time-series contract and non-biological QC summaries."""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from typing import Sequence


class ModalityValidationError(ValueError):
    """Raised when a modality-specific input violates its declared contract."""


_TIME_TO_SECONDS = {
    "s": 1.0,
    "sec": 1.0,
    "second": 1.0,
    "seconds": 1.0,
    "ms": 1e-3,
    "millisecond": 1e-3,
    "milliseconds": 1e-3,
    "us": 1e-6,
    "µs": 1e-6,
    "μs": 1e-6,
    "microsecond": 1e-6,
    "microseconds": 1e-6,
}


@dataclass(frozen=True)
class AcousticTraceSummary:
    """Descriptive trace diagnostics; pressure and intensity are not inferred."""

    sample_count: int
    duration_s: float
    median_sample_interval_s: float
    estimated_sampling_rate_hz: float
    sample_interval_cv: float
    signal_min_native: float
    signal_max_native: float
    signal_peak_to_peak_native: float
    time_unit_original: str
    signal_unit_original: str
    declared_sampling_rate_hz: float | None
    declared_rate_relative_difference: float | None
    pressure_pa_computed: bool
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serialisable report."""
        return {
            "sample_count": self.sample_count,
            "duration_s": self.duration_s,
            "median_sample_interval_s": self.median_sample_interval_s,
            "estimated_sampling_rate_hz": self.estimated_sampling_rate_hz,
            "sample_interval_cv": self.sample_interval_cv,
            "signal_min_native": self.signal_min_native,
            "signal_max_native": self.signal_max_native,
            "signal_peak_to_peak_native": self.signal_peak_to_peak_native,
            "time_unit_original": self.time_unit_original,
            "signal_unit_original": self.signal_unit_original,
            "declared_sampling_rate_hz": self.declared_sampling_rate_hz,
            "declared_rate_relative_difference": self.declared_rate_relative_difference,
            "pressure_pa_computed": self.pressure_pa_computed,
            "warnings": list(self.warnings),
        }


def summarize_acoustic_trace(
    time_values: Sequence[float],
    signal_values: Sequence[float],
    *,
    time_unit: str,
    signal_unit: str,
    declared_sampling_rate_hz: float | None = None,
    sample_rate_tolerance: float = 0.05,
) -> AcousticTraceSummary:
    """Validate an explicitly mapped acoustic trace and report file-level QC.

    The caller must map the correct columns and supply units from the acquisition
    documentation. The function never converts native signal values to pressure,
    intensity, acoustic power or biological response.
    """
    if not isinstance(time_unit, str) or not time_unit.strip():
        raise ModalityValidationError("time_unit must be explicitly supplied")
    if not isinstance(signal_unit, str) or not signal_unit.strip():
        raise ModalityValidationError("signal_unit must be explicitly supplied")
    unit_key = time_unit.strip().lower()
    if unit_key not in _TIME_TO_SECONDS:
        raise ModalityValidationError(
            f"Unsupported time unit {time_unit!r}; use s, ms or us"
        )
    if sample_rate_tolerance < 0 or not math.isfinite(sample_rate_tolerance):
        raise ModalityValidationError("sample_rate_tolerance must be finite and non-negative")

    if len(time_values) != len(signal_values):
        raise ModalityValidationError("time_values and signal_values must have equal length")
    if len(time_values) < 3:
        raise ModalityValidationError("At least 3 samples are required")

    scale = _TIME_TO_SECONDS[unit_key]
    times: list[float] = []
    signals: list[float] = []
    for index, (raw_time, raw_signal) in enumerate(zip(time_values, signal_values), start=1):
        try:
            time_s = float(raw_time) * scale
            signal = float(raw_signal)
        except (TypeError, ValueError) as exc:
            raise ModalityValidationError(
                f"Sample {index}: time and signal must be numeric"
            ) from exc
        if not math.isfinite(time_s) or not math.isfinite(signal):
            raise ModalityValidationError(f"Sample {index}: values must be finite")
        if times and time_s <= times[-1]:
            raise ModalityValidationError("Timestamps must be strictly increasing")
        times.append(time_s)
        signals.append(signal)

    intervals = [
        times[index] - times[index - 1] for index in range(1, len(times))
    ]
    median_interval = statistics.median(intervals)
    mean_interval = statistics.fmean(intervals)
    interval_cv = statistics.pstdev(intervals) / mean_interval
    estimated_rate = 1.0 / median_interval

    declared = None
    rate_difference = None
    warnings: list[str] = []
    if declared_sampling_rate_hz is not None:
        try:
            declared = float(declared_sampling_rate_hz)
        except (TypeError, ValueError) as exc:
            raise ModalityValidationError("declared_sampling_rate_hz must be numeric") from exc
        if not math.isfinite(declared) or declared <= 0:
            raise ModalityValidationError(
                "declared_sampling_rate_hz must be finite and greater than zero"
            )
        rate_difference = abs(estimated_rate - declared) / declared
        if rate_difference > sample_rate_tolerance:
            warnings.append(
                "Timestamp-derived rate differs from the declared sampling rate "
                f"by {rate_difference:.1%}; check time units, dropped samples and export settings."
            )

    if interval_cv > 0.01:
        warnings.append(
            "Sampling intervals are not near-uniform (interval CV > 1%); "
            "do not treat this trace as uniformly sampled without further review."
        )

    return AcousticTraceSummary(
        sample_count=len(times),
        duration_s=times[-1] - times[0],
        median_sample_interval_s=median_interval,
        estimated_sampling_rate_hz=estimated_rate,
        sample_interval_cv=interval_cv,
        signal_min_native=min(signals),
        signal_max_native=max(signals),
        signal_peak_to_peak_native=max(signals) - min(signals),
        time_unit_original=time_unit,
        signal_unit_original=signal_unit,
        declared_sampling_rate_hz=declared,
        declared_rate_relative_difference=rate_difference,
        pressure_pa_computed=False,
        warnings=tuple(warnings),
    )
