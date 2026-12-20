from __future__ import annotations

import json
from pathlib import Path


def load_profiles():
    root = Path(__file__).parents[1]
    path = root / "references" / "cvp_method_profiles.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_2025_profile_sampling_arithmetic_is_consistent():
    profiles = load_profiles()["profiles"]
    profile = next(item for item in profiles if item["id"] == "topham_2025_single_cell_cvp")
    acq = profile["acquisition"]

    assert acq["sampling_rate_hz"] == 20_000
    assert acq["segment_duration_s"] == 5
    assert acq["samples_per_segment"] == acq["sampling_rate_hz"] * acq["segment_duration_s"]
    assert acq["nyquist_hz"] == acq["sampling_rate_hz"] / 2
    assert acq["frequency_bin_spacing_hz"] == 1 / acq["segment_duration_s"]


def test_2026_profile_sampling_arithmetic_is_consistent():
    profiles = load_profiles()["profiles"]
    profile = next(item for item in profiles if item["id"] == "topham_2026_cohort_cvp")
    acq = profile["acquisition"]

    assert acq["recording_duration_s"] * acq["sampling_rate_hz"] == acq["expected_samples_per_recording"]
    assert acq["nyquist_hz"] == acq["sampling_rate_hz"] / 2
    assert acq["frequency_bin_spacing_hz"] == 1 / acq["recording_duration_s"]


def test_profiles_remain_distinct_and_guardrails_are_explicit():
    data = load_profiles()
    profiles = {item["id"]: item for item in data["profiles"]}

    assert profiles["topham_2025_single_cell_cvp"]["acquisition"]["sampling_rate_hz"] != profiles["topham_2026_cohort_cvp"]["acquisition"]["sampling_rate_hz"]
    assert profiles["topham_2025_single_cell_cvp"]["multivariate_model_processing"]["multivariate_model"] == "PCA"
    assert profiles["topham_2026_cohort_cvp"]["spectral_and_feature_processing"]["classifier"] == "PLS-DA"
    assert any("Never pool" in rule for rule in data["guardrails"])
