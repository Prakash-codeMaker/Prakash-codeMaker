# CreditTrace: a reliability layer between document extraction and credit analysis

**Independent engineering work sample | 29 December 2026**  
**Repository:** [CreditTrace v0.3.1](https://github.com/Prakash-codeMaker/Prakash-codeMaker/tree/credittrace-v0.3.1/credittrace-kita-work-sample)  
**Review:** [Draft pull request #14](https://github.com/Prakash-codeMaker/Prakash-codeMaker/pull/14)

## The problem I chose

Financial-document automation is not finished when a model reads a number from a PDF. A missed transaction, reversed debit/credit direction, stale balance, or contradiction between documents can produce a plausible-looking but incorrect downstream assessment.

I focused on the boundary between uncertain extraction and financial reasoning: how to preserve evidence, validate extracted facts, reconcile them deterministically and make uncertainty visible to a human reviewer.

## What I built

CreditTrace is a Python prototype that:

1. Reads supported labelled text-layer PDFs and CSVs and retains page/line/source references and document hashes.
2. Normalizes bank-statement transactions and checks running-balance consistency.
3. Assembles synthetic income statements, tax returns, balance sheets, debt schedules and statement evidence into a typed borrower case.
4. Calculates simplified EBITDA, CFADS, debt service and DSCR using deterministic decimal arithmetic.
5. Emits missing-data and inconsistency findings for human review rather than silently inventing values or issuing a lending decision.
6. Keeps a separate VLM candidate-extraction path behind strict JSON, evidence-text and bounding-box validation.

## What I verified

- 67 automated tests pass in a clean extraction of the standalone v0.3.1 source release.
- The generated statement regression corpus contains 100 synthetic statements and 6,684 transactions; within its known schema, the local test reports exact row/field agreement.
- A separate controlled suite detected all 100 deliberately injected balance-break scenarios.
- A seven-document synthetic borrower case mapped all seven configured document roles and generated a review-required result.
- A one-page Tesseract smoke fixture recovered 7/7 known rows and 35/35 field cells.

All of these results use synthetic fixtures. They are not measurements on real borrower documents and do not establish lender-grade accuracy.

## What did not work — and why I am not claiming a VLM result

I attempted an anonymous Qwen2.5-VL-3B-Instruct smoke call through a public Hugging Face ZeroGPU Space, using only the synthetic statement fixture. The request reached response parsing, but the returned text was not valid JSON. It did not pass the output parser or evidence validator, so there is no VLM extraction score and no OCR-versus-VLM winner.

I then updated the runner to preserve the raw response and exact failure stage. I would treat this as a debugging/evaluation issue to resolve, not paper over with a manually repaired model response.

## Why I think this is relevant to Kita

I do not present CreditTrace as a replacement for Kita's document-understanding product or claim it outperforms Kita's models. The narrower contribution is a concrete exploration of reliability after extraction: provenance, deterministic financial invariants, cross-document consistency, explicit abstention and reviewable failure states.

Those are useful seams to investigate when AI-extracted financial data is consumed by underwriting or other high-consequence workflows. The prototype is deliberately small enough to inspect and reproduce, and the assumptions and gaps are documented.

## Limitations and next validation steps

The current ingestion path is strict and template/label based; it is not arbitrary scanned-document understanding. The VLM path has no validated result. The benchmark uses synthetic data only. Production authentication, multi-tenancy, secure retention, real-borrower privacy controls, lender integrations and a fraud classifier are not implemented.

The next meaningful experiment would use a permissioned, independently labelled set of diverse real document layouts, held-out by source/template. Extraction models should be compared on identical pages using field exact match, debit/credit direction, evidence localization, abstention quality, reconciliation outcomes, latency and cost. High-impact monetary fields should receive independent human review.

**The engineering question behind this work is simple:** how do we make a financial fact not only extractable, but traceable, reconcilable and safe to review?
