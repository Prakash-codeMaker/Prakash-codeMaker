# CreditTrace v0.3.1 — validation summary

## Test status
- 67 automated tests pass locally.
- Python compile check passes for `src`, `scripts` and `tests`.
- The synthetic raw-document CLI extracts all seven configured document roles and emits a source manifest, machine-readable report and review memo.

## Synthetic borrower-case results

| Metric | Synthetic result |
|---|---:|
| FY2025 revenue | USD 1,240,000 |
| FY2025 EBITDA | USD 248,000 |
| Simplified CFADS | USD 150,000 |
| Existing annual debt service | USD 108,600 |
| Proposed annual debt service | USD 50,400 |
| Total annual debt service | USD 159,000 |
| Base DSCR | 0.9434× |
| Stress DSCR | 0.8019× |
| Review status | REVIEW_REQUIRED |

These values are generated to exercise the calculations and evidence links. They are not real borrower results.

## Statement benchmark

The separate generated statement regression corpus has 100 synthetic statements and 6,684 generated transaction rows. Within the supported synthetic CSV schema, the local run reported full row/field agreement and 400/400 expected financial signal comparisons. A separate 100-case controlled fault suite detected its injected balance-break scenarios. These are fixture-specific regression checks; they do not estimate real-bank accuracy, fraud precision, specificity or generalisation.

## OCR / VLM status

The narrow synthetic one-page OCR smoke fixture recovered its known transactions. The latest VLM adapter was not executed because a compatible inference endpoint/runtime was unavailable in the local environment. VLM performance is therefore **not measured**. There is no claim that VLM outperforms OCR.

## Scope gaps
1. The raw financial-document parsers require explicit known labels and text-layer or labelled CSV input.
2. Arbitrary scanned statements and raw scanned tax/P&L/balance-sheet inputs are not yet routed through a validated end-to-end vision parser.
3. No independent human-labelled real-world financial document benchmark exists.
4. There is no validated fraud classifier or lending policy.
