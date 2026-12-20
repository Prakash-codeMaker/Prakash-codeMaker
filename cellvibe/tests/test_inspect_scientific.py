from __future__ import annotations

import json

import h5py
import numpy as np
import pytest
from scipy.io import savemat

from cellvibe.inspect import (
    FileInspectionError,
    inspect_hdf5_file,
    inspect_mat_file,
)


def test_inspects_classic_mat_variables_without_loading_values(tmp_path):
    source = tmp_path / "transducer.mat"
    savemat(
        source,
        {
            "time_s": np.linspace(0, 1, 11),
            "hydrophone_voltage_mV": np.zeros((4, 5, 11)),
        },
    )

    report = inspect_mat_file(source)

    assert report["format"]["type"] == "matlab_classic"
    assert report["format"]["variable_count"] == 2
    variables = {variable["name"]: variable for variable in report["variables"]}
    assert variables["time_s"]["shape"] == [1, 11]
    assert variables["hydrophone_voltage_mV"]["shape"] == [4, 5, 11]
    assert variables["hydrophone_voltage_mV"]["matlab_class"] == "double"
    assert report["scope"]["variable_values_loaded"] is False


def test_inspects_hdf5_structure_without_loading_payloads(tmp_path):
    source = tmp_path / "channel_data.h5"
    with h5py.File(source, "w") as handle:
        handle.attrs["study"] = "synthetic test"
        group = handle.create_group("acquisition")
        group.create_dataset(
            "raw_voltage",
            shape=(8, 16, 1024),
            dtype="float32",
            chunks=(1, 16, 1024),
            compression="gzip",
        )

    report = inspect_hdf5_file(source)

    assert report["format"]["type"] == "hdf5_container"
    assert report["format"]["dataset_count"] == 1
    dataset = next(item for item in report["objects"] if item["kind"] == "dataset")
    assert dataset["path"] == "/acquisition/raw_voltage"
    assert dataset["shape"] == [8, 16, 1024]
    assert dataset["dtype"] == "float32"
    assert dataset["compression"] == "gzip"
    assert report["scope"]["dataset_values_loaded"] is False


def test_detects_matlab_v73_hdf5_container(tmp_path):
    source = tmp_path / "matlab_v73.mat"
    with h5py.File(source, "w") as handle:
        handle.create_dataset("transmit_waveform", data=np.zeros((1, 128)))

    report = inspect_mat_file(source)

    assert report["format"]["type"] == "matlab_v7_3_hdf5"
    assert report["format"]["dataset_count"] == 1


def test_hdf5_object_limit_is_enforced(tmp_path):
    source = tmp_path / "many.h5"
    with h5py.File(source, "w") as handle:
        handle.create_dataset("one", data=np.ones(2))
        handle.create_dataset("two", data=np.ones(2))

    with pytest.raises(FileInspectionError, match="exceeds inspection limit"):
        inspect_hdf5_file(source, max_objects=1)


def test_mat_variable_limit_is_enforced(tmp_path):
    source = tmp_path / "many.mat"
    savemat(source, {"a": np.ones(2), "b": np.ones(2)})

    with pytest.raises(FileInspectionError, match="exceeds inspection limit"):
        inspect_mat_file(source, max_objects=1)


def test_rejects_corrupted_hdf5_file(tmp_path):
    source = tmp_path / "corrupted.h5"
    source.write_bytes(b"not an HDF5 file")

    with pytest.raises(FileInspectionError, match="Could not inspect HDF5 structure"):
        inspect_hdf5_file(source)


def test_mat_report_is_json_serialisable(tmp_path):
    source = tmp_path / "serialisable.mat"
    savemat(source, {"waveform": np.arange(10)})

    json.dumps(inspect_mat_file(source))


def test_rejects_wrong_hdf5_extension(tmp_path):
    source = tmp_path / "data.csv"
    source.write_text("not hdf5", encoding="utf-8")

    with pytest.raises(FileInspectionError, match="supports .h5 and .hdf5"):
        inspect_hdf5_file(source)
