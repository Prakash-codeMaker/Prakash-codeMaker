# AOSSIE GSoC 2027 M1 — Evidence-backed security-review research

This branch contains a research-only, source-pinned candidate corpus and evaluation protocol for AOSSIE's M1 idea, **Better security review skills**.

## Why this research exists

AOSSIE M1 asks contributors to improve the `security-review` and `security-remediation` skills using evidence of real vulnerabilities, fewer false positives and measured improvements. Current AOSSIE work includes [PR #4](https://github.com/AOSSIE-Org/.skills/pull/4) (Solidity checklist/benchmark improvements) and [PR #5](https://github.com/AOSSIE-Org/.skills/pull/5) (evidence-backed exploitability gate). This research is intended as a complementary evaluation direction, not another checklist rewrite.

## Key external source

The [SmartBugs CVE Smart Contracts dataset](https://github.com/smartbugs/CVE-Smart-Contracts/tree/ed62986909d00f7260e38178fe9a6cd5064c9ef6) is pinned to commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6` (version 2026-08-14). Its README reports 542 contract records and 26 library/project artifacts, with 491 non-refuted, artifact-matched contract records having function-level locations.

**Important limitation:** the dataset maintainers explicitly state that CVE claims are not systematically verified for exploitability. These are candidate cases for adjudication, not automatic gold labels. Third-party source code retains its original licence; this research records links and locations rather than republishing that source.

## Best initial paired case

[CVE-2025-46834](https://github.com/alchemyplatform/modular-account/security/advisories/GHSA-jhp7-7cq9-m4pv) is a source-level allowlist bypass involving the `executeUserOp` path. The vulnerable parent snapshot is `fb3816fa964b4f8f1ce86ad5393b088e06229834`; the fix is `5e6f540d249afcaeaf76ab95517d0359fde883b0`. The upstream Foundry regression tests have now been executed on both pinned snapshots via GitHub Actions. On the vulnerable snapshot, the wrapped single-call and batch tests fail because allowlist prevalidation does not reject the operation; traces reach the inner `execute` / `executeBatch` paths. On the fixed snapshot, both tests pass 32 fuzz runs each. The corrected differential runner was verified end-to-end in [GitHub Actions run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098). See [reproduction results](REPRODUCTION_STATUS.md), the [non-blinded manual checklist sanity review](MANUAL_SKILL_SANITY_CHECK.md), and [AI session disclosure](AI_SESSION_DISCLOSURE.md). This manual review is not the AOSSIE agent runtime and cannot replace a blind, independently adjudicated skill run.

## Candidate register

See [CASE_REGISTER.md](CASE_REGISTER.md) for primary positives, cases awaiting reproduction, threat-model challenges, disputed/refuted controls and their source URLs.

## Evaluation protocol

See [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md). The protocol requires pinned runtime/tool configuration, two independent human adjudicators, blinded review, paired vulnerable/fixed snapshots, local-only execution and separate evaluation strata.

## Status

- Research and candidate curation completed.
- No AOSSIE skill execution performed.
- No independent adjudication or exploit reproduction completed.
- No new precision, recall or F1 result exists.
- No upstream AOSSIE issue or PR has been opened; public maintainer coordination is required first.\n- [GitHub Actions run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098) verifies the corrected differential runner end-to-end; original Foundry logs and artifacts are linked in `REPRODUCTION_STATUS.md`.
- The earlier six-case Python/React/Go synthetic benchmark remains a separate same-model self-consistency exercise, not an independent accuracy result.

This branch is a personal research artifact, not an AOSSIE-approved contribution.
