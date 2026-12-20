"""Exploratory, non-inferential analysis of the public GSE314685 U251-LIFU matrices.

No differential expression, p-values, FDR correction or treatment-effect claim
is generated. All findings are descriptive and retain the GEO mm10 metadata caveat.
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


SAMPLES = [
    ("GSM9409358", "Con1", "sham_control"),
    ("GSM9409359", "Con2", "sham_control"),
    ("GSM9409360", "Con3", "sham_control"),
    ("GSM9409361", "US1", "LIFU_1W_40s"),
    ("GSM9409362", "US2", "LIFU_1W_40s"),
    ("GSM9409363", "US3", "LIFU_1W_40s"),
]
MARKERS = [
    "PIEZO1",
    "ATF3",
    "PPP1R15A",
    "ATF4",
    "DDIT3",
    "HSPA5",
    "EIF2AK3",
    "HSP90B1",
    "XBP1",
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_matrix(path: Path, *, integer_counts: bool) -> tuple[list[str], list[str], np.ndarray]:
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rb") as probe:
        prefix = probe.read(4)
    encoding = "utf-16" if prefix.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"

    with opener(path, "rt", encoding=encoding, newline="") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader, None)
        if not header:
            raise ValueError(f"Empty matrix: {path}")
        header = [item.strip() for item in header]
        required_columns = [item[1] for item in SAMPLES]
        if "gene_id" not in header or "gene_name" not in header:
            raise ValueError(f"{path.name}: expected gene_id and gene_name annotations")
        indices = {name: i for i, name in enumerate(header)}
        missing_columns = [name for name in required_columns if name not in indices]
        if missing_columns:
            raise ValueError(f"{path.name}: missing sample columns {missing_columns}")

        feature_ids: list[str] = []
        gene_names: list[str] = []
        values: list[list[float]] = []
        for line_number, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"{path.name} line {line_number}: expected {len(header)} fields, got {len(row)}"
                )
            gene_id = row[indices["gene_id"]].strip()
            gene_name = row[indices["gene_name"]].strip()
            if not gene_id:
                raise ValueError(f"{path.name} line {line_number}: blank gene_id")
            nums = []
            for col in required_columns:
                raw = row[indices[col]].strip()
                if not raw:
                    raise ValueError(f"{path.name} line {line_number}: blank {col}")
                value = float(raw)
                if not math.isfinite(value) or value < 0:
                    raise ValueError(f"{path.name} line {line_number}: invalid value {raw}")
                if integer_counts and not value.is_integer():
                    raise ValueError(
                        f"{path.name} line {line_number}: non-integer count value {raw}"
                    )
                nums.append(value)
            feature_ids.append(gene_id)
            gene_names.append(gene_name)
            values.append(nums)

    if len(feature_ids) != len(set(feature_ids)):
        raise ValueError(f"{path.name}: duplicate gene IDs")
    matrix = np.asarray(values, dtype=float)
    if matrix.shape != (len(feature_ids), 6):
        raise ValueError(f"{path.name}: unexpected dimensions {matrix.shape}")
    return feature_ids, gene_names, matrix


def pca_and_correlations(fpkm: np.ndarray, sample_ids: list[str]) -> dict:
    transformed = np.log2(fpkm + 1.0)
    centered = transformed.T - np.mean(transformed.T, axis=0, keepdims=True)
    u, singular_values, _ = np.linalg.svd(centered, full_matrices=False)
    variance = singular_values ** 2
    explained = variance / variance.sum() if variance.sum() else np.zeros_like(variance)
    scores = u * singular_values
    corr = np.corrcoef(transformed, rowvar=False)

    return {
        "method": (
            "PCA by SVD of log2(FPKM+1), gene-wise centered across six samples, "
            "without gene-wise variance scaling"
        ),
        "explained_variance_ratio": [float(x) for x in explained[:5]],
        "scores": {
            sample_ids[i]: {
                f"PC{j + 1}": float(scores[i, j])
                for j in range(min(5, scores.shape[1]))
            }
            for i in range(len(sample_ids))
        },
        "pearson_correlation": {
            sample_ids[i]: {
                sample_ids[j]: float(corr[i, j])
                for j in range(len(sample_ids))
            }
            for i in range(len(sample_ids))
        },
    }


def build_marker_summary(
    gene_names: list[str],
    counts: np.ndarray,
    fpkm: np.ndarray,
) -> dict:
    index = {}
    for i, name in enumerate(gene_names):
        if name:
            index.setdefault(name.upper(), i)

    results = {}
    for marker in MARKERS:
        if marker not in index:
            results[marker] = {"present": False}
            continue
        i = index[marker]
        control_fpkm = fpkm[i, :3]
        lifu_fpkm = fpkm[i, 3:]
        control_counts = counts[i, :3]
        lifu_counts = counts[i, 3:]
        control_mean = float(np.mean(control_fpkm))
        lifu_mean = float(np.mean(lifu_fpkm))
        fold = lifu_mean / control_mean if control_mean > 0 else None
        results[marker] = {
            "present": True,
            "gene_id": None,
            "sample_fpkm": {
                SAMPLES[j][0]: float(fpkm[i, j]) for j in range(6)
            },
            "sample_raw_counts": {
                SAMPLES[j][0]: int(counts[i, j]) for j in range(6)
            },
            "control_mean_fpkm": control_mean,
            "lifu_mean_fpkm": lifu_mean,
            "descriptive_lifu_to_control_fpkm_ratio": float(fold) if fold is not None else None,
            "descriptive_log2_ratio": (
                float(np.log2(fold)) if fold is not None and fold > 0 else None
            ),
            "control_mean_raw_counts": float(np.mean(control_counts)),
            "lifu_mean_raw_counts": float(np.mean(lifu_counts)),
        }
    return results


def analyze(count_path: Path, fpkm_path: Path) -> dict:
    count_ids, count_names, counts = read_matrix(count_path, integer_counts=True)
    fpkm_ids, fpkm_names, fpkm = read_matrix(fpkm_path, integer_counts=False)

    if count_ids != fpkm_ids:
        count_index = {gene: i for i, gene in enumerate(count_ids)}
        fpkm_index = {gene: i for i, gene in enumerate(fpkm_ids)}
        common = sorted(set(count_index) & set(fpkm_index))
        if len(common) != len(count_ids) or len(common) != len(fpkm_ids):
            raise ValueError("Count and FPKM matrices have different gene-ID sets")
        indices_c = [count_index[x] for x in common]
        indices_f = [fpkm_index[x] for x in common]
        counts = counts[indices_c, :]
        fpkm = fpkm[indices_f, :]
        count_ids = common
        count_names = [count_names[i] for i in indices_c]
        fpkm_names = [fpkm_names[i] for i in indices_f]

    # Use the gene_name annotation from the FPKM table; verify consistency.
    if count_names != fpkm_names:
        raise ValueError("gene_name annotation differs between count and FPKM matrices")

    sample_ids = [item[0] for item in SAMPLES]
    sample_columns = [item[1] for item in SAMPLES]
    groups = [item[2] for item in SAMPLES]

    per_sample = {}
    for i, gsm in enumerate(sample_ids):
        fpkm_column = fpkm[:, i]
        count_column = counts[:, i]
        per_sample[gsm] = {
            "matrix_column": sample_columns[i],
            "group": groups[i],
            "total_raw_counts": int(np.sum(count_column)),
            "detected_genes_raw_count_gt_0": int(np.sum(count_column > 0)),
            "zero_count_fraction": float(np.mean(count_column == 0)),
            "mean_fpkm": float(np.mean(fpkm_column)),
            "median_fpkm": float(np.median(fpkm_column)),
            "detected_genes_fpkm_gt_0": int(np.sum(fpkm_column > 0)),
        }

    gene_variance = np.var(np.log2(fpkm + 1.0), axis=1, ddof=1)
    top_var = np.argsort(gene_variance)[::-1][:20]

    return {
        "series_accession": "GSE314685",
        "title": "The Piezo1-ATF3-PPP1r15a axis transduces mechanical stress into apoptosis in glioma under low-intensity focused ultrasound",
        "publication": "Cancers 2026, 18(9), 1445",
        "publication_doi": "10.3390/cancers18091445",
        "sample_count": 6,
        "feature_count": len(count_ids),
        "group_counts": {"sham_control": 3, "LIFU_1W_40s": 3},
        "source_files": {
            "gene_count": {
                "filename": count_path.name,
                "sha256": sha256(count_path),
                "dimensions": list(counts.shape),
                "all_values_nonnegative_integers": True,
            },
            "gene_fpkm": {
                "filename": fpkm_path.name,
                "sha256": sha256(fpkm_path),
                "dimensions": list(fpkm.shape),
                "all_values_nonnegative": bool(np.all(fpkm >= 0)),
            },
        },
        "assembly_provenance": {
            "geo_organism": "Homo sapiens",
            "geo_sample_assembly_field": "mm10",
            "matrix_feature_id_prefix": "ENSG for all 58,735 genes",
            "interpretation": (
                "ENSG IDs are human Ensembl-style gene identifiers, consistent with the human U251 cell model; "
                "the mm10 assembly field on GEO sample records remains contradictory and exact reference build "
                "must be confirmed. The analysis uses the submitted gene_name annotations without remapping."
            ),
        },
        "reported_acoustic_exposure": {
            "modality": "low-intensity focused ultrasound",
            "intensity": "1 W/cm2 SPTA",
            "duration": "40 s",
            "duty_cycle": "50%",
            "transducer_diameter": "2 cm",
            "focal_length": "12.5 mm +/- 15%",
            "coupling_medium": "ultrasound coupling gel",
            "frequency": "not specified in accessible study methods",
            "control": "sham exposed",
        },
        "sample_qc": per_sample,
        "pca_and_correlations": pca_and_correlations(fpkm, sample_ids),
        "pathway_marker_descriptive_values": build_marker_summary(
            fpkm_names, counts, fpkm
        ),
        "top_20_variable_genes_by_log2_fpkm_plus_one": [
            {
                "gene_id": count_ids[int(i)],
                "gene_name": count_names[int(i)],
                "variance": float(gene_variance[int(i)]),
            }
            for i in top_var
        ],
        "scope": {
            "differential_expression_performed": False,
            "p_values_computed": False,
            "multiple_testing_correction_performed": False,
            "pathway_enrichment_performed": False,
            "treatment_effect_claimed": False,
            "raw_reads_downloaded": False,
        },
        "warning": (
            "This report is exploratory and descriptive only. Three replicates per condition are present. "
            "No inferential statistics are performed here. The GEO mm10 assembly annotation conflicts with "
            "human U251/ENSG identifiers and must be clarified before formal re-analysis."
        ),
    }


def markdown(report: dict) -> str:
    lines = [
        "# GSE314685 — U251 low-intensity focused ultrasound exploratory profile",
        "",
        "Descriptive exploratory analysis of the public gene-count and FPKM matrices. No differential-expression testing or p-values were calculated.",
        "",
        "## Study and exposure",
        "",
        "- Six U251 samples: three sham controls and three LIFU-exposed samples.",
        "- Reported exposure: 1 W/cm² SPTA for 40 s, 50% duty cycle.",
        "- Transducer: 2 cm diameter; focal length 12.5 mm ± 15%; ultrasound coupling gel.",
        "- The accessible methods do not specify the acoustic frequency.",
        "- Important provenance caveat: GEO sample records list mm10, but the matrix contains human-style ENSG IDs. The exact reference build is unresolved.",
        "",
        "## Sample QC",
        "",
        "| GSM | Matrix column | Group | Raw count total | Genes detected | Mean FPKM | Median FPKM |",
        "|---|---|---|---:|---:|---:|---:|",
    ]
    for gsm, q in report["sample_qc"].items():
        lines.append(
            f"| {gsm} | {q['matrix_column']} | {q['group']} | {q['total_raw_counts']:,} | "
            f"{q['detected_genes_raw_count_gt_0']:,} | {q['mean_fpkm']:.4f} | {q['median_fpkm']:.4f} |"
        )

    lines += [
        "",
        "## Sample correlations",
        "",
        "| GSM | " + " | ".join(report["sample_qc"].keys()) + " |",
        "|---|" + "|".join(["---:"] * 6) + "|",
    ]
    corr = report["pca_and_correlations"]["pearson_correlation"]
    gsm_ids = list(report["sample_qc"])
    for gsm in gsm_ids:
        lines.append("| " + gsm + " | " + " | ".join(f"{corr[gsm][other]:.3f}" for other in gsm_ids) + " |")

    lines += [
        "",
        "## PCA",
        "",
        "| Component | Explained variance |",
        "|---|---:|",
    ]
    for i, value in enumerate(report["pca_and_correlations"]["explained_variance_ratio"], start=1):
        lines.append(f"| PC{i} | {value:.2%} |")

    lines += [
        "",
        "## Selected mechanotransduction / ER-stress marker values",
        "",
        "FPKM ratios below are descriptive ratios of group means, not statistical estimates or validated effect sizes.",
        "",
        "| Gene | Control mean FPKM | LIFU mean FPKM | LIFU/control ratio | Descriptive log2 ratio |",
        "|---|---:|---:|---:|---:|",
    ]
    for gene, q in report["pathway_marker_descriptive_values"].items():
        if not q.get("present"):
            lines.append(f"| {gene} | Not found | | | |")
            continue
        lines.append(
            f"| {gene} | {q['control_mean_fpkm']:.4f} | {q['lifu_mean_fpkm']:.4f} | "
            f"{q['descriptive_lifu_to_control_fpkm_ratio']:.3f} | {q['descriptive_log2_ratio']:.3f} |"
        )

    lines += [
        "",
        "## Interpretation limits",
        "",
        "- Three biological replicates per group; this descriptive report does not perform DESeq2 or any other inferential test.",
        "- The associated paper reports its own differential-expression analysis; this report does not reproduce it.",
        "- The GEO sample records' mm10 assembly field conflicts with the human U251 model and ENSG feature IDs. Exact reference build must be clarified before remapping or formal comparison.",
        "- The public ultrasound experiment is not CellVibe's own pilot data and does not establish equivalence of acoustic setups.",
        "- CellVibe's own five selected pilot recordings have not been analysed here.",
        "",
    ]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gene-count", type=Path, required=True)
    parser.add_argument("--fpkm", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    result = analyze(args.gene_count, args.fpkm)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "GSE314685_exploratory.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (args.output_dir / "GSE314685_exploratory_summary.md").write_text(
        markdown(result), encoding="utf-8"
    )
    print(markdown(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
