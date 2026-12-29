# CreditTrace v0.3.1 — evidence-first financial document intelligence

**Status:** Independent engineering work sample  
**License:** MIT  
**Data:** Synthetic fixtures only  
**Relationship to Kita:** Independent work; not affiliated with Kita and does not reproduce proprietary implementation.

CreditTrace explores a specific reliability problem in financial-document automation: a correctly extracted number does not guarantee a correct financial assessment. The system preserves source references, applies deterministic financial calculations, checks cross-document consistency and returns reviewable exceptions rather than silently filling gaps.

## Reproduce from this GitHub branch

The complete standalone source archive is included in this branch as 16 text payload segments. Reassemble it and verify its SHA-256 before extracting:

```bash
python scripts/reassemble_source_release.py
tar -xzf CreditTrace_v0.3.1_GitHub_Standalone.tar.gz
cd CreditTrace_v0.3.1

python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev,ocr,demo]"

# System dependency for the OCR smoke test:
# Ubuntu/Debian: sudo apt-get install tesseract-ocr
python scripts/generate_synthetic_dataset.py --count 100 --out data/synthetic
python scripts/create_demo_pdf.py
python scripts/generate_synthetic_borrower_documents.py

python -m pytest -q
python -m compileall -q src scripts tests
python scripts/run_benchmark.py
python scripts/analyze_borrower_documents.py
python scripts/benchmark_ocr_vs_vlm.py
```

Python 3.11+ is required. The branch's GitHub Actions workflow runs source reassembly, installation, deterministic fixture generation, tests, compilation, benchmarks and the borrower-case pipeline on Python 3.11 and 3.12.

## What the system does

- Extracts labelled financial facts from supported text-layer PDFs and CSV inputs.
- Normalizes statement transactions and checks running-balance consistency.
- Preserves page/line/source references and per-document SHA-256 manifests.
- Assembles multi-year income statements, tax returns, balance sheets, debt schedules and bank-statement evidence into one typed borrower case.
- Computes simplified EBITDA, CFADS, debt service and DSCR using deterministic decimal arithmetic.
- Emits missing-data and inconsistency findings that require human review.
- Exposes a provider-neutral OpenAI-compatible VLM adapter with strict output/evidence validation.

## Verified synthetic results

- **67 automated tests pass** in the locally clean-extracted standalone source package.
- A seven-document synthetic borrower case maps 7/7 configured roles without missing roles.
- The synthetic case produces FY2025 EBITDA USD 248,000, simplified CFADS USD 150,000, total annual debt service USD 159,000, base DSCR 0.9434× and status `REVIEW_REQUIRED`.
- The statement regression corpus contains 100 generated statements and 6,684 transaction rows. Within the generated schema, the local regression run reported exact row/field agreement and detected all 100 deliberately injected balance-break scenarios.
- A one-page synthetic OCR smoke fixture recovered 7/7 known transactions and 35/35 field cells with Tesseract. This is one generated layout, not a real-world accuracy estimate.

Every result above is synthetic and fixture-specific. It is not evidence of lender-grade performance, fraud-detection precision or generalization to unseen banks.

## OCR and VLM status

The OCR smoke benchmark measures a Tesseract baseline on one synthetic statement page. The local run recorded 35/35 exact field cells and 7/7 row recall; latency is machine-dependent.

The Qwen2.5-VL and OpenAI-compatible VLM adapters are implemented, but **live VLM inference has not been executed** in the current no-cost environment. The benchmark report explicitly records the VLM status as `not_run` when runtime dependencies or an endpoint are unavailable. This is not a model comparison and no VLM winner or superiority claim is made.

Optional local VLM dependencies are documented in `pyproject.toml`. Hosted inference may incur cost; do not configure a paid endpoint without an explicit budget and authorization.

## Scope and safety boundaries

- Financial document ingestion is a strict labelled/template parser for supported text-layer PDFs and CSVs. It is not arbitrary scanned-document understanding.
- OCR/VLM outputs must be evaluated and evidence-validated before they are connected to borrower-case analysis.
- Integrity signals are human-review cues, not proof of tampering or a validated fraud classifier.
- CFADS and DSCR are simplified research calculations, not lender policy.
- The prototype does not issue credit approvals, declines or lending advice.
- Production authentication, tenant isolation, regulated retention, privacy controls and lender integrations are not implemented.
- Use synthetic data only; do not upload real borrower or customer financial information.

## Differentiation

The central engineering focus is the boundary between uncertain extraction and downstream financial reasoning: preserve provenance, apply deterministic reconciliation invariants, identify cross-document conflicts, and abstain or request review when evidence is incomplete. The goal is not to claim a better general-purpose VLM; it is to make document-derived financial facts auditable and safer to use.

See `architecture.md`, `benchmark_summary.md`, `evaluation_plan.md` and `vlm_model_selection.md` for architecture and evaluation details.
