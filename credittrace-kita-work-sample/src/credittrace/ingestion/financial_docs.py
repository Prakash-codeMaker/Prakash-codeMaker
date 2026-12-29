"""Conservative text-layer extraction for labelled financial source documents.

This is a template/label based parser, not a general-purpose document-understanding
model. It refuses ambiguous or missing labelled fields and keeps source locations.
"""
from __future__ import annotations

import csv
import hashlib
import io
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Iterable

from credittrace.casefile import (
    BalanceSheet, DebtObligation, DebtSchedule, EvidenceAmount, FinancialPeriod, TaxReturn,
)
from credittrace.ingestion.base import ExtractedDocument
from credittrace.ingestion.csv_adapter import read_csv_document
from credittrace.ingestion.pdf_adapter import read_pdf_document
from credittrace.models import SourceRef
from credittrace.money import parse_money


class FinancialDocumentError(ValueError):
    """A source document could not be mapped to the expected labelled fields."""


@dataclass(frozen=True)
class LabelledValue:
    label: str
    value: str
    source: SourceRef


ALIASES: dict[str, set[str]] = {
    "period_start": {"period start", "statement period start", "fiscal period start"},
    "period_end": {"period end", "statement period end", "fiscal period end"},
    "fiscal_year": {"fiscal year", "financial year", "year ended"},
    "currency": {"currency", "reporting currency"},
    "revenue": {"revenue", "total revenue", "net sales", "sales revenue", "turnover"},
    "cost_of_goods_sold": {"cost of goods sold", "cogs", "cost of sales"},
    "operating_expenses": {
        "operating expenses excluding da interest and tax",
        "operating expenses excluding d a interest and tax",
        "operating expenses excluding depreciation amortization interest and tax",
        "operating expenses before depreciation interest and tax",
    },
    "depreciation_amortization": {"depreciation and amortization", "depreciation amortization", "d and a"},
    "cash_taxes_paid": {"cash taxes paid", "income taxes paid", "taxes paid"},
    "maintenance_capex": {"maintenance capital expenditures", "maintenance capex", "maintenance capital expenditure"},
    "increase_in_working_capital": {"increase in working capital", "working capital increase", "change in working capital"},
    "gross_receipts": {"gross receipts", "total gross receipts", "gross business receipts"},
    "filing_status": {"filing status", "return status"},
    "as_of": {"as of", "balance sheet date", "statement date"},
    "cash": {"cash", "cash and cash equivalents"},
    "current_assets": {"current assets", "total current assets"},
    "current_liabilities": {"current liabilities", "total current liabilities"},
    "total_assets": {"total assets"},
    "total_liabilities": {"total liabilities"},
    "equity": {"equity", "total equity", "shareholders equity", "owners equity"},
    "total_interest_bearing_debt": {"interest bearing debt", "total interest bearing debt", "interest-bearing debt"},
}


def _norm(value: str) -> str:
    value = re.sub(r"\([^)]*\)", " ", value.casefold())
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def _labelled_lines(doc: ExtractedDocument) -> list[LabelledValue]:
    result: list[LabelledValue] = []
    if doc.file_type == "csv":
        reader = csv.DictReader(io.StringIO(doc.raw_text))
        if not reader.fieldnames:
            raise FinancialDocumentError(f"{doc.file_name}: CSV needs a header row.")
        headers = {_norm(name): name for name in reader.fieldnames if name}
        label_column = next((headers[key] for key in ("field", "label", "metric", "item") if key in headers), None)
        value_column = next((headers[key] for key in ("amount", "value", "reported value") if key in headers), None)
        currency_column = next((headers[key] for key in ("currency", "ccy") if key in headers), None)
        if not label_column or not value_column:
            raise FinancialDocumentError(
                f"{doc.file_name}: labelled financial CSV must have Field/Label and Amount/Value columns."
            )
        for line_no, row in enumerate(reader, start=2):
            label, value = (row.get(label_column) or "").strip(), (row.get(value_column) or "").strip()
            if not label or not value:
                continue
            if currency_column and (row.get(currency_column) or "").strip():
                value = f"{(row.get(currency_column) or '').strip()} {value}"
            text = f"{label}: {value}"
            result.append(LabelledValue(
                label=label, value=value,
                source=SourceRef(document_id=doc.document_id, file_name=doc.file_name, page=1,
                                 line=line_no, excerpt=text[:500]),
            ))
        return result

    for line in doc.lines:
        text = line.text.strip()
        if not text:
            continue
        delimiter = ":" if ":" in text else "|" if "|" in text else None
        if not delimiter:
            continue
        label, value = text.split(delimiter, 1)
        label, value = label.strip(), value.strip()
        if label and value:
            result.append(LabelledValue(
                label=label, value=value,
                source=SourceRef(document_id=doc.document_id, file_name=doc.file_name, page=line.page,
                                 line=line.line, region=line.region, excerpt=text[:500]),
            ))
    return result


