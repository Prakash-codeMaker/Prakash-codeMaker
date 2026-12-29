# CreditTrace v0.3.1 — validation summary

## Test status

- 67 automated tests pass in the locally clean-extracted standalone source package.
- Python compile check passes for `src`, `scripts` and `tests`.
- The synthetic raw-document CLI extracts all seven configured document roles and emits a source manifest, machine-readable report and review memo.
- The GitHub Actions workflow tests the reconstructed package on Python 3.11 and 3.12. Check the repository Actions page for the current branch-head result; the optional VLM smoke step is deliberately non-blocking.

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

The generated statement regression corpus has 100 synthetic statements and 6,684 generated transaction rows. Within the supported synthetic CSV schema, the local regression run reported full row/field agreement and 400/400 expected financial-signal comparisons. A separate 100-case controlled fault suite detected its injected balance-break scenarios. These are fixture-specific regression checks; they do not estimate real-bank accuracy, fraud precision, specificity or generalization.

## OCR baseline

The one-page synthetic Tesseract smoke fixture recovered 7/7 known transaction rows and 35/35 field cells. This result applies only to that generated page and its known schema; it is not a real-world OCR accuracy estimate.

## VLM experiment

An anonymous Qwen2.5-VL-3B-Instruct call was attempted through the public Hugging Face ZeroGPU Space using a single synthetic statement image. The request reached response parsing, but the returned content was not valid JSON and raised a JSON parsing error. Consequently:

- no structured VLM output passed validation;
- no VLM field/row accuracy or evidence-localization score is available;
- no OCR-versus-VLM comparison or model winner is claimed.

The follow-up runner change retains the raw model text and records the failure stage, so the response can be diagnosed from the optional CI artifact. See [zerogpu_vlm_evaluation.md](zerogpu_vlm_evaluation.md).

## Scope gaps

1. Raw financial-document parsers require explicit known labels and text-layer or labelled CSV input.
2. Arbitrary scanned statements and raw scanned tax/P&L/balance-sheet inputs are not yet routed through a validated end-to-end vision parser.
3. No independent human-labelled real-world financial document benchmark exists.
4. There is no validated fraud classifier or lending policy.
5. Production-grade authentication, tenancy, retention and lender integrations are outside this prototype.
