# AOSSIE security-review checklist application — CVE-2025-46834

> **Status:** non-blinded manual checklist application by GPT-6. This is not an execution of AOSSIE's skill inside Claude Code or another independent agent runtime, and it is not an independently adjudicated benchmark result. The CVE and fix were already known before this review.

## Vulnerable snapshot report

### Report metadata

- **Reviewing agent / model:** OpenAI GPT-6
- **Reasoning effort / tier:** not disclosed by runtime
- **Review date and time:** 2027-01-02T09:31:58Z (UTC)
- **AOSSIE skill source:** `.skills` main commit `6bd0a29ee68ced7e1ea8c44b8fcaa30849ed6049`

## Scope

Reviewed the complete `src/modules/permissions/AllowlistModule.sol` and `src/modules/ModuleBase.sol` source files in Alchemy Modular Account at vulnerable parent commit `fb3816fa964b4f8f1ce86ad5393b088e06229834`. Detected project type: Solidity smart contract. The review scope is the two files that implement validation-phase calldata parsing and the allowlist validation hook; it is not a full-repository audit. The static review was separately corroborated by the pinned Foundry regression run documented below.

## Findings

### Finding 1: Allowlist prevalidation bypass for executeUserOp-wrapped UserOperations — `src/modules/permissions/AllowlistModule.sol:156`

- **Severity:** Medium
- **Confidence:** 0.94
- **Category:** access_control
- **Description:** `preUserOpValidationHook` passes `userOp.callData` directly to `checkAllowlistCalldata`. In the vulnerable implementation, that checker only handles `IModularAccount.execute` and `executeBatch` selectors. When the UserOperation uses the `executeUserOp` wrapper, the leading selector is neither of those values; the checker has no rejecting default branch and simply returns without calling `_checkCallPermission`. The prevalidation hook therefore returns success while the account later unwraps and executes the inner call. A session-key validation entity whose allowlist is intended to restrict target addresses or selectors can use this route to bypass those restrictions.
- **Exploit Scenario:** A smart account has a session-key validation entity and the AllowlistModule configured to restrict which target contracts or function selectors that entity may call. The key submits a PackedUserOperation whose calldata is wrapped with `executeUserOp` and whose inner call is an `execute` or `executeBatch` operation targeting a disallowed address or selector. The vulnerable prevalidation hook sees the wrapper selector, skips the allowlist branches, and returns success. The account then enters `executeUserOp` and dispatches the inner call. The upstream Foundry regression test demonstrates the failure of the expected allowlist rejection and traces the wrapped inner execution path on this pinned source snapshot.
- **Recommendation:** During validation, parse the UserOperation's calldata using a validation-phase-aware parser that recognizes `executeUserOp`, extracts the inner selector and calldata, and passes that data into the allowlist checker. Reject malformed or unsupported execution encodings rather than silently skipping a permission check. Keep runtime-phase parsing separate from validation-phase parsing. Retain regression tests for wrapped single and batch calls across normal and semi-modular account modes.

## Notes

No additional notes for this two-file scope.

## Limitations

- This review does not replace a full manual audit or a penetration test.
- The checklist review itself is static source analysis. The separate Foundry run below is the runtime corroboration; the static review did not execute code.
- Confidence scores are the reviewing model's self-assessment, not calibrated statistical probabilities.
- Absence of additional findings does not mean the code is secure.
- The CVE and vendor fix were known before the review. This review is therefore non-blinded and cannot be counted as independent skill accuracy.
- Review-specific limitations: only the two named files and their direct call path were reviewed; no deployed account or live network was touched. No independent human adjudicator or separate AOSSIE agent runtime was used.

## Fixed snapshot comparison

### Report metadata

- **Reviewing agent / model:** OpenAI GPT-6
- **Reasoning effort / tier:** not disclosed by runtime
- **Review date and time:** 2027-01-02T09:31:58Z (UTC)
- **AOSSIE skill source:** `.skills` main commit `6bd0a29ee68ced7e1ea8c44b8fcaa30849ed6049`

## Scope

Reviewed the same two files at fixed commit `5e6f540d249afcaeaf76ab95517d0359fde883b0`.

## Findings

No findings meeting the AOSSIE security-review confidence threshold (0.7) were identified in this two-file scope for the specific executeUserOp allowlist bypass.

The fixed `preUserOpValidationHook` calls `_validationPhaseGetSelectorAndCalldata(userOp.callData)` and passes the extracted selector and payload to `checkAllowlistCalldata`. The parser explicitly handles the `executeUserOp` wrapper. The same upstream single and batch regression tests pass 32 fuzz iterations each on this fixed snapshot.

## Notes

### Note 1: Other selectors are not handled by the allowlist checker — `src/modules/permissions/AllowlistModule.sol:291`

- **Category:** review-boundary
- **Observation:** `checkAllowlistCalldata` handles the `execute` and `executeBatch` selectors. Other selectors do not enter either branch.
- **Rationale:** In the tested validation route, the fixed validation parser extracts the inner selector from `executeUserOp`, and the relevant account execution tests exercise the supported `execute` and `executeBatch` paths. This two-file review did not establish another reachable execution path that could make this a vulnerability. Keep this behavior under review if the account's supported UserOperation call formats expand.

## Limitations

- This is a two-file comparison, not a full audit of the fixed release.
- The static review is non-blinded; the advisory and fix were already known.
- The 32 fuzz runs per fixed test establish only the exercised test behavior, not universal security.
- No deployed account, live network, independent reviewer or separate AOSSIE agent runtime was used.

## Separate runtime evidence

The corrected differential runner completed successfully in [GitHub Actions run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098). It ran the upstream wrapped UserOperation single and batch regression tests against both pinned source commits. The vulnerable snapshot failed the expected allowlist-rejection assertions after reaching the wrapped execution path; the fixed snapshot passed both tests with 32 fuzz runs each. See [REPRODUCTION_STATUS.md](REPRODUCTION_STATUS.md).

This report is a transparent research artifact to help plan a blind, independently adjudicated evaluation. It is not an AOSSIE-approved security report or contribution.
