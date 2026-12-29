# Evaluation plan

## Benchmark design
Build a held-out, versioned set of synthetic and appropriately permissioned document examples. Split at the document template/source level so near-identical pages do not leak across train/dev/test. Keep hidden ground truth outside model prompts.

## Systems to compare
1. Tesseract OCR plus deterministic column parsing.
2. PaddleOCR-VL document parsing.
3. Qianfan-OCR or another multilingual key-information extraction model.
4. Qwen3-VL as a general-purpose VLM.
5. Optional olmOCR-2 as an English-focused document OCR control.

Vendor-reported benchmarks are not interchangeable. All candidates must process the same pages and be evaluated using the same normalized schema.

## Metrics
- row recall and precision
- exact match for date, description, debit, credit and balance
- monetary value exact match after normalized decimal parsing
- bounding-box overlap / field localization
- debit-versus-credit direction accuracy
- abstention quality on unreadable/ambiguous fields
- page-level completeness and cross-row balance consistency
- latency, token count and measured inference cost

## Critical design controls
- same input images, DPI, crop policy and page order
- fixed prompts, schema version and decoding settings per model
- capture model/provider ID and version
- record all errors and abstentions; do not score missing values as correct
- preserve a frozen test set and publish its SHA-256
- report confidence intervals and error categories, not only one aggregate score

## Minimum gates before connecting to borrower-case analysis
- strict schema validation
- evidence text and page-region box for every non-null field
- abstain when debit/credit direction is ambiguous
- deterministic reconciliation after extraction
- independent human review of high-impact monetary fields