def _matches(label: str, canonical: str) -> bool:
    aliases = ALIASES.get(canonical, {canonical.replace("_", " ")})
    normalized = _norm(label)
    return normalized in {_norm(alias) for alias in aliases}


def _one(values: Iterable[LabelledValue], canonical: str, *, required: bool = True) -> LabelledValue | None:
    matches = [value for value in values if _matches(value.label, canonical)]
    if len(matches) > 1:
        locations = ", ".join(f"{m.source.file_name}:p{m.source.page}:l{m.source.line}" for m in matches)
        raise FinancialDocumentError(
            f"Ambiguous duplicate field '{canonical}' in {locations}; parser will not choose one."
        )
    if not matches:
        if required:
            raise FinancialDocumentError(f"Required labelled field '{canonical}' is missing.")
        return None
    return matches[0]


def _document(data: bytes, file_name: str) -> ExtractedDocument:
    suffix = Path(file_name).suffix.casefold()
    if suffix == ".pdf":
        doc = read_pdf_document(data, file_name)
        if not doc.raw_text.strip():
            raise FinancialDocumentError(f"{file_name}: no readable text layer or supported OCR text was extracted.")
        return doc
    if suffix == ".csv":
        doc, _rows = read_csv_document(data, file_name)
        return doc
    raise FinancialDocumentError(f"{file_name}: only PDF and CSV source documents are supported.")


def _date(value: LabelledValue, field_name: str) -> date:
    raw = value.value.strip()
    try:
        return date.fromisoformat(raw[:10])
    except ValueError as exc:
        raise FinancialDocumentError(
            f"{value.source.file_name}: field '{field_name}' must be an ISO date (YYYY-MM-DD), got {raw!r}."
        ) from exc


def _year(value: LabelledValue, field_name: str) -> int:
    match = re.search(r"\b(19\d{2}|20\d{2}|21\d{2})\b", value.value)
    if not match:
        raise FinancialDocumentError(f"{value.source.file_name}: field '{field_name}' must contain a four-digit year.")
    return int(match.group(1))


def _currency(values: list[LabelledValue]) -> str:
    item = _one(values, "currency")
    assert item is not None
    match = re.fullmatch(r"\s*([A-Za-z]{3})\s*", item.value)
    if not match:
        raise FinancialDocumentError(
            f"{item.source.file_name}: currency must be explicitly stated as a three-letter code."
        )
    return match.group(1).upper()


def _amount(value: LabelledValue, currency: str) -> EvidenceAmount:
    try:
        amount = parse_money(value.value)
    except ValueError as exc:
        raise FinancialDocumentError(
            f"{value.source.file_name}: cannot parse {value.label!r} value {value.value!r}."
        ) from exc
    if not amount.is_finite():
        raise FinancialDocumentError(f"{value.source.file_name}: non-finite amount in {value.label!r}.")
    return EvidenceAmount(amount=amount, currency=currency, source=value.source)


