"""Metadata-only inspection for TIFF and OME-TIFF microscopy stacks."""

from __future__ import annotations

import hashlib
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from cellvibe.modalities.acoustic import ModalityValidationError


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_tiff_metadata(path: str | Path) -> dict[str, Any]:
    """Inspect TIFF series axes/dimensions and OME physical metadata.

    Pixel arrays are not loaded. Channel names and OME physical sizes are reported
    when present; no segmentation, tracking, intensity measurement or phenotype
    inference is performed.
    """
    source = Path(path)
    if not source.is_file():
        raise ModalityValidationError(f"Input file does not exist: {source}")
    if source.suffix.lower() not in {".tif", ".tiff"}:
        raise ModalityValidationError("Microscopy metadata inspection supports .tif and .tiff")

    try:
        import tifffile
    except ImportError as exc:
        raise ModalityValidationError(
            "TIFF inspection requires tifffile. Install with: "
            "python -m pip install -e \'.[imaging]'"
        ) from exc

    try:
        with tifffile.TiffFile(source) as image:
            ome_xml = image.ome_metadata
            series_records = []
            for index, series in enumerate(image.series):
                series_records.append({
                    "index": index,
                    "name": series.name,
                    "axes": series.axes,
                    "shape": list(series.shape),
                    "dtype": str(series.dtype),
                    "page_count": len(series.pages),
                })
            root_attributes: dict[str, Any] = {}
            channel_names: list[dict[str, Any]] = []
            if ome_xml:
                root = ET.fromstring(ome_xml)
                pixels = next(
                    (node for node in root.iter() if node.tag.endswith("Pixels")),
                    None,
                )
                if pixels is not None:
                    for key in (
                        "DimensionOrder",
                        "Type",
                        "SizeX",
                        "SizeY",
                        "SizeZ",
                        "SizeC",
                        "SizeT",
                        "PhysicalSizeX",
                        "PhysicalSizeXUnit",
                        "PhysicalSizeY",
                        "PhysicalSizeYUnit",
                        "PhysicalSizeZ",
                        "PhysicalSizeZUnit",
                        "TimeIncrement",
                        "TimeIncrementUnit",
                    ):
                        if key in pixels.attrib:
                            root_attributes[key] = pixels.attrib[key]
                for channel_index, channel in enumerate(
                    node for node in root.iter() if node.tag.endswith("Channel")
                ):
                    channel_names.append({
                        "index": channel_index,
                        "name": channel.attrib.get("Name"),
                        "id": channel.attrib.get("ID"),
                        "samples_per_pixel": channel.attrib.get("SamplesPerPixel"),
                    })
    except (OSError, ValueError, ET.ParseError) as exc:
        raise ModalityValidationError(f"Could not inspect TIFF metadata: {exc}") from exc

    return {
        "inspection_schema_version": "1.0",
        "tool": "cellvibe-inspect",
        "input": {
            "filename": source.name,
            "size_bytes": source.stat().st_size,
            "sha256": _sha256(source),
        },
        "format": {
            "type": "ome_tiff" if ome_xml else "tiff",
            "ome_metadata_present": ome_xml is not None,
            "series_count": len(series_records),
        },
        "series": series_records,
        "ome_pixels_metadata": root_attributes,
        "channels": channel_names,
        "scope": {
            "pixel_data_loaded": False,
            "pixel_values_analysed": False,
            "segmentation_performed": False,
            "tracking_performed": False,
            "biological_interpretation_performed": False,
            "note": (
                "Metadata only. Confirm physical pixel size, frame interval, channel identity, "
                "exposure settings, z-spacing and image provenance before quantitative imaging analysis."
            ),
        },
    }
