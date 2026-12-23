import json
from pathlib import Path


TEMPLATE_PATH = Path(__file__).resolve().parents[1] / "recording_metadata.template.json"


def load_template() -> dict:
    return json.loads(TEMPLATE_PATH.read_text(encoding="utf-8"))


def test_recording_metadata_template_is_valid_json():
    metadata = load_template()
    assert metadata["metadata_schema_version"] == "0.2.0"
    assert metadata["status"] == "template_only_not_yet_verified_against_instrument_export"


def test_acoustic_measurement_provenance_fields_exist():
    metadata = load_template()

    sensor = metadata["acoustic_measurement"]
    for key in (
        "sensor_model",
        "calibration_certificate_reference",
        "calibration_valid_frequency_min_hz",
        "calibration_valid_frequency_max_hz",
        "measurement_chain_response_reference",
        "sensor_position_coordinates_mm",
        "native_measured_quantity",
        "native_unit",
        "raw_measurement_file",
    ):
        assert key in sensor

    output = metadata["acoustic_output"]
    for key in (
        "measurement_status",
        "peak_positive_pressure_pa",
        "peak_negative_pressure_pa",
        "intensity_spta_w_cm2",
        "derived_quantity_method",
        "expanded_uncertainty_percent",
        "uncertainty_budget_reference",
    ):
        assert key in output


def test_measured_values_are_not_filled_with_assumptions():
    metadata = load_template()

    assert metadata["acoustic_output"]["measurement_status"] == "not_measured"
    assert metadata["acoustic_output"]["peak_positive_pressure_pa"] is None
    assert metadata["acoustic_output"]["peak_negative_pressure_pa"] is None
    assert metadata["acoustic_output"]["intensity_spta_w_cm2"] is None
    assert metadata["acoustic_measurement"]["calibration_certificate_reference"] is None
    assert metadata["temperature"]["time_series_file"] is None


def test_existing_exposure_and_sample_fields_remain_available():
    metadata = load_template()

    assert metadata["sample"]["cell_line"] == "U251"
    assert "frequency_hz" in metadata["exposure"]
    assert "duty_cycle_percent" in metadata["exposure"]
    assert "duration_s" in metadata["exposure"]
