"""Input validation and descriptive statistics for a single time-series CSV.

This module intentionally avoids biological interpretation, filtering,
normalization, or derived cellular-integrity scores.
"""

from __future__ import annotations

import csv
import math
import statistics
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


class SignalValidationError(ValueError):
    """Raised when a signal CSV cannot be safely summarised."""


@dataclass(frozen=True)
class Sample:
    """One observation with elapsed time in seconds and a native signal value."""

    time_s: float
    signal: float


@dataclass(frozen=True)
class SignalSummary:
    """Descriptive file-level statistics; these are not biological endpoints."""

    sample_count: int
    duration_s: float
    median_sample_interval_s: float
    estimated_sampling_rate_hz: float
    sample_interval_cv: float
    mean_signal: float
    population_std_signal: float
    min_signal: float
    max_signal: float
    peak_to_peak: float

    def to_dict(self) -> dict[str, int | float]:
        """Return a JSON-serialisable dictionary."""
        return asdict(self)


def read_signal_csv(path: str | Path) -> list[Sample]:
    """Read a CSV with required time_s and signal columns.

    The input is not modified. Rows with missing or invalid values are rejected
    with a row-numbered error rather than silently dropped.
    """
    source = Path(path)
    if not source.is_file():
        raise SignalValidationError(f"Input file does not exist: {source}")

    samples: list[Sample] = []
    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fieldnames = reader.fieldnames or []
            missing_columns = {"time_s", "signal"} - set(fieldnames)
            if missing_columns:
                missing = ", ".join(sorted(missing_columns))
                raise SignalValidationError(
                    f"CSV is missing required column(s): {missing}"
                )

            for row_number, row in enumerate(reader, start=2):
                raw_time = (row.get("time_s") or "").strip()
                raw_signal = (row.get("signal") or "").strip()
                if not raw_time or not raw_signal:
                    raise SignalValidationError(
                        f"Row {row_number}: time_s and signal must both be present"
                    )
                try:
                    time_s = float(raw_time)
                    signal = float(raw_signal)
                except ValueError as exc:
                    raise SignalValidationError(
                        f"Row {row_number}: time_s and signal must be numeric"
                    ) from exc

                if not math.isfinite(time_s) or not math.isfinite(signal):
                    raise SignalValidationError(
                        f"Row {row_number}: values must be finite numbers"
                    )

                if samples and time_s <= samples[-1].time_s:
                    raise SignalValidationError(
                        f"Row {row_number}: time_s must be strictly increasing"
                    )

                samples.append(Sample(time_s=time_s, signal=signal))
    except UnicodeDecodeError as exc:
        raise SignalValidationError("Input must be a UTF-8 CSV file") from exc
    except OSError as exc:
        raise SignalValidationError(f"Could not read input file: {exc}") from exc

    if len(samples) < 3:
        raise SignalValidationError(
            f"At least 3 valid samples are required; found {len(samples)}"
        )

    return samples


def summarise_samples(samples: Iterable[Sample]) -> SignalSummary:
    """Calculate descriptive statistics without altering the input samples."""
    values = list(samples)
    if len(values) < 3:
        raise SignalValidationError("At least 3 samples are required")

    for index, sample in enumerate(values):
        if not math.isfinite(sample.time_s) or not math.isfinite(sample.signal):
            raise SignalValidationError(f"Sample {index + 1} contains a non-finite value")
        if index and sample.time_s <= values[index - 1].time_s:
            raise SignalValidationError("Sample timestamps must be strictly increasing")

    intervals = [
        values[index].time_s - values[index - 1].time_s
        for index in range(1, len(values))
    ]
    median_interval = statistics.median(intervals)
    mean_interval = statistics.fmean(intervals)
    interval_cv = (
        statistics.pstdev(intervals) / mean_interval if mean_interval > 0 else 0.0
    )

    signal_values = [sample.signal for sample in values]
    minimum = min(signal_values)
    maximum = max(signal_values)

    return SignalSummary(
        sample_count=len(values),
        duration_s=values[-1].time_s - values[0].time_s,
        median_sample_interval_s=median_interval,
        estimated_sampling_rate_hz=1.0 / median_interval,
        sample_interval_cv=interval_cv,
        mean_signal=statistics.fmean(signal_values),
        population_std_signal=statistics.pstdev(signal_values),
        min_signal=minimum,
        max_signal=maximum,
        peak_to_peak=maximum - minimum,
    )
