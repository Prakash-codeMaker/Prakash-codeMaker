# Openbenchmarks issue #88 — field-integrity regression lab

This is a standalone, offline work sample investigating the second false-positive class reported in [Openbenchmarks issue #88](https://github.com/openbenchmarks-labs/OB-Code-WebSearch/issues/88).

## Problem

A required request field can be incorrectly treated as present when its name appears only inside another field's value, for example:

- note=no channel filter, so all channels are exported
- columns=["Name", "Timestamp", "Channel"]

Neither entry actually supplies a channel request parameter.

## Proposed rule

Count a field name only when it is an actual structured key, an explicit name=value or "name": value key, a dotted/indexed/slashed key path, or a complete standalone field entry. Do not promote arbitrary prose or array values into field names. Fixed-value matching remains attached to the matching key.

The separate version-placeholder problem in issue #88 is outside this lab; see [PR #89](https://github.com/openbenchmarks-labs/OB-Code-WebSearch/pull/89).

The exact proposed upstream diff is included at patches/issue-88-key-only-field-matching.patch. A ready-to-review PR description is in PROPOSED_PR.md.

## Run the tests

From this directory, run:

    PYTHONPATH=src python -m unittest discover -s tests -v

The local suite contains 22 tests: 11 reproduction/prototype tests and 11 compatibility tests against an executable mirror of the proposed upstream helper.

## Scope and evidence boundary

- This repository contains an offline reproduction and a proposed compatibility rule.
- It does not modify the Openbenchmarks repository, and it is not an upstream pull request.
- The 22 local regression tests pass in the working environment.
- The full upstream checkout, official harness.answer self-test, and public/validation/private benchmark re-grade have not been run.
- No provider API is called and no private benchmark data is used.

Before any upstream change is accepted, maintainers should run the full official test suite and inspect all changed verdicts, especially historical answer formats that may rely on natural-language field descriptions.
