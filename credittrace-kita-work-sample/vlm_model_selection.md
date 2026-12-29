# VLM model selection — 29 December 2026

This is an experiment shortlist, not a declaration of a winner.

| Candidate | Intended role | Current evidence / next question |
|---|---|---|
| PaddleOCR-VL 1.8 | Specialist document parsing | Not benchmarked here. Test numeric exact match, table structure and evidence localization on the same frozen statement pages. |
| Qianfan-OCR | Multilingual document parsing / KIE | Not benchmarked here. Test whether multilingual coverage translates into accurate statement fields and usable source regions. |
| Qwen3-VL | General multimodal extraction | Not benchmarked here. Evaluate strict evidence, abstention and schema compliance on complex statements. |
| Qwen2.5-VL-3B-Instruct | Low-cost VLM smoke candidate | One anonymous ZeroGPU call was attempted. Its returned content failed JSON parsing; no validated fields or metrics were produced. |
| Tesseract | Local OCR baseline | Executed on one synthetic statement-page fixture: 35/35 field cells and 7/7 transaction rows recovered. |
| olmOCR-2 (optional) | English-focused document OCR control | Not benchmarked here. Include only if it can be run against the same frozen input and resource constraints. |

## Selection rule

Run all candidates on identical frozen inputs. Compare field-level exact match, direction accuracy, evidence localization, abstention quality, balance reconciliation, latency and cost. A vendor leaderboard score is context, not a substitute for a domain-specific comparison.

## Current status

- Tesseract: single-page synthetic smoke fixture completed.
- Qwen2.5-VL: live request attempted through a public ZeroGPU Space; response was invalid JSON and did not pass parsing/validation.
- OpenAI-compatible endpoint adapter: implemented; no live endpoint call is recorded.
- PaddleOCR-VL 1.8, Qianfan-OCR, Qwen3-VL and olmOCR-2: shortlisted, not benchmarked in this environment.

No comparative performance claim is made. A useful next evaluation requires a frozen, held-out corpus with multiple layouts, permissioned real documents, hidden ground truth and independent review of high-impact monetary fields.
