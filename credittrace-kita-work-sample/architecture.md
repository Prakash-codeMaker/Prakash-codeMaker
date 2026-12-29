# Architecture

```
Labelled source PDFs / CSVs
       |
       +--> text-layer PDF reader
       +--> labelled CSV reader
       |
       v
Strict field/alias matcher
       |
       +--> reject ambiguous duplicates
       +--> reject missing required facts
       +--> preserve filename/page/line/excerpt
       +--> SHA-256 per-document manifest
       |
       v
Typed financial evidence objects
       |
       +--> three-year income statement spread
       +--> tax gross-receipts check
       +--> balance-sheet equation/current ratio
       +--> existing debt schedule
       +--> bank statement normalisation and reconciliation
       |
       v
Deterministic financial analysis
       |
       +--> EBITDA / simplified CFADS
       +--> annual debt service / DSCR
       +--> stress scenario
       +--> completeness and cross-document checks
       |
       v
Evidence-linked review memo
```

## Separation of responsibilities
- The document parser proposes only labelled source facts and does not invent missing values.
- Decimal calculations run in deterministic Python code.
- VLM output is a separate candidate-extraction path and must pass a strict evidence schema before it can enter downstream processing.
- Every derived metric retains the source references of its inputs.
- Missing information stays missing and drives an incomplete/review state.

## Not implemented
- arbitrary-layout financial-document parsing
- validated visual tamper detection
- real-borrower multi-tenancy, production access control or retention policy
- credit scoring, approval/decline decisions or lender integrations