def parse_income_statement(data: bytes, file_name: str) -> FinancialPeriod:
    doc = _document(data, file_name)
    lines = _labelled_lines(doc)
    currency = _currency(lines)
    fiscal_year = _year(_one(lines, "fiscal_year"), "fiscal_year")
    period_start = _date(_one(lines, "period_start"), "period_start")
    period_end = _date(_one(lines, "period_end"), "period_end")
    values = {
        name: _amount(_one(lines, name), currency)
        for name in (
            "revenue", "cost_of_goods_sold", "operating_expenses",
            "depreciation_amortization", "cash_taxes_paid", "maintenance_capex",
            "increase_in_working_capital",
        )
    }
    if period_start.year != fiscal_year or period_end.year != fiscal_year:
        raise FinancialDocumentError(
            f"{file_name}: fiscal year {fiscal_year} does not match the explicit period dates."
        )
    return FinancialPeriod(
        fiscal_year=fiscal_year, period_start=period_start, period_end=period_end,
        revenue=values["revenue"], cost_of_goods_sold=values["cost_of_goods_sold"],
        operating_expenses_excluding_da_interest_tax=values["operating_expenses"],
        depreciation_amortization=values["depreciation_amortization"],
        cash_taxes_paid=values["cash_taxes_paid"], maintenance_capex=values["maintenance_capex"],
        increase_in_working_capital=values["increase_in_working_capital"],
    )


def parse_tax_return(data: bytes, file_name: str) -> TaxReturn:
    doc = _document(data, file_name)
    lines = _labelled_lines(doc)
    currency = _currency(lines)
    year = _year(_one(lines, "fiscal_year"), "fiscal_year")
    status_item = _one(lines, "filing_status", required=False)
    status = status_item.value.casefold().strip() if status_item else "unknown"
    if status not in {"filed", "draft", "amended", "unknown"}:
        raise FinancialDocumentError(
            f"{file_name}: unsupported filing status {status!r}; expected filed/draft/amended/unknown."
        )
    return TaxReturn(tax_year=year, gross_receipts=_amount(_one(lines, "gross_receipts"), currency),
                     filing_status=status)


def parse_balance_sheet(data: bytes, file_name: str) -> BalanceSheet:
    doc = _document(data, file_name)
    lines = _labelled_lines(doc)
    currency = _currency(lines)
    as_of = _date(_one(lines, "as_of"), "as_of")
    amounts = {
        name: _amount(_one(lines, name), currency)
        for name in ("cash", "current_assets", "current_liabilities", "total_assets",
                     "total_liabilities", "equity", "total_interest_bearing_debt")
    }
    return BalanceSheet(as_of=as_of, **amounts)


def parse_debt_schedule(data: bytes, file_name: str) -> DebtSchedule:
    doc = _document(data, file_name)
    lines = _labelled_lines(doc)
    currency = _currency(lines)
    as_of = _date(_one(lines, "as_of"), "as_of")
    obligations: list[DebtObligation] = []
    seen: set[str] = set()
    for item in lines:
        label = item.label.strip()
        lower = _norm(label)
        if lower.endswith("monthly payment") or lower.endswith("monthly debt service"):
            creditor = re.sub(r"\s+(monthly payment|monthly debt service)$", "", label, flags=re.IGNORECASE).strip()
            if not creditor:
                raise FinancialDocumentError(f"{file_name}: debt schedule has an unnamed obligation.")
            key = _norm(creditor)
            if key in seen:
                raise FinancialDocumentError(f"{file_name}: duplicate debt obligation '{creditor}'.")
            seen.add(key)
            obligations.append(DebtObligation(
                creditor_label=creditor[:120], monthly_payment=_amount(item, currency), source=item.source,
            ))
    return DebtSchedule(as_of=as_of, obligations=obligations)


def parse_document_fingerprint(data: bytes) -> str:
    """Stable SHA-256 for extraction manifests; never used as a truth/quality score."""
    return hashlib.sha256(data).hexdigest()
