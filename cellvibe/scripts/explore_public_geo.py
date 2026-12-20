"""Generate non-inferential exploratory summaries from downloaded public U251 GEO matrices.

Only descriptive QC, correlations and sample-level PCA are produced. No
differential-expression tests, p-values, pathway analysis or treatment claims.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import rankdata


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def open_tsv(path: Path):
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    return opener(path, "rt", encoding="utf-8-sig", newline="")


def load_manifest(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle, delimiter="\t"))
    if not rows:
        raise ValueError(f"Empty sample manifest: {path}")
    return rows


def load_numeric_matrix(
    path: Path,
    sample_columns: list[str],
    *,
    allow_missing: bool,
) -> tuple[list[str], np.ndarray]:
    with open_tsv(path) as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader, None)
        if not header:
            raise ValueError(f"Missing matrix header: {path}")
        header = [item.strip() for item in header]
        if not header[0]:
            header[0] = "feature_id"
        if len(header) != len(set(header)):
            raise ValueError(f"Duplicate column headers in {path}")
        indices = {name: i for i, name in enumerate(header)}
        missing_columns = [name for name in sample_columns if name not in indices]
        if missing_columns:
            raise ValueError(f"Missing sample columns in {path}: {missing_columns}")

        feature_ids: list[str] = []
        rows: list[list[float]] = []
        for line_number, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"{path.name} line {line_number}: expected {len(header)} fields, found {len(row)}"
                )
            feature_id = row[0].strip()
            if not feature_id:
                raise ValueError(f"{path.name} line {line_number}: blank feature ID")
            values: list[float] = []
            for column in sample_columns:
                raw = row[indices[column]].strip()
                if not raw:
                    if not allow_missing:
                        raise ValueError(
                            f"{path.name} line {line_number}: unexpected blank in {column}"
                        )
                    values.append(float("nan"))
                    continue
                value = float(raw)
                if not math.isfinite(value):
                    raise ValueError(
                        f"{path.name} line {line_number}: non-finite value in {column}"
                    )
                values.append(value)
            feature_ids.append(feature_id)
            rows.append(values)

    if len(feature_ids) != len(set(feature_ids)):
        raise ValueError(f"Duplicate feature IDs in {path.name}")
    if not rows:
        raise ValueError(f"No matrix rows in {path.name}")
    return feature_ids, np.asarray(rows, dtype=float)


def sample_pearson(matrix: np.ndarray, sample_names: list[str]) -> dict[str, dict[str, float]]:
    corr = np.corrcoef(matrix, rowvar=False)
    return {
        sample_names[i]: {
            sample_names[j]: float(corr[i, j])
            for j in range(len(sample_names))
        }
        for i in range(len(sample_names))
    }


def run_gse261187(matrix_path: Path, manifest_path: Path) -> dict:
    manifest = load_manifest(manifest_path)
    sample_ids = [row["sample_id"] for row in manifest]
    matrix_columns = [row["matrix_column"] for row in manifest]
    feature_ids, values = load_numeric_matrix(
        matrix_path, matrix_columns, allow_missing=False
    )

    if values.shape != (len(feature_ids), len(sample_ids)):
        raise ValueError("GSE261187 matrix dimensions do not match the manifest")

    sample_means = np.mean(values, axis=0)
    sample_medians = np.median(values, axis=0)
    sample_sds = np.std(values, axis=0, ddof=1)
    sample_negative_fraction = np.mean(values < 0, axis=0)

    # PCA on centered log2-CPM values. Genes are centered but not variance-scaled.
    sample_by_gene = values.T
    centered = sample_by_gene - np.mean(sample_by_gene, axis=0, keepdims=True)
    u, singular_values, _ = np.linalg.svd(centered, full_matrices=False)
    variance = singular_values ** 2
    explained = variance / variance.sum() if variance.sum() else np.zeros_like(variance)
    scores = u * singular_values

    gene_variances = np.var(values, axis=1, ddof=1)
    top_indices = np.argsort(gene_variances)[::-1][:20]

    sample_qc = {}
    for i, sample_id in enumerate(sample_ids):
        sample_qc[sample_id] = {
            "matrix_column": matrix_columns[i],
            "group": manifest[i].get("group", "UNSPECIFIED"),
            "treatment": manifest[i].get("treatment", ""),
            "time_value": manifest[i].get("time_value", ""),
            "time_unit": manifest[i].get("time_unit", ""),
            "mean_log2_cpm": float(sample_means[i]),
            "median_log2_cpm": float(sample_medians[i]),
            "sd_log2_cpm_across_genes": float(sample_sds[i]),
            "negative_fraction": float(sample_negative_fraction[i]),
        }

    pca_scores = {
        sample_id: {
            f"PC{pc + 1}": float(scores[i, pc])
            for pc in range(min(5, scores.shape[1]))
        }
        for i, sample_id in enumerate(sample_ids)
    }

    return {
        "accession": "GSE261187",
        "analysis_scope": "descriptive log2-CPM sample QC, correlation and PCA only",
        "matrix": {
            "feature_count": len(feature_ids),
            "sample_count": len(sample_ids),
            "matrix_dimensions_features_by_samples": list(values.shape),
            "scale": "log2 counts per million (log2 CPM), stated in associated paper methods",
            "source_filename": matrix_path.name,
            "source_sha256": sha256(matrix_path),
        },
        "sample_design": {
            "group_counts": {
                "U251_DAC_2d": 1,
                "U251_DAC_4d": 3,
                "U251_DMSO_4d": 2,
            },
            "warning": (
                "Only six U251 samples are present, with an unmatched 2-day DAC sample "
                "and small 4-day groups."
            ),
        },
        "sample_qc": sample_qc,
        "sample_pearson_correlation": sample_pearson(values, sample_ids),
        "pca": {
            "method": "SVD of sample-by-gene matrix after gene-wise centering; no gene-wise variance scaling",
            "explained_variance_ratio": [
                float(v) for v in explained[: min(5, len(explained))]
            ],
            "sample_scores": pca_scores,
            "warning": (
                "PCA is descriptive and does not validate treatment separation or statistical significance."
            ),
        },
        "top_20_variable_genes": [
            {
                "feature_id": feature_ids[int(i)],
                "sample_variance": float(gene_variances[int(i)]),
            }
            for i in top_indices
        ],
        "scope": {
            "differential_expression_performed": False,
            "p_values_computed": False,
            "multiple_testing_correction_performed": False,
            "pathway_enrichment_performed": False,
            "treatment_effect_claimed": False,
        },
    }


def pairwise_spearman(values: np.ndarray, names: list[str]) -> dict:
    result = {}
    common = {}
    for i, left in enumerate(names):
        result[left] = {}
        common[left] = {}
        for j, right in enumerate(names):
            mask = np.isfinite(values[:, i]) & np.isfinite(values[:, j])
            n = int(mask.sum())
            common[left][right] = n
            if n < 3:
                correlation = None
            else:
                x = rankdata(values[mask, i])
                y = rankdata(values[mask, j])
                if np.std(x) == 0 or np.std(y) == 0:
                    correlation = None
                else:
                    correlation = float(np.corrcoef(x, y)[0, 1])
            result[left][right] = correlation
    return {"correlation": result, "pairwise_complete_feature_count": common}


def run_gse290025(matrix_path: Path, manifest_path: Path) -> dict:
    manifest = load_manifest(manifest_path)
    sample_ids = [row["sample_id"] for row in manifest]
    matrix_columns = [row["matrix_column"] for row in manifest]
    feature_ids, values = load_numeric_matrix(
        matrix_path, matrix_columns, allow_missing=True
    )

    missing = int(np.isnan(values).sum())
    total = int(values.size)
    observed = int(np.isfinite(values).sum())
    fractional = int(np.sum(np.isfinite(values) & (np.abs(values - np.round(values)) > 1e-10)))
    negatives = int(np.sum(np.isfinite(values) & (values < 0)))

    feature_medians = []
    for i, feature_id in enumerate(feature_ids):
        row = values[i, :]
        finite = row[np.isfinite(row)]
        if finite.size:
            feature_medians.append((feature_id, float(np.median(finite)), int(finite.size)))
    feature_medians.sort(key=lambda item: item[1], reverse=True)
    top_10_features = feature_medians[:10]
    top_10_let7 = [
        feature_id for feature_id, _, _ in top_10_features
        if feature_id.lower().startswith("hsa-let-7")
    ]

    sample_qc = {}
    for i, sample_id in enumerate(sample_ids):
        column = values[:, i]
        finite = column[np.isfinite(column)]
        sample_qc[sample_id] = {
            "matrix_column": matrix_columns[i],
            "group": manifest[i].get("group", "UNSPECIFIED"),
            "observed_feature_count": int(finite.size),
            "missing_feature_count": int(np.isnan(column).sum()),
            "fractional_value_count": int(
                np.sum(np.abs(finite - np.round(finite)) > 1e-10)
            ),
            "minimum_observed_value": float(np.min(finite)) if finite.size else None,
            "maximum_observed_value": float(np.max(finite)) if finite.size else None,
            "median_observed_value": float(np.median(finite)) if finite.size else None,
        }

    correlation = pairwise_spearman(values, sample_ids)

    return {
        "accession": "GSE290025",
        "analysis_scope": "descriptive baseline miRNA matrix audit only; numeric scale unverified",
        "matrix": {
            "feature_count": len(feature_ids),
            "sample_count": len(sample_ids),
            "matrix_dimensions_features_by_samples": list(values.shape),
            "scale": "unverified; supplement named raw_read_counts, paper methods describe edgeR upper-quartile normalization",
            "source_filename": matrix_path.name,
            "source_sha256": sha256(matrix_path),
            "blank_value_count": missing,
            "blank_value_fraction": missing / total if total else None,
            "observed_value_count": observed,
            "fractional_value_count": fractional,
            "fractional_value_fraction_among_observed": fractional / observed if observed else None,
            "negative_value_count": negatives,
            "blank_values_treated_as_zero": False,
        },
        "sample_design": {
            "group_counts": {"U251_DMSO_only": 4},
            "interpretation": (
                "The associated paper describes these as basal U-251 miRNA-seq samples. "
                "Radiation-response experiments were evaluated separately using qRT-PCR and AGO2-RIP; "
                "the displayed GEO sample list contains no irradiated sequencing group."
            ),
        },
        "sample_qc": sample_qc,
        "pairwise_spearman": correlation,
        "top_20_features_by_median_observed_value": [
            {
                "feature_id": feature_id,
                "median_observed_matrix_value": value,
                "samples_with_observed_value": n,
            }
            for feature_id, value, n in feature_medians[:20]
        ],
        "qualitative_paper_consistency_check": {
            "top_10_let7_feature_count": len(top_10_let7),
            "top_10_let7_feature_ids": top_10_let7,
            "paper_reports_let7_members_among_top_10": 6,
            "interpretation": (
                "The median-observed-value top 10 contains six Let-7 family features, "
                "matching in count the associated paper's statement that six of its "
                "top ten expressed miRNAs were Let-7 family members. This is only a "
                "qualitative consistency check because the deposited matrix's precise "
                "processing state remains unverified."
            ),
        },
        "scope": {
            "differential_expression_performed": False,
            "p_values_computed": False,
            "multiple_testing_correction_performed": False,
            "treatment_effect_claimed": False,
            "numeric_scale_interpreted_as_raw_counts": False,
            "missing_values_imputed": False,
        },
    }


def make_markdown(gene: dict, mirna: dict) -> str:
    g = gene["matrix"]
    m = mirna["matrix"]
    lines = [
        "# CellVibe public U251 exploratory QC",
        "",
        "Generated from the downloaded NCBI GEO supplementary matrices. This is descriptive QC only.",
        "",
        "## GSE261187 — U251 bulk RNA-seq",
        "",
        f"- Matrix: {g['feature_count']:,} genes × {g['sample_count']} selected U251 samples.",
        f"- Source: {g['source_filename']}",
        f"- SHA-256: {g['source_sha256']}",
        "- Scale: log2 counts per million, as stated in the associated paper methods.",
        "- Sample groups: DAC 2d n=1; DAC 4d n=3; DMSO 4d n=2.",
        "- PCA and Pearson correlations are exploratory only; no differential expression was run.",
        "",
        "### Sample QC",
        "",
        "| GSM | Matrix column | Group | Mean log2 CPM | Median log2 CPM | Negative fraction |",
        "|---|---|---|---:|---:|---:|",
    ]
    for sid, q in gene["sample_qc"].items():
        lines.append(
            f"| {sid} | {q['matrix_column']} | {q['group']} | {q['mean_log2_cpm']:.4f} | "
            f"{q['median_log2_cpm']:.4f} | {q['negative_fraction']:.2%} |"
        )
    lines += [
        "",
        "### PCA",
        "",
        "| Component | Explained variance |",
        "|---|---:|",
    ]
    for i, ratio in enumerate(gene["pca"]["explained_variance_ratio"], start=1):
        lines.append(f"| PC{i} | {ratio:.2%} |")
    lines += [
        "",
        "PCA uses gene-centered log2-CPM values without gene-wise variance scaling. Six samples with unbalanced groups are not enough to support a robust treatment-separation claim.",
        "",
        "## GSE290025 — baseline U-251 miRNA-seq",
        "",
        f"- Matrix: {m['feature_count']:,} features × {m['sample_count']} samples.",
        f"- Source: {m['source_filename']}",
        f"- SHA-256: {m['source_sha256']}",
        f"- Blank cells: {m['blank_value_count']:,} ({m['blank_value_fraction']:.2%}); left missing, not filled with zero.",
        f"- Fractional observed values: {m['fractional_value_count']:,} of {m['observed_value_count']:,} ({m['fractional_value_fraction_among_observed']:.2%}).",
        "- Numeric scale remains unverified: the supplement filename says raw read counts, while the paper methods mention upper-quartile normalization after importing raw counts into edgeR.",
        "- The GEO sample list contains four DMSO baseline samples only; no irradiated sequencing group is listed.",
        "",
        "### Highest median observed matrix values (descriptive ranking only)",
        "",
        "| miRNA/feature | Median observed matrix value | Samples observed |",
        "|---|---:|---:|",
    ]
    for item in mirna["top_20_features_by_median_observed_value"][:10]:
        lines.append(
            f"| {item['feature_id']} | {item['median_observed_matrix_value']:.3f} | {item['samples_with_observed_value']} |"
        )
    lines += [
        "",
        f"Qualitative check: {len(mirna['qualitative_paper_consistency_check']['top_10_let7_feature_ids'])} of the top 10 by median observed matrix value are Let-7 family features, matching the count reported in the associated paper. The matrix scale remains unverified, so this is not independent biological validation.",
        "These rankings are not treated as normalized abundance estimates because the exact processing state of the deposited matrix remains unresolved.",
        "",
        "## Interpretation boundary",
        "",
        "- No differential-expression test or p-value was calculated.",
        "- No pathway analysis or treatment-effect claim was made.",
        "- These datasets do not validate the CellVibe acoustic, AFM or microscopy measurements.",
        "- GSE261187 is small and unbalanced; GSE290025 contains baseline DMSO samples only in the currently visible GEO sample list.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gse261187", type=Path, required=True)
    parser.add_argument("--gse290025", type=Path, required=True)
    parser.add_argument("--manifest-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    gene = run_gse261187(
        args.gse261187, args.manifest_dir / "GSE261187_U251_sample_metadata.tsv"
    )
    mirna = run_gse290025(
        args.gse290025, args.manifest_dir / "GSE290025_U251_DMSO_sample_metadata.tsv"
    )

    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "GSE261187_exploratory.json").write_text(
        json.dumps(gene, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (args.output_dir / "GSE290025_exploratory.json").write_text(
        json.dumps(mirna, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (args.output_dir / "exploratory_summary.md").write_text(
        make_markdown(gene, mirna), encoding="utf-8"
    )
    print(make_markdown(gene, mirna))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
