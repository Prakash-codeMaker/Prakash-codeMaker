"""Assemble typed borrower cases from source documents with explicit provenance."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Mapping

from credittrace.casefile import (
    BorrowerApplication,
    BorrowerCaseInput,
    IllustrativePolicy,
)
from credittrace.engine import MAX_FILE_BYTES
from credittrace.ingestion.csv_adapter import read_csv_document
from credittrace.ingestion.financial_docs import (
    FinancialDocumentError,
    parse_balance_sheet,
    parse_debt_schedule,
    parse_income_statement,
    parse_tax_return,
)
from credittrace.models import SourceRef
from credittrace.normalize import normalize_csv_rows
from credittrace.analysis.reconciliation import reconcile_balances


def _source_ref(tx) -> SourceRef:
    return tx.source


def parse_bank_statement_summary(data: bytes, file_name: str):
    from credittrace.casefile import BankStatementSummary

    doc, rows = read_csv_document(data, file_name)
    if not rows:
        raise FinancialDocumentError(f"{file_name}: bank statement contains no transaction rows.")
    transactions = normalize_csv_rows(doc, rows)
    currencies = {tx.currency for tx in transactions}
    if len(currencies) != 1:
        raise FinancialDocumentError(
            f"{file_name}: expected one explicit currency; found {', '.join(sorted(currencies)) or 'none'}."
        )
    currency = next(iter(currencies))
    issues, _opening = reconcile_balances(transactions)
    has_balance_break = any(issue.code == "BALANCE_BREAK" for issue in issues)
    has_observed_balances = any(tx.balance is not None for tx in transactions)
    status = "issues" if has_balance_break else "reconciled" if has_observed_balances else "unavailable"
    credits = sum((tx.credit for tx in transactions), start=0)
    debits = sum((tx.debit for tx in transactions), start=0)
    ending = next((tx for tx in reversed(transactions) if tx.balance is not None), None)
    first_date, last_date = min(tx.transaction_date for tx in transactions), max(tx.transaction_date for tx in transactions)
    currency_source = SourceRef(
        document_id=doc.document_id,
        file_name=doc.file_name,
        page=1,
        line=1,
        excerpt=f"CSV statement with {len(transactions)} rows; currency={currency}",
    )
    return BankStatementSummary(
        period_start=first_date,
        period_end=last_date,
        total_credits={"amount": credits, "currency": currency, "source": currency_source},
        total_debits={"amount": debits, "currency": currency, "source": currency_source},
        ending_balance=(
            {"amount": ending.balance, "currency": currency, "source": _source_ref(ending)}
            if ending is not None else None
        ),
        reconciliation_status=status,
        source_refs=[tx.source for tx in transactions],
    )


def build_borrower_case_from_documents(
    application: BorrowerApplication,
    documents: Mapping[str, tuple[str, bytes]],
    *,
    policy: IllustrativePolicy | None = None,
) -> tuple[BorrowerCaseInput, dict]:
    """Build a case from explicitly role-mapped documents.

    Supported role names: financial_statement_YYYY, tax_return, balance_sheet,
    debt_schedule and bank_statement. Unknown roles are rejected rather than ignored.
    Missing documents remain missing; parser errors are raised.
    """
    allowed = {"tax_return", "balance_sheet", "debt_schedule", "bank_statement"}
    for role in documents:
        if role.startswith("financial_statement_"):
            suffix = role.removeprefix("financial_statement_")
            if not suffix.isdigit() or len(suffix) != 4:
                raise FinancialDocumentError(
                    f"Invalid financial statement role {role!r}; expected financial_statement_YYYY."
                )
            continue
        if role not in allowed:
            raise FinancialDocumentError(f"Unknown document role {role!r}; refusing to ignore an uploaded file.")

    for _role, (file_name, data) in documents.items():
        if len(data) > MAX_FILE_BYTES:
            raise FinancialDocumentError(
                f"{file_name}: file exceeds {MAX_FILE_BYTES // (1024 * 1024)} MB limit."
            )

    financial_periods = []
    tax_return = balance_sheet = debt_schedule = bank_statement = None
    manifest_docs = []
    for role, (file_name, data) in sorted(documents.items()):
        digest = hashlib.sha256(data).hexdigest()
        manifest_docs.append({
            "role": role,
            "file_name": Path(file_name).name,
            "sha256": digest,
            "bytes": len(data),
            "extraction": "pending",
        })
        if role.startswith("financial_statement_"):
            period = parse_income_statement(data, file_name)
            expected_year = int(role.removeprefix("financial_statement_"))
            if period.fiscal_year != expected_year:
                raise FinancialDocumentError(
                    f"{file_name}: role says FY{expected_year}, document explicitly states FY{period.fiscal_year}."
                )
            financial_periods.append(period)
            manifest_docs[-1]["extraction"] = "label_based_text_extraction"
            manifest_docs[-1]["extracted_fields"] = 11
        elif role == "tax_return":
            tax_return = parse_tax_return(data, file_name)
            manifest_docs[-1]["extraction"] = "label_based_text_extraction"
            manifest_docs[-1]["extracted_fields"] = 4
        elif role == "balance_sheet":
            balance_sheet = parse_balance_sheet(data, file_name)
            manifest_docs[-1]["extraction"] = "label_based_text_extraction"
            manifest_docs[-1]["extracted_fields"] = 9
        elif role == "debt_schedule":
            debt_schedule = parse_debt_schedule(data, file_name)
            manifest_docs[-1]["extraction"] = "label_based_text_extraction"
            manifest_docs[-1]["obligations_extracted"] = len(debt_schedule.obligations)
        elif role == "bank_statement":
            bank_statement = parse_bank_statement_summary(data, file_name)
            manifest_docs[-1]["extraction"] = "transaction_normalization_and_aggregation"
            manifest_docs[-1]["transaction_count"] = len(bank_statement.source_refs)

    financial_periods.sort(key=lambda item: item.fiscal_year)
    case = BorrowerCaseInput(
        application=application,
        financial_periods=financial_periods,
        tax_return=tax_return,
        balance_sheet=balance_sheet,
        debt_schedule=debt_schedule,
        bank_statement=bank_statement,
        policy=policy or IllustrativePolicy(),
    )
    manifest = {
        "case_id": application.case_id,
        "synthetic_only": None,
        "document_count": len(documents),
        "documents": manifest_docs,
        "missing_document_roles": [role for role in (
            "financial_statement_2023", "financial_statement_2024", "financial_statement_2025",
            "tax_return", "balance_sheet", "debt_schedule", "bank_statement",
        ) if role not in documents],
        "extraction_policy": "exact-label template extraction; no fuzzy label selection, inferred amounts, or missing-field imputation",
    }
    return case, manifest
