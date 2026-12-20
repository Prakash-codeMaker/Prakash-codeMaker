"""Validate real public GEO U251 expression matrices in CI.

Downloads are performed by the workflow. This script validates matrix contents
against committed sample manifests and writes deterministic JSON QC reports.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path

from cellvibe.transcriptomics.matrix import inspect_expression_matrix


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def print_matrix_header(path: Path, accession: str) -> None:
    """Print only the public matrix header to CI logs for sample mapping checks."""
    opener = gzip.open if path.suffix.lower() == ".gz" else open
    with opener(path, "rt", encoding="utf-8-sig", newline="") as handle:
        for line in handle:
            text = line.rstrip("\r\n")
            if not text or text.startswith("!") or text.startswith("#"):
                continue
            fields = text.split("\t")
            print(
                f"{accession} matrix header ({len(fields)} fields): "
                + json.dumps(fields, ensure_ascii=False)
            )
            for preview_index, preview_line in enumerate(handle, start=2):
                if preview_index > 4:
                    break
                preview_fields = preview_line.rstrip("\r\n").split("\t")
                print(
                    f"{accession} preview row {preview_index}: "
                    + json.dumps(preview_fields[: min(len(preview_fields), 8)], ensure_ascii=False)
                )
            return
    raise ValueError(f"{accession}: no data header found in {path}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gse261187", type=Path, required=True)
    parser.add_argument("--gse290025", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    manifests = root / "examples" / "geo"

    specs = [
        {
            "accession": "GSE261187",
            "matrix": args.gse261187,
            "metadata": manifests / "GSE261187_U251_sample_metadata.tsv",
            "data_kind": "normalized_expression",
            "normalization_method": "log2 counts per million (log2 CPM), as stated in the associated paper's bulk RNA-seq methods",
            "source_scale_note": "GEO sample annotations call the supplementary matrix CPM; the associated paper specifies log2 counts per million as normalized gene-expression values.",
            "expected_samples": [
                "GSM8137104",
                "GSM8137105",
                "GSM8137106",
                "GSM8137107",
                "GSM8137108",
                "GSM8137109",
            ],
            "expected_groups": {
                "U251_DAC_2d": 1,
                "U251_DAC_4d": 3,
                "U251_DMSO_4d": 2,
            },
        },
        {
            "accession": "GSE290025",
            "matrix": args.gse290025,
            "metadata": manifests / "GSE290025_U251_DMSO_sample_metadata.tsv",
            "data_kind": "unverified_expression",
            "source_scale_note": "The associated paper says raw mature-miRNA counts were imported into edgeR and upper-quartile normalized; GEO names the supplement raw_read_counts, but fractional values and blanks are present. The exact processing stage of the downloadable file is unverified.",
            "blank_value_policy": "skip",
            "expected_samples": [
                "GSM8804001",
                "GSM8804002",
                "GSM8804003",
                "GSM8804004",
            ],
            "expected_groups": {"U251_DMSO_only": 4},
        },
    ]

    for spec in specs:
        print_matrix_header(spec["matrix"], spec["accession"])

    provenance = []
    for spec in specs:
        matrix = spec["matrix"]
        if not matrix.is_file():
            raise FileNotFoundError(f"Downloaded GEO matrix not found: {matrix}")
        report = inspect_expression_matrix(
            matrix,
            data_kind=spec["data_kind"],
            sample_metadata_path=spec["metadata"],
            series_accession=spec["accession"],
            organism="Homo sapiens",
            blank_value_policy=spec.get("blank_value_policy", "error"),
            normalization_method=spec.get("normalization_method"),
        )

        report["matrix"]["source_scale_note"] = spec["source_scale_note"]
        selected = report["matrix"]["selected_sample_ids"]
        missing = sorted(set(spec["expected_samples"]) - set(selected))
        extra = sorted(set(selected) - set(spec["expected_samples"]))
        if missing or extra:
            raise AssertionError(
                f"{spec['accession']} sample IDs do not match expected U251 manifest. "
                f"Missing: {missing}; unexpected: {extra}; "
                f"actual: {selected}. Inspect the actual matrix header and update "
                "the manifest only from verified GEO sample records."
            )

        groups = report["sample_metadata"]["group_counts"]
        if groups != spec["expected_groups"]:
            raise AssertionError(
                f"{spec['accession']} group counts changed: {groups}; "
                f"expected {spec['expected_groups']}"
            )

        report["matrix"]["expected_samples_verified"] = True
        report["sample_metadata"]["expected_group_counts_verified"] = True
        write_json(args.output_dir / f"{spec['accession']}_qc.json", report)
        provenance.append({
            "accession": spec["accession"],
            "filename": matrix.name,
            "size_bytes": matrix.stat().st_size,
            "sha256": sha256(matrix),
            "data_kind": spec["data_kind"],
            "normalization_method": spec.get("normalization_method"),
            "expected_sample_ids_verified": True,
            "group_counts": groups,
            "report": f"{spec['accession']}_qc.json",
        })

    write_json(
        args.output_dir / "download_provenance.json",
        {
            "source": "NCBI GEO supplementary files",
            "validation_method": "CellVibe transcriptomics matrix QC",
            "biological_analysis_performed": False,
            "downloads": provenance,
        },
    )
    print(f"Validated {len(provenance)} public GEO matrices.")
    for item in provenance:
        print(
            f"{item['accession']}: {item['size_bytes']} bytes; "
            f"sha256={item['sha256']}; groups={item['group_counts']}"
        )
    print(f"Reports: {args.output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
