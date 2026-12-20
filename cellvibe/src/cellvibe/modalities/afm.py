"""Read-only parser for a documented four-column JPK NanoWizard text export.

The mapping is explicitly scoped to the public INSIGNEO AFM_glycocalyx example:
cantilever height [m], cantilever vertical deflection [N], series time [s],
segment time [s]. Do not assume every JPK export uses this exact layout.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cellvibe.modalities.acoustic import ModalityValidationError


@dataclass(frozen=True)
class JpkTextCurve:
    """One parsed force curve in the documented example text-export layout."""

    cantilever_height_m: tuple[float, ...]
    cantilever_vertical_deflection_n: tuple[float, ...]
    series_time_s: tuple[float, ...]
    segment_time_s: tuple[float, ...]
    comment_lines: tuple[str, ...]
    source_filename: str

    @property
    def sample_count(self) -> int:
        return len(self.cantilever_height_m)


def read_jpk_four_column_text(path: str | Path) -> JpkTextCurve:
    """Parse whitespace/comma/tab separated numeric rows after # comments.

    No baseline correction, contact-point detection, calibration, force
    conversion, indentation calculation or modulus fitting is performed.
    """
    source = Path(path)
    if not source.is_file():
        raise ModalityValidationError(f"Input file does not exist: {source}")

    columns: list[list[float]] = [[], [], [], []]
    comments: list[str] = []
    try:
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            for line_number, line in enumerate(handle, start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                if stripped.startswith("#"):
                    comments.append(stripped[1:].strip())
                    continue

                fields = [field for field in re.split(r"[\s,;]+", stripped) if field]
                if len(fields) != 4:
                    raise ModalityValidationError(
                        f"Line {line_number}: expected exactly 4 numeric columns; "
                        f"found {len(fields)}. Confirm this is the documented JPK text-export layout."
                    )
                try:
                    values = [float(field) for field in fields]
                except ValueError as exc:
                    raise ModalityValidationError(
                        f"Line {line_number}: non-numeric content outside a # comment"
                    ) from exc
                if not all(math.isfinite(value) for value in values):
                    raise ModalityValidationError(
                        f"Line {line_number}: all four values must be finite"
                    )
                for column, value in zip(columns, values):
                    column.append(value)
    except UnicodeDecodeError as exc:
        raise ModalityValidationError(
            "Input is not UTF-8 text. Export a documented text copy; do not edit the native file."
        ) from exc
    except OSError as exc:
        raise ModalityValidationError(f"Could not read AFM text export: {exc}") from exc

    if len(columns[0]) < 3:
        raise ModalityValidationError(
            f"At least 3 numeric rows are required; found {len(columns[0])}"
        )

    series_time = columns[2]
    if any(series_time[index] < series_time[index - 1] for index in range(1, len(series_time))):
        raise ModalityValidationError(
            "Series time must be non-decreasing in this export layout; "
            "check for concatenated curves or segment resets."
        )

    return JpkTextCurve(
        cantilever_height_m=tuple(columns[0]),
        cantilever_vertical_deflection_n=tuple(columns[1]),
        series_time_s=tuple(columns[2]),
        segment_time_s=tuple(columns[3]),
        comment_lines=tuple(comments),
        source_filename=source.name,
    )


def summarise_jpk_text_curve(curve: JpkTextCurve) -> dict[str, Any]:
    """Return descriptive column ranges without deriving stiffness or modulus."""
    if curve.sample_count < 3:
        raise ModalityValidationError("Curve must contain at least 3 samples")

    fields = {
        "cantilever_height_m": curve.cantilever_height_m,
        "cantilever_vertical_deflection_n": curve.cantilever_vertical_deflection_n,
        "series_time_s": curve.series_time_s,
        "segment_time_s": curve.segment_time_s,
    }
    summary: dict[str, Any] = {
        "source_filename": curve.source_filename,
        "sample_count": curve.sample_count,
        "columns": {},
        "scope": {
            "calibration_applied": False,
            "contact_point_detected": False,
            "indentation_computed": False,
            "youngs_modulus_computed": False,
            "biological_interpretation_performed": False,
            "note": (
                "Descriptive ranges only. AFM calibration, probe geometry, contact-point "
                "detection, indentation model and substrate correction are required before "
                "any modulus or stiffness estimate."
            ),
        },
    }
    for name, values in fields.items():
        summary["columns"][name] = {
            "unit": {
                "cantilever_height_m": "m",
                "cantilever_vertical_deflection_n": "N (as labelled in the referenced example export)",
                "series_time_s": "s",
                "segment_time_s": "s",
            }[name],
            "minimum": min(values),
            "maximum": max(values),
            "peak_to_peak": max(values) - min(values),
        }
    return summary
