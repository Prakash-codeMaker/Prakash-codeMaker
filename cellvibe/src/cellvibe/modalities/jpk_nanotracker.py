"""Read-only parser for JPK NanoTracker 2 optical-tweezers TEXT EXPORT files.

This parser preserves native columns and units. It computes descriptive channel
statistics and timing diagnostics only; it does not infer stiffness, elasticity,
cell viability, force calibration, or biological response.
"""

from __future__ import annotations

import hashlib
import math
import re
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cellvibe.modalities.acoustic import ModalityValidationError


@dataclass(frozen=True)
class JpkNanoTrackerSummary:
    """Metadata and streaming statistics for one JPK NanoTracker text export."""

    source_filename: str
    source_size_bytes: int
    source_sha256: str
    instrument: str | None
    source_software: str | None
    acquisition_date: str | None
    columns: tuple[str, ...]
    time_column: str
    fancy_names: tuple[str, ...]
    calibration_slots: tuple[str, ...]
    units: tuple[str, ...]
    declared_duration_s: float | None
    declared_point_count: int | None
    actual_point_count: int
    first_time_s: float
    last_time_s: float
    elapsed_time_span_s: float
    estimated_sampling_rate_hz: float | None
    mean_sample_interval_s: float | None
    sample_interval_cv: float | None
    minimum_sample_interval_s: float | None
    maximum_sample_interval_s: float | None
    sampled_median_sample_interval_s: float | None
    channel_statistics: dict[str, dict[str, float | int | str]]
    metadata: dict[str, str]
    warnings: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-serialisable report."""
        return {
            "source": {
                "filename": self.source_filename,
                "size_bytes": self.source_size_bytes,
                "sha256": self.source_sha256,
            },
            "instrument": self.instrument,
            "source_software": self.source_software,
            "acquisition_date": self.acquisition_date,
            "columns": list(self.columns),
            "fancy_names": list(self.fancy_names),
            "calibration_slots": list(self.calibration_slots),
            "units": list(self.units),
            "declared_duration_s": self.declared_duration_s,
            "declared_point_count": self.declared_point_count,
            "actual_point_count": self.actual_point_count,
            "time": {
                "column": self.time_column,
                "unit": "s",
                "first_time_s": self.first_time_s,
                "last_time_s": self.last_time_s,
                "elapsed_time_span_s": self.elapsed_time_span_s,
                "estimated_sampling_rate_hz": self.estimated_sampling_rate_hz,
                "mean_sample_interval_s": self.mean_sample_interval_s,
                "sampled_median_sample_interval_s": self.sampled_median_sample_interval_s,
                "sample_interval_cv": self.sample_interval_cv,
                "minimum_sample_interval_s": self.minimum_sample_interval_s,
                "maximum_sample_interval_s": self.maximum_sample_interval_s,
            },
            "channel_statistics": self.channel_statistics,
            "metadata": self.metadata,
            "warnings": list(self.warnings),
            "scope": {
                "native_values_preserved": True,
                "unit_conversion_performed": False,
                "force_calibration_performed": False,
                "stiffness_or_modulus_computed": False,
                "biological_interpretation_performed": False,
                "note": (
                    "JPK NanoTracker force/time series QC only. Force-channel values are "
                    "reported in the export's stated units; no additional calibration or "
                    "cell-mechanics inference is performed."
                ),
            },
        }


class _ChannelAccumulator:
    """Numerically stable one-pass summaries for a signal channel."""

    def __init__(self, unit: str):
        self.unit = unit
        self.count = 0
        self.sum_squares = 0.0
        self.mean = 0.0
        self.m2 = 0.0
        self.minimum: float | None = None
        self.maximum: float | None = None

    def add(self, value: float) -> None:
        self.count += 1
        self.sum_squares += value * value
        delta = value - self.mean
        self.mean += delta / self.count
        delta2 = value - self.mean
        self.m2 += delta * delta2
        self.minimum = value if self.minimum is None else min(self.minimum, value)
        self.maximum = value if self.maximum is None else max(self.maximum, value)

    def report(self) -> dict[str, float | int | str]:
        if not self.count or self.minimum is None or self.maximum is None:
            raise ModalityValidationError("A channel has no numeric values")
        variance = max(self.m2 / self.count, 0.0)
        return {
            "unit": self.unit,
            "sample_count": self.count,
            "mean": self.mean,
            "population_sd": math.sqrt(variance),
            "raw_rms": math.sqrt(max(self.sum_squares / self.count, 0.0)),
            "minimum": self.minimum,
            "maximum": self.maximum,
            "peak_to_peak": self.maximum - self.minimum,
        }


def _read_encoding(source: Path) -> str:
    with source.open("rb") as handle:
        prefix = handle.read(4)
    if prefix.startswith((b"\xff\xfe", b"\xfe\xff")):
        return "utf-16"
    return "utf-8-sig"


def _meta(metadata: dict[str, str], *keys: str) -> str | None:
    for key in keys:
        value = metadata.get(key, "").strip()
        if value:
            return value
    return None


def _float_meta(metadata: dict[str, str], *keys: str) -> float | None:
    raw = _meta(metadata, *keys)
    if raw is None:
        return None
    try:
        value = float(raw)
    except ValueError as exc:
        raise ModalityValidationError(
            f"JPK NanoTracker metadata field {keys[0]!r} is not numeric: {raw!r}"
        ) from exc
    if not math.isfinite(value):
        raise ModalityValidationError(
            f"JPK NanoTracker metadata field {keys[0]!r} must be finite"
        )
    return value


def _split_fancy_names(value: str) -> list[str]:
    quoted = re.findall(r'"([^"]*)"', value)
    if quoted:
        remainder = re.sub(r'"[^"]*"', " ", value).strip()
        return quoted + (remainder.split() if remainder else [])
    return value.split()


def read_jpk_nanotracker_text(
    path: str | Path,
    *,
    time_column: str = "time",
) -> JpkNanoTrackerSummary:
    """Stream a JPK NanoTracker 2 TEXT EXPORT and validate native columns.

    The export must declare columns and units in its commented header. Time is
    never rescaled; the selected time column must explicitly use seconds.
    """
    source = Path(path)
    if not source.is_file():
        raise ModalityValidationError(f"Input file does not exist: {source}")

    metadata: dict[str, str] = {}
    columns: list[str] = []
    fancy_names: list[str] = []
    calibration_slots: list[str] = []
    units: list[str] = []
    stats: dict[str, _ChannelAccumulator] = {}
    data_started = False
    row_count = 0
    first_time: float | None = None
    previous_time: float | None = None
    interval_count = 0
    interval_mean = 0.0
    interval_m2 = 0.0
    interval_min: float | None = None
    interval_max: float | None = None
    interval_sample: list[float] = []
    interval_stride = 100

    try:
        with source.open("r", encoding=_read_encoding(source), newline="") as handle:
            for line_number, line in enumerate(handle, start=1):
                stripped = line.strip()
                if not stripped:
                    continue

                if stripped.startswith("#"):
                    if data_started:
                        continue
                    content = stripped[1:].strip()
                    if ":" not in content:
                        continue
                    key, value = content.split(":", 1)
                    key = key.strip()
                    value = value.strip()
                    metadata[key] = value
                    if key == "columns":
                        columns = value.split()
                    elif key == "fancyNames":
                        fancy_names = _split_fancy_names(value)
                    elif key == "calibrationSlots":
                        calibration_slots = value.split()
                    elif key == "units":
                        units = value.split()
                    continue

                data_started = True
                if not columns or not units:
                    raise ModalityValidationError(
                        "JPK NanoTracker export must declare columns and units before numeric rows"
                    )
                if len(columns) != len(set(columns)):
                    raise ModalityValidationError("JPK NanoTracker export has duplicate column names")
                if len(units) != len(columns):
                    raise ModalityValidationError(
                        f"JPK NanoTracker units count ({len(units)}) does not match columns count ({len(columns)})"
                    )
                if calibration_slots and len(calibration_slots) != len(columns):
                    raise ModalityValidationError(
                        "JPK NanoTracker calibrationSlots count does not match columns count"
                    )
                if fancy_names and len(fancy_names) != len(columns):
                    raise ModalityValidationError(
                        "JPK NanoTracker fancyNames count does not match columns count"
                    )
                if time_column not in columns:
                    raise ModalityValidationError(
                        f"JPK NanoTracker time column {time_column!r} is absent"
                    )
                time_index = columns.index(time_column)
                if units[time_index].strip().lower() not in {"s", "sec", "second", "seconds"}:
                    raise ModalityValidationError(
                        f"JPK NanoTracker time column {time_column!r} must declare seconds, found {units[time_index]!r}"
                    )
                if not stats:
                    stats = {
                        name: _ChannelAccumulator(unit)
                        for name, unit in zip(columns, units)
                    }

                fields = stripped.split()
                if len(fields) != len(columns):
                    raise ModalityValidationError(
                        f"Line {line_number}: expected {len(columns)} numeric fields, found {len(fields)}"
                    )
                values: list[float] = []
                for field in fields:
                    try:
                        value = float(field)
                    except ValueError as exc:
                        raise ModalityValidationError(
                            f"Line {line_number}: non-numeric field {field!r}"
                        ) from exc
                    if not math.isfinite(value):
                        raise ModalityValidationError(
                            f"Line {line_number}: non-finite numeric value {field!r}"
                        )
                    values.append(value)

                current_time = values[time_index]
                if previous_time is None:
                    first_time = current_time
                else:
                    interval = current_time - previous_time
                    if interval <= 0:
                        raise ModalityValidationError(
                            f"Line {line_number}: {time_column} must be strictly increasing"
                        )
                    interval_count += 1
                    delta = interval - interval_mean
                    interval_mean += delta / interval_count
                    interval_m2 += delta * (interval - interval_mean)
                    interval_min = interval if interval_min is None else min(interval_min, interval)
                    interval_max = interval if interval_max is None else max(interval_max, interval)
                    if interval_count == 1 or interval_count % interval_stride == 0:
                        interval_sample.append(interval)

                for name, value in zip(columns, values):
                    stats[name].add(value)

                previous_time = current_time
                row_count += 1

    except UnicodeDecodeError as exc:
        raise ModalityValidationError(
            "JPK NanoTracker export encoding could not be decoded (UTF-8/UTF-16 supported)"
        ) from exc
    except OSError as exc:
        raise ModalityValidationError(f"Could not read JPK NanoTracker export: {exc}") from exc

    if row_count < 3 or first_time is None or previous_time is None:
        raise ModalityValidationError("At least three numeric time samples are required")
    mean_interval = interval_mean
    if mean_interval <= 0:
        raise ModalityValidationError("Mean time interval is not positive")
    interval_cv = math.sqrt(max(interval_m2 / interval_count, 0.0)) / mean_interval

    declared_duration = _float_meta(
        metadata, "settings.segment.0.duration", "segment-settings.duration"
    )
    declared_points_value = _float_meta(
        metadata, "settings.segment.0.num-points", "segment-settings.num-points"
    )
    declared_points = None
    if declared_points_value is not None:
        if not declared_points_value.is_integer() or declared_points_value <= 0:
            raise ModalityValidationError("Declared point count must be a positive integer")
        declared_points = int(declared_points_value)

    elapsed = previous_time - first_time
    warnings: list[str] = []
    if declared_points is not None and declared_points != row_count:
        warnings.append(
            f"Header declares {declared_points} points but {row_count} rows were parsed."
        )
    if declared_duration is not None:
        tolerance = max(2.0 * mean_interval, declared_duration * 0.01)
        if abs(elapsed - declared_duration) > tolerance:
            warnings.append(
                f"Observed time span ({elapsed:.6g} s) differs from declared segment duration ({declared_duration:.6g} s)."
            )
    if interval_cv > 0.01:
        warnings.append(
            f"Sample intervals are not near-uniform (CV={interval_cv:.4g})."
        )

    digest = hashlib.sha256()
    with source.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)

    return JpkNanoTrackerSummary(
        source_filename=source.name,
        source_size_bytes=source.stat().st_size,
        source_sha256=digest.hexdigest(),
        instrument=_meta(metadata, "data-description.instrument"),
        source_software=_meta(metadata, "data-description.source-software"),
        acquisition_date=_meta(metadata, "date"),
        columns=tuple(columns),
        time_column=time_column,
        fancy_names=tuple(fancy_names) if fancy_names else tuple(columns),
        calibration_slots=tuple(calibration_slots) if calibration_slots else tuple("" for _ in columns),
        units=tuple(units),
        declared_duration_s=declared_duration,
        declared_point_count=declared_points,
        actual_point_count=row_count,
        first_time_s=first_time,
        last_time_s=previous_time,
        elapsed_time_span_s=elapsed,
        estimated_sampling_rate_hz=1.0 / mean_interval,
        mean_sample_interval_s=mean_interval,
        sample_interval_cv=interval_cv,
        minimum_sample_interval_s=interval_min,
        maximum_sample_interval_s=interval_max,
        sampled_median_sample_interval_s=statistics.median(interval_sample),
        channel_statistics={
            name: accumulator.report() for name, accumulator in stats.items()
        },
        metadata=metadata,
        warnings=tuple(warnings),
    )
