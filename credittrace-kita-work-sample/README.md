# CreditTrace v0.3.1 — evidence-first financial document intelligence

**Status:** Independent engineering work sample on a review branch  
**License:** MIT  
**Data:** Synthetic fixtures only

CreditTrace is a research prototype for extracting structured financial facts from labelled source documents, reconciling bank-statement transactions, and constructing a source-linked SME borrower case. It is not affiliated with Kita and does not reproduce any proprietary implementation.

## What changed in v0.3.1

- Added conservative label-based extraction for text-layer PDF and labelled CSV financial statements, tax returns, balance sheets and debt schedules.
- Added role-mapped raw-document assembly for a multi-year borrower case.
- Added per-document SHA-256, byte count, extraction method and missing-role manifest.
- Kept monetary arithmetic deterministic and source references attached to each value.
- Added a provider-neutral OpenAI-compatible VLM endpoint adapter with strict evidence and bounding-box validation.
- Added a raw-document CLI and API endpoint.
- Added regression tests for missing fields, duplicate labels, role/year mismatches, currency checks and source provenance.

## Reproduce the synthetic case

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
pytest -q
python scripts/analyze_borrower_documents.py
```

The script reads the seven labelled source files in `data/synthetic/borrower_documents/`: three annual income statements, a tax return, a balance sheet, a debt schedule and a bank-statement CSV. It then reconstructs the case without filling missing fields.

## Verified local results

- **67 automated tests passed** in the local v0.3.1 environment.
- Raw-document case extraction returned 7/7 required document roles.
- FY2025 EBITDA: USD 248,000.
- Simplified CFADS: USD 150,000.
- Total annual debt service: USD 159,000.
- Base DSCR: 0.9434×.
- Case status: `REVIEW_REQUIRED`.

All values above come from generated synthetic fixtures. They are not a real borrower assessment or a lending recommendation.

## Extraction boundary

The financial-document parser is a strict, labelled, text-layer/template parser. It is not arbitrary-PDF understanding and it does not perform general-purpose OCR across all source types. It rejects ambiguous duplicate labels, unsupported layouts, missing required fields and currency mismatches. For scanned pages, a separate OCR/VLM pipeline must be evaluated before connecting its output to this case builder.

The OpenAI-compatible VLM adapter is implemented, but **live VLM inference has not been run** in the local environment. Do not interpret the adapter or synthetic fixtures as model performance evidence.

## Model evaluation

The planned document model comparison includes PaddleOCR-VL 1.8, Qianfan-OCR, Qwen3-VL and Tesseract as a baseline. Vendor benchmark numbers are not directly comparable; CreditTrace needs a held-out domain-specific test set and must evaluate exact field accuracy, evidence localization, abstention, latency and cost on identical inputs.

## Safety and limitations

- Use synthetic data only. Do not upload real borrower statements, tax returns or customer data.
- Document-integrity signals are human-review cues, not proof of forgery.
- CFADS and DSCR are simplified research calculations, not validated lender policy.
- The prototype does not issue a credit decision or provide lending advice.
- Production authentication, tenant isolation, regulated retention and lender integrations are not implemented.

See [`architecture.md`](architecture.md), [`benchmark_summary.md`](benchmark_summary.md), [`evaluation_plan.md`](evaluation_plan.md) and [`vlm_model_selection.md`](vlm_model_selection.md). The complete source-release archive also contains the full security notes and local test suite.

## GitHub branch contents

The `credittrace-v0.3.1` review branch contains this overview, evaluation documents, and selected implementation modules for public inspection. The full runnable v0.3.1 project (including the complete package tree, generated fixtures, all tests and validation scripts) is distributed as the source-release ZIP attached in the accompanying ChatGPT conversation. The GitHub connector did not expose a reliable binary-asset upload operation, so this branch is intentionally not described as a complete standalone package.

The selected source modules on this branch include:
- `src/credittrace/borrower_ingestion.py`
- `src/credittrace/ingestion/financial_docs.py`
- `src/credittrace/vision/openai_compatible.py`
- `scripts/analyze_borrower_documents.py`

The locally verified **67-test result applies to the complete source-release ZIP**, not to a checkout of this partial GitHub review branch by itself.
