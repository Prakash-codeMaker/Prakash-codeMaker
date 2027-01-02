# AOSSIE cross-stack security-review evaluation

An independent, small-scale benchmark exploring how AOSSIE's published security-review guidance applies across Python, React, and Go.

## Included cases

- Python path traversal: vulnerable example and safe resolved-path containment control.
- React XSS: user-controlled HTML sink and DOMPurify-sanitized control.
- Go session IDs: time-seeded math/rand and crypto/rand control.

## Draft run results

The manually applied review pass reported 3 true positives, 0 false positives, and 0 false negatives across six synthetic fixtures. The scorer therefore reports precision 1.00, recall 1.00, and F1 1.00.

**Important limitation:** the fixtures and draft labels were prepared with GPT-6, and GPT-6 also performed the review pass. This is same-model self-consistency only—not independent accuracy, a production security audit, or evidence of real-world detection performance.

## Validation performed

- 6 scorer unit tests passed.
- Python fixtures passed AST parsing and Python compile checks.
- Both Go fixtures compiled with `go test`; `gofmt` reported no diff.
- No live Flask exploit, browser-based XSS execution, Go token attack, or React production build was performed.

## Human review required

Please inspect `HUMAN_REVIEW_CHECKLIST.md` and the individual reports before treating the findings as accepted. This is an independent prototype; it is not an AOSSIE-approved submission, and no upstream AOSSIE PR has been opened.

## Download

[Download the complete evaluation package](benchmark.zip)

SHA-256: `edc918c71b6740ef68972899ba8bd2d4cf459e94736bf854e8b6759dd9af86e2`
