# Proposed upstream pull request

**Title:** `judge: only count actual request keys as required fields`

**Base:** `openbenchmarks-labs/OB-Code-WebSearch:main`

**Head:** apply `patches/issue-88-key-only-field-matching.patch` on a fork, then push the branch.

## Description

Completes the second part of #88 without duplicating #89.

The current `_gives()` name-only path tokenizes an entire field entry, including free-text and list values. That can make an answer appear to send a required request field even when the field name occurs only inside another field's value. The two examples in #88 demonstrate this for a prose `note` and a `columns` list.

This change extracts names from structured JSON keys, dotted/indexed/slashed paths, explicit `name=value` / `"name": value` entries, and complete standalone field entries. It does not promote arbitrary prose or array values into field names. Fixed values continue to be checked against the value attached to the matching key.

Two planted false cases are added to `judge/cases.jsonl` for the reported `channel` false positives.

## Local verification performed

- Standalone regression lab: 22/22 tests pass (11 prototype tests and 11 tests against an executable mirror of the exact proposed patch).
- Proposed patch: applied cleanly to a minimal fixture matching the current `_gives()` source context.
- Patched fixture: `python -m py_compile judge/checks.py` passes.
- Fixture assertions: both reported false positives fail; the exact patch helper also passes compatibility tests for `$top=1`, required fixed values, nested JSON, bare fields and dotted/indexed/slashed paths.
- Added JSONL rows: both parse and carry `expected: false`.

## Not yet verified

The complete upstream checkout, official `harness.answer` self-test, and public/validation/private re-grading were not run. Please run those in CI or against a clean full checkout before merge, and inspect any changed verdicts. The patch is a proposed compatibility change for the field-name rule, not a claim that every historical free-text format is covered.

Closes only the field-value half of #88; the version-placeholder half is addressed separately by #89.
