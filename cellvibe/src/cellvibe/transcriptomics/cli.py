"""CLI for conservative inspection of RNA-seq expression matrices."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from cellvibe.transcriptomics.matrix import (
    TranscriptomicsValidationError,
    inspect_expression_matrix,
)


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Validate a gene-by-sample expression matrix and optional sample metadata. "
            "No normalization or differential expression is performed."
        )
    )
    parser.add_argument("matrix", type=Path, help="Tab-delimited expression matrix; .gz is supported")
    parser.add_argument(
        "--data-kind",
        choices=("raw_counts", "estimated_counts", "normalized_expression", "unverified_expression"),
        required=True,
        help="Declare the source matrix scale; this is never inferred from the values",
    )
    parser.add_argument(
        "--metadata",
        type=Path,
        help="Optional TSV with a sample_id column and optional group/condition fields",
    )
    parser.add_argument(
        "--gene-id-column",
        help="Feature/gene identifier column name; defaults to the first matrix column",
    )
    parser.add_argument("--series-accession", help="GEO series accession, e.g. GSE261187")
    parser.add_argument("--organism", help="Organism as stated by the source")
    parser.add_argument(
        "--blank-value-policy",
        choices=("error", "skip", "zero"),
        default="error",
        help="How to handle blank matrix cells (default: error; skip keeps them missing)",
    )
    parser.add_argument(
        "--normalization-method",
        help="Document the source normalization (e.g. 'log2 counts per million') for normalized_expression",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("cellvibe_rnaseq_qc.json"),
        help="Output JSON report path",
    )
    args = parser.parse_args()

    try:
        if args.output.resolve() == args.matrix.resolve():
            raise TranscriptomicsValidationError(
                "Output path must differ from matrix path; source data are never overwritten"
            )
        report = inspect_expression_matrix(
            args.matrix,
            data_kind=args.data_kind,
            sample_metadata_path=args.metadata,
            gene_id_column=args.gene_id_column,
            series_accession=args.series_accession,
            organism=args.organism,
            blank_value_policy=args.blank_value_policy,
            normalization_method=args.normalization_method,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(report, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
    except (TranscriptomicsValidationError, OSError) as exc:
        print(f"cellvibe-rnaseq-inspect: error: {exc}", file=sys.stderr)
        return 2

    print(f"RNA-seq QC report written to {args.output}")
    print("Matrix/sample metadata QC only; no differential expression was performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
