"""Exploratory implementation of the 2025 Cell Vibrational Profiling workflow.

Paper-defined steps are implemented literally where the paper gives an equation.
Peak detection is deliberately labelled an independent approximation because the
authors' in-house VSAS implementation and all of its tuning parameters are not
publicly specified in the paper.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable, Iterator, TextIO

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import find_peaks, peak_widths

from cellvibe.modalities.jpk_nanotracker import read_jpk_nanotracker_text


@dataclass(frozen=True)
class CVP2025Config:
    """Explicit parameters for the 2025 five-second CVP method profile."""

    sampling_rate_hz: float = 20_000.0
    segment_duration_s: float = 5.0
    frequency_min_hz: float = 1.0
    frequency_max_hz: float = 5_000.0
    aggregation_tolerance_hz: float = 25.0
    minimum_segment_prevalence: float = 0.30
    baseline_window_hz: float = 50.0
    peak_z_threshold: float = 5.0
    minimum_peak_distance_hz: float = 5.0
    sample_rate_relative_tolerance: float = 0.01

    def validate(self) -> None:
        positive = {
            "sampling_rate_hz": self.sampling_rate_hz,
            "segment_duration_s": self.segment_duration_s,
            "frequency_max_hz": self.frequency_max_hz,
            "aggregation_tolerance_hz": self.aggregation_tolerance_hz,
            "baseline_window_hz": self.baseline_window_hz,
            "peak_z_threshold": self.peak_z_threshold,
            "minimum_peak_distance_hz": self.minimum_peak_distance_hz,
        }
        for name, value in positive.items():
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and greater than zero")
        if not (0 <= self.frequency_min_hz < self.frequency_max_hz):
            raise ValueError("frequency limits must satisfy 0 <= min < max")
        if self.frequency_max_hz > self.sampling_rate_hz / 2:
            raise ValueError("frequency_max_hz cannot exceed the Nyquist frequency")
        if not (0 < self.minimum_segment_prevalence <= 1):
            raise ValueError("minimum_segment_prevalence must be in (0, 1]")
        if not (0 <= self.sample_rate_relative_tolerance <= 0.1):
            raise ValueError("sample_rate_relative_tolerance must be between 0 and 0.1")
        samples = self.segment_duration_s * self.sampling_rate_hz
        if not math.isclose(samples, round(samples), rel_tol=0, abs_tol=1e-9):
            raise ValueError("segment_duration_s * sampling_rate_hz must be an integer")

    @property
    def samples_per_segment(self) -> int:
        self.validate()
        return int(round(self.segment_duration_s * self.sampling_rate_hz))

    @property
    def frequency_resolution_hz(self) -> float:
        return 1.0 / self.segment_duration_s


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_jpk_header(path: Path) -> tuple[list[str], list[str], dict[str, str]]:
    metadata: dict[str, str] = {}
    columns: list[str] = []
    units: list[str] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                if not line.startswith("#"):
                    break
                content = line[1:].strip()
                if ":" not in content:
                    continue
                key, value = content.split(":", 1)
                metadata[key.strip()] = value.strip()
        columns = metadata.get("columns", "").split()
        units = metadata.get("units", "").split()
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Could not read JPK NanoTracker header: {exc}") from exc
    if not columns or len(columns) != len(units):
        raise ValueError("JPK NanoTracker header must declare matching columns and units")
    if len(columns) != len(set(columns)):
        raise ValueError("JPK NanoTracker header contains duplicate column names")
    return columns, units, metadata


def _iter_jpk_samples(
    path: Path,
    *,
    time_column: str,
    signal_column: str,
) -> Iterator[tuple[float, float]]:
    columns, units, _ = _parse_jpk_header(path)
    if time_column not in columns or signal_column not in columns:
        raise ValueError(
            f"Required JPK columns are missing: {time_column!r}, {signal_column!r}"
        )
    time_index = columns.index(time_column)
    signal_index = columns.index(signal_column)
    if units[time_index].strip().lower() not in {"s", "sec", "second", "seconds"}:
        raise ValueError(f"JPK time column must declare seconds, found {units[time_index]!r}")
    signal_unit = units[signal_index].strip()
    if not signal_unit:
        raise ValueError(f"JPK signal column {signal_column!r} has no declared unit")
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            for line_number, raw in enumerate(handle, start=1):
                line = raw.strip()
                if not line or line.startswith("#"):
                    continue
                fields = line.split()
                if len(fields) != len(columns):
                    raise ValueError(
                        f"Line {line_number}: expected {len(columns)} fields, found {len(fields)}"
                    )
                try:
                    timestamp = float(fields[time_index])
                    signal_value = float(fields[signal_index])
                except ValueError as exc:
                    raise ValueError(f"Line {line_number}: selected values must be numeric") from exc
                if not math.isfinite(timestamp) or not math.isfinite(signal_value):
                    raise ValueError(f"Line {line_number}: selected values must be finite")
                yield timestamp, signal_value
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Could not stream JPK NanoTracker export: {exc}") from exc


def _iter_csv_samples(
    path: Path,
    *,
    time_column: str,
    signal_column: str,
) -> Iterator[tuple[float, float]]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError("CSV has no header row")
            missing = {time_column, signal_column}.difference(reader.fieldnames)
            if missing:
                raise ValueError(f"CSV is missing required columns: {sorted(missing)}")
            for row_number, row in enumerate(reader, start=2):
                try:
                    timestamp = float(row[time_column])
                    signal_value = float(row[signal_column])
                except (TypeError, ValueError) as exc:
                    raise ValueError(
                        f"CSV row {row_number}: selected values must be numeric"
                    ) from exc
                if not math.isfinite(timestamp) or not math.isfinite(signal_value):
                    raise ValueError(f"CSV row {row_number}: selected values must be finite")
                yield timestamp, signal_value
    except OSError as exc:
        raise ValueError(f"Could not read CSV recording: {exc}") from exc


def _spectrum_and_peaks(
    segment: np.ndarray,
    *,
    config: CVP2025Config,
    segment_id: int,
    start_time_s: float,
) -> tuple[dict, list[dict]]:
    """Compute one paper-formula spectrum and transparently parameterized peaks."""
    n_samples = int(segment.size)
    if n_samples != config.samples_per_segment:
        raise ValueError("Segment length does not match the configured five-second window")
    if not np.all(np.isfinite(segment)):
        raise ValueError("Segment contains non-finite values")

    # The publication specifies a Hanning window and |FFT|^2 / N.
    window = np.hanning(n_samples)
    transformed = np.fft.rfft(segment * window)
    power_spectrum = (np.abs(transformed) ** 2) / n_samples
    frequencies = np.fft.rfftfreq(n_samples, d=1.0 / config.sampling_rate_hz)

    band_mask = (
        (frequencies >= config.frequency_min_hz)
        & (frequencies <= config.frequency_max_hz)
    )
    band_frequencies = frequencies[band_mask]
    band_power = power_spectrum[band_mask]
    if band_power.size < 5:
        raise ValueError("Frequency band contains too few FFT bins")

    # The paper cites Coombes-style baseline correction and van Brakel z-score
    # peak detection, but does not publish the exact VSAS code/parameters here.
    # This median-filter baseline + prominence/MAD detector is therefore an
    # inspectable independent approximation, not a claim of exact VSAS parity.
    baseline_bins = max(3, int(round(config.baseline_window_hz / config.frequency_resolution_hz)))
    if baseline_bins % 2 == 0:
        baseline_bins += 1
    baseline = median_filter(band_power, size=baseline_bins, mode="nearest")
    corrected = np.maximum(band_power - baseline, 0.0)

    residual = band_power - baseline
    residual_median = float(np.median(residual))
    mad = float(np.median(np.abs(residual - residual_median)))
    robust_sigma = 1.4826 * mad
    prominence_floor = max(
        config.peak_z_threshold * robust_sigma,
        np.finfo(np.float64).eps,
    )
    min_distance_bins = max(
        1,
        int(math.ceil(config.minimum_peak_distance_hz / config.frequency_resolution_hz)),
    )
    peak_indices, properties = find_peaks(
        corrected,
        prominence=prominence_floor,
        distance=min_distance_bins,
    )

    peaks: list[dict] = []
    if peak_indices.size:
        widths = peak_widths(corrected, peak_indices, rel_height=1.0)
        left_ips, right_ips = widths[2], widths[3]
        prominences = properties.get("prominences", np.zeros(peak_indices.size))
        for idx, left_ip, right_ip, prominence in zip(
            peak_indices, left_ips, right_ips, prominences
        ):
            left = max(0, int(math.floor(left_ip)))
            right = min(corrected.size - 1, int(math.ceil(right_ip)))
            if right <= left:
                continue
            x_values = band_frequencies[left : right + 1]
            y_values = corrected[left : right + 1]
            auc = float(np.sum((y_values[:-1] + y_values[1:]) * 0.5 * np.diff(x_values)))
            z_score = (
                float(prominence / robust_sigma)
                if robust_sigma > 0 else float("inf")
            )
            peaks.append(
                {
                    "segment_id": segment_id,
                    "start_time_s": start_time_s,
                    "frequency_hz": float(band_frequencies[idx]),
                    "prominence": float(prominence),
                    "robust_z_score": z_score,
                    "auc_ps_hz": auc,
                }
            )

    segment_report = {
        "segment_id": segment_id,
        "start_time_s": start_time_s,
        "end_time_s": start_time_s + config.segment_duration_s,
        "sample_count": n_samples,
        "detected_peak_count": len(peaks),
        "baseline_window_bins": baseline_bins,
        "noise_sigma_estimate": robust_sigma,
    }
    return segment_report, peaks


def _aggregate_peaks(
    segment_peaks: list[list[dict]],
    *,
    config: CVP2025Config,
) -> tuple[list[dict], list[list[float]], list[list[float]]]:
    """Cluster peak apices by the configured tolerance and construct segment features."""
    total_segments = len(segment_peaks)
    flattened = [peak for peaks in segment_peaks for peak in peaks]
    flattened.sort(key=lambda item: item["frequency_hz"])

    clusters: list[dict] = []
    for peak in flattened:
        if not clusters:
            clusters.append({"peaks": [peak]})
            continue
        center = float(np.median([item["frequency_hz"] for item in clusters[-1]["peaks"]]))
        if abs(float(peak["frequency_hz"]) - center) <= config.aggregation_tolerance_hz:
            clusters[-1]["peaks"].append(peak)
        else:
            clusters.append({"peaks": [peak]})

    aggregated: list[dict] = []
    for cluster in clusters:
        peaks = cluster["peaks"]
        per_segment: dict[int, dict] = {}
        for peak in peaks:
            segment_id = int(peak["segment_id"])
            existing = per_segment.get(segment_id)
            if existing is None or float(peak["auc_ps_hz"]) > float(existing["auc_ps_hz"]):
                per_segment[segment_id] = peak
        frequencies = [float(item["frequency_hz"]) for item in per_segment.values()]
        aucs = [float(item["auc_ps_hz"]) for item in per_segment.values()]
        prevalence = len(per_segment) / total_segments if total_segments else 0.0
        aggregated.append(
            {
                "frequency_hz": float(np.median(frequencies)),
                "segments_with_peak": len(per_segment),
                "total_segments": total_segments,
                "prevalence": prevalence,
                "mean_auc_ps_hz": float(np.mean(aucs)) if aucs else 0.0,
                "median_auc_ps_hz": float(np.median(aucs)) if aucs else 0.0,
                "sum_auc_ps_hz": float(np.sum(aucs)) if aucs else 0.0,
            }
        )

    retained = [
        item for item in aggregated
        if item["prevalence"] >= config.minimum_segment_prevalence
    ]
    retained.sort(key=lambda item: item["frequency_hz"])

    raw_matrix: list[list[float]] = []
    for segment_id in range(total_segments):
        row: list[float] = []
        for feature in retained:
            target = float(feature["frequency_hz"])
            candidates = [
                peak for peak in segment_peaks[segment_id]
                if abs(float(peak["frequency_hz"]) - target) <= config.aggregation_tolerance_hz
            ]
            row.append(
                max((float(item["auc_ps_hz"]) for item in candidates), default=0.0)
            )
        raw_matrix.append(row)

    scaled_matrix: list[list[float]] = []
    if raw_matrix and retained:
        matrix = np.asarray(raw_matrix, dtype=np.float64)
        means = np.mean(matrix, axis=0)
        stds = np.std(matrix, axis=0, ddof=0)
        safe_stds = np.where(stds > 0, stds, 1.0)
        scaled = (matrix - means) / safe_stds
        scaled[:, stds == 0] = 0.0
        scaled_matrix = scaled.tolist()

    return retained, raw_matrix, scaled_matrix


def _analyse_stream(
    samples: Iterable[tuple[float, float]],
    *,
    config: CVP2025Config,
    source_path: Path,
    source_format: str,
    signal_column: str,
    signal_unit: str,
    input_metadata: dict | None = None,
) -> dict:
    config.validate()
    segment_size = config.samples_per_segment
    buffer = np.empty(segment_size, dtype=np.float64)
    buffer_count = 0
    segment_peaks: list[list[dict]] = []
    segment_reports: list[dict] = []
    total_samples = 0
    first_time: float | None = None
    previous_time: float | None = None
    interval_count = 0
    interval_mean = 0.0
    interval_m2 = 0.0
    expected_dt = 1.0 / config.sampling_rate_hz
    tolerance = expected_dt * config.sample_rate_relative_tolerance
    segment_start = 0.0

    for timestamp, value in samples:
        if first_time is None:
            first_time = timestamp
            segment_start = timestamp
        if previous_time is not None:
            interval = timestamp - previous_time
            if interval <= 0:
                raise ValueError("Timestamps must be strictly increasing")
            if abs(interval - expected_dt) > tolerance:
                observed_rate = 1.0 / interval
                raise ValueError(
                    "Sampling interval does not match the selected 2025 profile: "
                    f"expected {config.sampling_rate_hz:g} Hz, observed about {observed_rate:g} Hz"
                )
            interval_count += 1
            delta = interval - interval_mean
            interval_mean += delta / interval_count
            interval_m2 += delta * (interval - interval_mean)

        buffer[buffer_count] = value
        buffer_count += 1
        total_samples += 1
        previous_time = timestamp

        if buffer_count == segment_size:
            segment_report, peaks = _spectrum_and_peaks(
                buffer,
                config=config,
                segment_id=len(segment_reports),
                start_time_s=segment_start,
            )
            segment_reports.append(segment_report)
            segment_peaks.append(peaks)
            buffer_count = 0
            segment_start = timestamp + expected_dt

    if total_samples < segment_size:
        raise ValueError(
            f"Recording has {total_samples} samples; at least {segment_size} "
            "are required for one complete 5-second segment"
        )

    aggregates, raw_features, scaled_features = _aggregate_peaks(
        segment_peaks,
        config=config,
    )
    observed_rate = (
        1.0 / interval_mean if interval_count and interval_mean > 0 else None
    )
    interval_cv = (
        math.sqrt(max(interval_m2 / interval_count, 0.0)) / interval_mean
        if interval_count and interval_mean > 0 else 0.0
    )
    return {
        "schema_version": "1.0",
        "tool": "cellvibe-cvp-2025",
        "status": "exploratory_independent_implementation",
        "source": {
            "filename": source_path.name,
            "sha256": _sha256(source_path),
            "format": source_format,
        },
        "acquisition": {
            "signal_column": signal_column,
            "signal_unit": signal_unit,
            "first_time_s": first_time,
            "last_time_s": previous_time,
            "elapsed_time_span_s": (
                float(previous_time - first_time)
                if previous_time is not None and first_time is not None else 0.0
            ),
            "actual_sample_count": total_samples,
            "estimated_sampling_rate_hz": observed_rate,
            "sample_interval_cv": interval_cv,
            "samples_per_segment": segment_size,
            "complete_segment_count": len(segment_reports),
            "discarded_tail_sample_count": buffer_count,
        },
        "method": {
            "profile_id": "topham_2025_single_cell_cvp",
            "sampling_rate_hz": config.sampling_rate_hz,
            "segment_duration_s": config.segment_duration_s,
            "segment_stride_s": config.segment_duration_s,
            "window": "numpy.hanning (symmetric Hann/Hanning window)",
            "power_spectrum_formula": "|FFT(windowed_segment)|^2 / N",
            "frequency_resolution_hz": config.frequency_resolution_hz,
            "nyquist_frequency_hz": config.sampling_rate_hz / 2.0,
            "frequency_band_hz": [
                config.frequency_min_hz,
                config.frequency_max_hz,
            ],
            "peak_detection": {
                "implementation": "median-filter baseline + scipy prominence peaks + robust MAD z-score",
                "classification": "independent approximation; not the authors' VSAS implementation",
                "baseline_window_hz": config.baseline_window_hz,
                "robust_z_threshold": config.peak_z_threshold,
                "minimum_peak_distance_hz": config.minimum_peak_distance_hz,
                "auc": "trapezoidal integral of positive baseline-corrected power around peak prominence width",
            },
            "aggregation": {
                "frequency_tolerance_hz": config.aggregation_tolerance_hz,
                "minimum_segment_prevalence": config.minimum_segment_prevalence,
                "prevalence_denominator": "complete 5-second segments in this recording",
                "missing_peak_feature_value": 0.0,
            },
            "scaling": "per-feature unit-variance z-score across segments; constant columns set to zero",
            "configuration": asdict(config),
        },
        "input_metadata": input_metadata or {},
        "segments": segment_reports,
        "aggregate_peaks": aggregates,
        "features": {
            "row_count": len(raw_features),
            "column_count": len(aggregates),
            "frequency_columns_hz": [
                float(item["frequency_hz"]) for item in aggregates
            ],
            "missing_peak_policy": "zero-filled for feature matrix only",
            "raw_auc_matrix": raw_features,
            "unit_variance_scaled_matrix": scaled_features,
        },
        "scope": {
            "paper_equivalent_implementation_claimed": False,
            "official_vsas_reproduced": False,
            "pca_fit_performed": False,
            "biological_inference_performed": False,
            "treatment_effect_estimated": False,
            "validated_integrity_metric": False,
            "note": (
                "This run implements the published 2025 segmentation, Hann-window, "
                "FFT power formula and broad frequency window. Peak detection is an "
                "inspectable approximation because the exact VSAS code/tuning is not "
                "specified in the paper. A run on public 2026 100-kHz files is rejected "
                "by this 20-kHz profile."
            ),
        },
    }


def analyze_jpk_nanotracker_2025(
    path: str | Path,
    *,
    config: CVP2025Config | None = None,
    time_column: str = "time",
    signal_column: str = "xSignal1",
) -> dict:
    """Stream and analyse a JPK NanoTracker 2 TEXT EXPORT under the 20-kHz profile."""
    source = Path(path)
    if not source.is_file():
        raise ValueError(f"Input file does not exist: {source}")
    cfg = config or CVP2025Config()
    cfg.validate()

    # Reuse the existing strict parser before the second streaming pass. This
    # rejects malformed rows, bad units, incomplete headers and non-monotonic time.
    intake = read_jpk_nanotracker_text(source, time_column=time_column)
    if signal_column not in intake.columns:
        raise ValueError(f"Signal column {signal_column!r} is not in the JPK export")
    signal_index = intake.columns.index(signal_column)
    signal_unit = intake.units[signal_index]
    if any("Header declares" in warning for warning in intake.warnings):
        raise ValueError("JPK export row count disagrees with its declared point count")
    if any("Observed time span" in warning for warning in intake.warnings):
        raise ValueError("JPK export duration disagrees with its declared duration")
    if intake.estimated_sampling_rate_hz is None:
        raise ValueError("Could not establish the JPK sampling rate")
    rate_error = abs(intake.estimated_sampling_rate_hz - cfg.sampling_rate_hz) / cfg.sampling_rate_hz
    if rate_error > cfg.sample_rate_relative_tolerance:
        raise ValueError(
            f"JPK export sampling rate is {intake.estimated_sampling_rate_hz:.6g} Hz; "
            f"the 2025 profile requires {cfg.sampling_rate_hz:.6g} Hz"
        )

    return _analyse_stream(
        _iter_jpk_samples(
            source,
            time_column=time_column,
            signal_column=signal_column,
        ),
        config=cfg,
        source_path=source,
        source_format="jpk_nanotracker_text_export",
        signal_column=signal_column,
        signal_unit=signal_unit,
        input_metadata={
            "instrument": intake.instrument,
            "source_software": intake.source_software,
            "acquisition_date": intake.acquisition_date,
            "declared_point_count": intake.declared_point_count,
            "declared_duration_s": intake.declared_duration_s,
            "calibration_slot": intake.calibration_slots[signal_index],
        },
    )


def analyze_csv_2025(
    path: str | Path,
    *,
    config: CVP2025Config | None = None,
    time_column: str = "time_s",
    signal_column: str = "signal",
    signal_unit: str,
) -> dict:
    """Stream a CSV with elapsed seconds and a declared native signal unit."""
    source = Path(path)
    if not source.is_file():
        raise ValueError(f"Input file does not exist: {source}")
    if not signal_unit.strip():
        raise ValueError("signal_unit must be declared explicitly for CSV input")
    cfg = config or CVP2025Config()
    return _analyse_stream(
        _iter_csv_samples(
            source,
            time_column=time_column,
            signal_column=signal_column,
        ),
        config=cfg,
        source_path=source,
        source_format="csv",
        signal_column=signal_column,
        signal_unit=signal_unit.strip(),
        input_metadata={
            "time_column": time_column,
            "time_unit": "seconds (explicitly required)",
            "signal_unit": signal_unit.strip(),
        },
    )


def write_feature_csv(report: dict, output_path: str | Path) -> None:
    """Write the segment × retained-frequency AUC matrix to CSV."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    frequencies = report["features"]["frequency_columns_hz"]
    matrix = report["features"]["raw_auc_matrix"]
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(["segment_id", *[f"auc_{value:.4f}_Hz" for value in frequencies]])
        for segment_id, row in enumerate(matrix):
            writer.writerow([segment_id, *row])


def write_peak_csv(report: dict, output_path: str | Path) -> None:
    """Write recording-level frequency clusters and prevalence to CSV."""
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    peaks = report["aggregate_peaks"]
    columns = [
        "frequency_hz",
        "segments_with_peak",
        "total_segments",
        "prevalence",
        "mean_auc_ps_hz",
        "median_auc_ps_hz",
        "sum_auc_ps_hz",
    ]
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        writer.writerows(peaks)
