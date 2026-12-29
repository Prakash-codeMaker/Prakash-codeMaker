# VLM model selection — 29 December 2026

This is an experiment shortlist, not a declaration of a winner.

| Candidate | Intended role | Important evaluation question |
|---|---|---|
| PaddleOCR-VL 1.8 | Specialist document parsing | Does its compact document pipeline retain table structure and numeric accuracy on statements? |
| Qianfan-OCR | Multilingual document parsing / KIE | Does multilingual coverage translate to accurate bank-statement fields and usable source regions? |
| Qwen3-VL | General multimodal extraction | Can a general VLM follow strict evidence and abstention constraints on complex statements? |
| Tesseract | Local OCR baseline | How much structure/field accuracy is gained over a conventional OCR baseline? |
| olmOCR-2 (optional) | English document OCR control | Is a specialist OCR pipeline more reliable/cost-effective than a general VLM for English pages? |

## Selection rule
Run all candidates on identical frozen inputs. Compare field-level exact match, direction accuracy, evidence localization, abstention quality, balance reconciliation, latency and cost. A vendor leaderboard score is only context, not a direct substitute for this domain-specific comparison.

## Current status
- Tesseract smoke fixture: executed locally on a single synthetic page.
- Qwen2.5-VL adapter: exists but inference has not been executed.
- OpenAI-compatible endpoint adapter: exists; no live endpoint call has been executed.
- PaddleOCR-VL 1.8, Qianfan-OCR and Qwen3-VL: shortlisted, not benchmarked in this environment.

No comparative performance claim is made.
