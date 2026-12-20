"""Audit real GSE314685 U251-LIFU matrix schemas without biological inference.

This check is intentionally conservative because the GEO sample records list
Homo sapiens but also expose an "Assembly: mm10" annotation. That conflict must
be resolved before these matrices are used as human gene-expression evidence.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import re
from pathlib import Path


EXPECTED_SAMPLES = {
    "GSM9409358": ("U251cells,control1", "sham_control"),
    "GSM9409359": ("U251cells,control2", "sham_control"),
    "GSM9409360": ("U251cells,control3", "sham_control"),
    "GSM9409361": ("U251cells,ultrasound1", "LIFU_1Wcm2_40s"),
    "GSM9409362": ("U251cells,ultrasound2", "LIFU_1Wcm2_40s"),
    "GSM9409363": ("U251cells,ultrasound3", "LIFU_1Wcm2_40s"),
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_matrix(path: Path) -> dict:
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    # Detect the text encoding from the decompressed byte-order mark.
    with opener(path, "rb") as probe:
        prefix = probe.read(4)
    if prefix.startswith((b"\\xff\\xfe", b"\\xfe\\xff")):
        encoding = "utf-16"
    else:
        encoding = "utf-8-sig"
    with opener(path, "rt", encoding=encoding, newline="") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader, None)
        if not header or len(header) < 2:
            raise ValueError(f"{path.name}: missing matrix header")
        header = [item.strip() for item in header]
        if not header[0]:
            header[0] = "feature_id"

        sample_columns = header[1:]
        exact_hits = {
            sample_id: column
            for sample_id, (column, _) in EXPECTED_SAMPLES.items()
            if column in sample_columns
        }
        lower_lookup = {col.lower().replace(" ", ""): col for col in sample_columns}
        normalized_hits = {}
        for sample_id, (expected, _) in EXPECTED_SAMPLES.items():
            key = expected.lower().replace(" ", "")
            if expected not in sample_columns and key in lower_lookup:
                normalized_hits[sample_id] = lower_lookup[key]

        feature_count = 0
        seen_features: set[str] = set()
        prefix_counts: dict[str, int] = {}
        min_value = None
        max_value = None
        zero_count = 0
        negative_count = 0
        fractional_count = 0
        missing_count = 0
        nonnumeric_count = 0
        integer_count = 0
        first_features = []
        first_rows = []
        total_numeric = 0

        for row_number, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"{path.name} line {row_number}: expected {len(header)} fields, got {len(row)}"
                )
            feature = row[0].strip()
            if not feature:
                raise ValueError(f"{path.name} line {row_number}: blank feature ID")
            if feature in seen_features:
                raise ValueError(f"{path.name} line {row_number}: duplicate feature ID {feature}")
            seen_features.add(feature)
            feature_count += 1
            if len(first_features) < 10:
                first_features.append(feature)
            match = re.match(r"^(ENS[A-Z]*G)\d+", feature)
            prefix = match.group(1) if match else ("symbol_or_other")
            prefix_counts[prefix] = prefix_counts.get(prefix, 0) + 1

            numeric_preview = []
            for column_index, raw in enumerate(row[1:], start=1):
                raw = raw.strip()
                if not raw:
                    missing_count += 1
                    continue
                try:
                    value = float(raw)
                except ValueError:
                    nonnumeric_count += 1
                    continue
                if not math.isfinite(value):
                    nonnumeric_count += 1
                    continue
                total_numeric += 1
                if value == 0:
                    zero_count += 1
                if value < 0:
                    negative_count += 1
                if not value.is_integer():
                    fractional_count += 1
                else:
                    integer_count += 1
                min_value = value if min_value is None else min(min_value, value)
                max_value = value if max_value is None else max(max_value, value)
                if len(numeric_preview) < 6:
                    numeric_preview.append(value)
            if len(first_rows) < 5:
                first_rows.append({"feature_id": feature, "first_values": numeric_preview})

    return {
        "filename": path.name,
        "size_bytes": path.stat().st_size,
        "sha256": sha256(path),
        "header": header,
        "feature_id_column": header[0],
        "sample_column_count": len(sample_columns),
        "sample_columns": sample_columns,
        "expected_geo_sample_title_exact_matches": exact_hits,
        "expected_geo_sample_title_case_space_matches": normalized_hits,
        "feature_count": feature_count,
        "first_feature_ids": first_features,
        "feature_id_prefix_counts": prefix_counts,
        "numeric_value_count": total_numeric,
        "missing_value_count": missing_count,
        "nonnumeric_or_nonfinite_count": nonnumeric_count,
        "minimum_value": min_value,
        "maximum_value": max_value,
        "zero_value_count": zero_count,
        "negative_value_count": negative_count,
        "fractional_value_count": fractional_count,
        "integer_value_count": integer_count,
        "first_rows_preview": first_rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gene-count", type=Path, required=True)
    parser.add_argument("--fpkm", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    count_report = read_matrix(args.gene_count)
    fpkm_report = read_matrix(args.fpkm)
    sample_ids = list(EXPECTED_SAMPLES)
    count_cols = set(count_report["sample_columns"])
    fpkm_cols = set(fpkm_report["sample_columns"])

    source_audit = {
        "series_accession": "GSE314685",
        "title": "The Piezo1-ATF3-PPP1r15a axis transduces mechanical stress into apoptosis in glioma under low-intensity focused ultrasound",
        "publication": "Cancers 2026, 18(9), 1445; published 2026-04-30",
        "publication_doi": "10.3390/cancers18091445",
        "geo_series_url": "https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE314685",
        "organism_reported_by_geo": "Homo sapiens",
        "assembly_reported_in_sample_records": "mm10",
        "assembly_species_conflict": True,
        "assembly_conflict_note": (
            "GEO sample records describe U251 human GBM cells and Homo sapiens, but list Assembly: mm10. "
            "Do not assume the gene identifiers or expression matrices are human-compatible until the authors "
            "or the matrix identifiers/reference files resolve this discrepancy."
        ),
        "reported_exposure": {
            "modality": "low-intensity focused ultrasound",
            "spatial_peak_temporal_average_intensity": "1 W/cm2",
            "exposure_duration": "40 s",
            "duty_cycle": "50%",
            "transducer_diameter": "2 cm",
            "focal_length": "12.5 mm +/- 15%",
            "coupling_medium": "ultrasound coupling gel",
            "control": "sham-exposed controls",
            "frequency": "not specified in the GEO record and not confirmed in the accessible methods",
        },
        "groups": {
            "sham_control": [
                "GSM9409358",
                "GSM9409359",
                "GSM9409360",
            ],
            "LIFU_1Wcm2_40s": [
                "GSM9409361",
                "GSM9409362",
                "GSM9409363",
            ],
        },
        "count_matrix": count_report,
        "fpkm_matrix": fpkm_report,
        "all_expected_samples_in_count_headers": all(
            column in count_cols
            for column, _ in EXPECTED_SAMPLES.values()
        ),
        "all_expected_samples_in_fpkm_headers": all(
            column in fpkm_cols
            for column, _ in EXPECTED_SAMPLES.values()
        ),
        "count_values_integer_and_nonnegative": (
            count_report["negative_value_count"] == 0
            and count_report["fractional_value_count"] == 0
            and count_report["nonnumeric_or_nonfinite_count"] == 0
        ),
        "fpkm_values_nonnegative": (
            fpkm_report["negative_value_count"] == 0
            and fpkm_report["nonnumeric_or_nonfinite_count"] == 0
        ),
        "analysis_performed": False,
        "biological_interpretation_performed": False,
        "recommendation": (
            "Audit file structure and source metadata first. Resolve the mm10-versus-Homo-sapiens discrepancy "
            "before mapping markers, calculating differential expression or comparing this study with other "
            "human U251 datasets. No treatment effect is inferred by this audit."
        ),
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "GSE314685_source_audit.json").write_text(
        json.dumps(source_audit, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    summary = [
        "# GSE314685 source audit",
        "",
        "This audit reports file structure and source annotations only. No expression analysis was performed.",
        "",
        f"- Count matrix: {count_report['feature_count']:,} features × {count_report['sample_column_count']} sample columns.",
        f"- FPKM matrix: {fpkm_report['feature_count']:,} features × {fpkm_report['sample_column_count']} sample columns.",
        f"- Count matrix first-column examples: {', '.join(count_report['first_feature_ids'][:5])}.",
        f"- Count feature ID prefixes: {json.dumps(count_report['feature_id_prefix_counts'], sort_keys=True)}.",
        f"- Expected GEO title matches in count matrix: {len(count_report['expected_geo_sample_title_exact_matches']) + len(count_report['expected_geo_sample_title_case_space_matches'])}/6.",
        f"- Count file integer/non-negative check: {source_audit['count_values_integer_and_nonnegative']}.",
        "",
        "## Source annotation conflict",
        "",
        "GEO reports Homo sapiens / U251 cells, but individual sample records list Assembly: mm10. Treat this as a blocking provenance issue until resolved; do not infer human gene expression from the matrix based only on the GEO species field.",
        "",
        "## Reported exposure",
        "",
        "- LIFU, 1 W/cm² SPTA, 40 seconds, 50% duty cycle.",
        "- 2 cm transducer diameter; focal length 12.5 mm ± 15%; ultrasound coupling gel.",
        "- Sham-exposed controls.",
        "- The exact acoustic frequency is not established from the accessible record.",
        "",
    ]
    (args.output_dir / "GSE314685_source_audit.md").write_text(
        "\n".join(summary), encoding="utf-8"
    )
    print("\n".join(summary))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
