#!/usr/bin/env python3
"""Extract raw synthetic financial documents and assemble an SME borrower case."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from credittrace.borrower_ingestion import build_borrower_case_from_documents
from credittrace.casefile import BorrowerApplication, analyze_borrower_case

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=ROOT / "data/synthetic/borrower_documents")
    parser.add_argument("--json-out", type=Path, default=ROOT / "artifacts/raw_document_case_report.json")
    parser.add_argument("--memo-out", type=Path, default=ROOT / "artifacts/raw_document_case_memo.md")
    parser.add_argument("--manifest-out", type=Path, default=ROOT / "artifacts/raw_document_extraction_manifest.json")
    args = parser.parse_args()

    directory = args.directory
    application = BorrowerApplication.model_validate_json(
        (directory / "application.json").read_text(encoding="utf-8")
    )
    role_files = {
        "financial_statement_2023": "financial_statement_2023.pdf",
        "financial_statement_2024": "financial_statement_2024.pdf",
        "financial_statement_2025": "financial_statement_2025.pdf",
        "tax_return": "tax_return_2025.pdf",
        "balance_sheet": "balance_sheet_2025.pdf",
        "debt_schedule": "debt_schedule_2025.pdf",
        "bank_statement": "bank_statement_2025.csv",
    }
    documents = {
        role: (name, (directory / name).read_bytes())
        for role, name in role_files.items()
        if (directory / name).exists()
    }
    case, manifest = build_borrower_case_from_documents(application, documents)
    manifest["synthetic_only"] = "synthetic" in directory.as_posix().casefold()
    report = analyze_borrower_case(case)

    for path in (args.json_out, args.memo_out, args.manifest_out):
        path.parent.mkdir(parents=True, exist_ok=True)
    args.json_out.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    args.memo_out.write_text(report.credit_memo + "\n", encoding="utf-8")
    args.manifest_out.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({
        "case_id": report.case_id,
        "review_status": report.review_status,
        "documents_extracted": manifest["document_count"],
        "missing_document_roles": manifest["missing_document_roles"],
        "dscr_latest": str(report.metrics["dscr_latest"].value),
        "total_annual_debt_service": str(report.metrics["total_annual_debt_service"].value),
        "json_report": str(args.json_out),
        "memo": str(args.memo_out),
        "manifest": str(args.manifest_out),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
