from __future__ import annotations

import pytest

tifffile = pytest.importorskip("tifffile")
import numpy as np

from cellvibe.modalities.acoustic import ModalityValidationError
from cellvibe.modalities.microscopy import inspect_tiff_metadata


def test_inspects_ome_tiff_axes_and_physical_metadata_without_pixels(tmp_path):
    source = tmp_path / "timelapse.ome.tif"
    pixels = np.zeros((5, 2, 32, 32), dtype=np.uint16)
    tifffile.imwrite(
        source,
        pixels,
        ome=True,
        metadata={
            "axes": "TCYX",
            "Channel": {"Name": ["Brightfield", "GFP"]},
            "PhysicalSizeX": 0.25,
            "PhysicalSizeXUnit": "µm",
            "PhysicalSizeY": 0.25,
            "PhysicalSizeYUnit": "µm",
            "TimeIncrement": 2.0,
            "TimeIncrementUnit": "s",
        },
    )

    report = inspect_tiff_metadata(source)

    assert report["format"]["type"] == "ome_tiff"
    assert report["series"][0]["axes"] == "TCYX"
    assert report["series"][0]["shape"] == [5, 2, 32, 32]
    assert report["ome_pixels_metadata"]["PhysicalSizeX"] == "0.25"
    assert report["ome_pixels_metadata"]["TimeIncrement"] == "2.0"
    assert [channel["name"] for channel in report["channels"]] == ["Brightfield", "GFP"]
    assert report["scope"]["pixel_data_loaded"] is False


def test_inspects_plain_tiff_without_ome_metadata(tmp_path):
    source = tmp_path / "single.tif"
    tifffile.imwrite(source, np.zeros((12, 14), dtype=np.uint8))

    report = inspect_tiff_metadata(source)

    assert report["format"]["type"] == "tiff"
    assert report["format"]["ome_metadata_present"] is False
    assert report["series"][0]["shape"] == [12, 14]


def test_rejects_non_tiff_extension(tmp_path):
    source = tmp_path / "image.png"
    source.write_bytes(b"not a tiff")

    with pytest.raises(ModalityValidationError, match="supports .tif"):
        inspect_tiff_metadata(source)
