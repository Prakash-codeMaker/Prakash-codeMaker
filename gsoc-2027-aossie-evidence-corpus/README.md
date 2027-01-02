# AOSSIE GSoC 2027 M1 — Evidence-backed security-review research

This branch contains a research-only, source-pinned candidate corpus and evaluation protocol for AOSSIE's M1 idea, **Better security review skills**.

## Why this research exists

AOSSIE M1 asks contributors to improve the `security-review` and `security-remediation` skills using evidence of real vulnerabilities, fewer false positives and measured improvements. Current AOSSIE work includes [PR #4](https://github.com/AOSSIE-Org/.skills/pull/4) (Solidity checklist/benchmark improvements) and [PR #5](https://github.com/AOSSIE-Org/.skills/pull/5) (evidence-backed exploitability gate). This research is intended as a complementary evaluation direction, not another checklist rewrite.

## Key external source

The [SmartBugs CVE Smart Contracts dataset](https://github.com/smartbugs/CVE-Smart-Contracts/tree/ed62986909d00f7260e38178fe9a6cd5064c9ef6) is pinned to commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6` (version 2026-08-14). Its README reports 542 contract records and 26 library/project artifacts, with 491 non-refuted, artifact-matched contract records having function-level locations.

**Important limitation:** the dataset maintainers explicitly state that CVE claims are not systematically verified for exploitability. These are candidate cases for adjudication, not automatic gold labels. Third-party source code retains its original licence; this research records links and locations rather than republishing that source.

## Best initial paired case

[CVE-2025-46834](https://github.com/alchemyplatform/modular-account/security/advisories/GHSA-jhp7-7cq9-m4pv) is a source-level allowlist bypass involving the `executeUserOp` path. The vulnerable parent snapshot is `fb3816fa964b4f8f1ce86ad5393b088e06229834`; the fix is `5e6f540d249afcaeaf76ab95517d0359fde883b0`. I inspected the pre-fix and fix code paths and the changes to tests for wrapped single and batch UserOperations. It still needs a local test run and independent human adjudication.

## Candidate register

See [CASE_REGISTER.md](CASE_REGISTER.md) for primary positives, cases awaiting reproduction, threat-model challenges, disputed/refuted controls and their source URLs.

## Evaluation protocol

See [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md). The protocol requires pinned runtime/tool configuration, two independent human adjudicators, blinded review, paired vulnerable/fixed snapshots, local-only execution and separate evaluation strata.

## Status

- Research and candidate curation completed.
- No AOSSIE skill execution performed.
- No independent adjudication or exploit reproduction completed.
- No new precision, recall or F1 result exists.
- No upstream AOSSIE issue or PR has been opened; public maintainer coordination is required first.
- The earlier six-case Python/React/Go synthetic benchmark remains a separate same-model self-consistency exercise, not an independent accuracy result.

This branch is a personal research artifact, not an AOSSIE-approved contribution.
