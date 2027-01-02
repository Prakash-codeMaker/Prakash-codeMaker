# AOSSIE GSoC 2027 M1 — Evidence-backed security-review research

This branch contains a research-only, source-pinned candidate corpus and evaluation protocol for AOSSIE's M1 idea, **Better security review skills**. It is not an AOSSIE-approved contribution.

## Why this research exists

AOSSIE M1 asks contributors to improve the `security-review` and `security-remediation` skills using evidence of real vulnerabilities, fewer false positives and measured improvements. Current AOSSIE work includes [PR #4](https://github.com/AOSSIE-Org/.skills/pull/4) (Solidity checklist/benchmark improvements) and [PR #5](https://github.com/AOSSIE-Org/.skills/pull/5) (evidence-backed exploitability gate). This research is intended as a complementary evaluation direction, not another checklist rewrite.

## Key external source

The [SmartBugs CVE Smart Contracts dataset](https://github.com/smartbugs/CVE-Smart-Contracts/tree/ed62986909d00f7260e38178fe9a6cd5064c9ef6) is pinned to commit `ed62986909d00f7260e38178fe9a6cd5064c9ef6` (version 2026-08-14). Its README reports 542 contract records and 26 library/project artifacts, with 491 non-refuted, artifact-matched contract records having function-level locations.

**Important limitation:** the dataset maintainers explicitly state that CVE claims are not systematically verified for exploitability. These are candidate cases for adjudication, not automatic gold labels. Third-party source code retains its original licence; this research records links and locations rather than republishing that source.

## Best initial paired case

[CVE-2025-46834](https://github.com/alchemyplatform/modular-account/security/advisories/GHSA-jhp7-7cq9-m4pv) is a source-level allowlist bypass involving the `executeUserOp` path. The vulnerable parent snapshot is `fb3816fa964b4f8f1ce86ad5393b088e06229834`; the fix is `5e6f540d249afcaeaf76ab95517d0359fde883b0`.

The upstream Foundry regression tests ran against both pinned snapshots in [GitHub Actions run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098). On the vulnerable snapshot, the wrapped single-call and batch tests fail their expected allowlist-rejection assertion, and the traces enter the wrapped `execute` / `executeBatch` paths. On the fixed snapshot, both tests pass 32 fuzz runs each. The workflow passes because the runner checks for those expected vulnerable-version failures and trace markers. This is a regression-test reproduction in isolated Foundry test environments on GitHub-hosted runners—not a live exploit or a local run on the contributor's computer.

See [reproduction results](REPRODUCTION_STATUS.md), the [non-blinded manual checklist sanity review](MANUAL_SKILL_SANITY_CHECK.md), [AI session disclosure](AI_SESSION_DISCLOSURE.md), and the [follow-up verification and maintainer brief](FOLLOWUP_VERIFICATION_AND_COORDINATION.md). The manual checklist review is not the AOSSIE agent runtime and cannot replace a blind, independently adjudicated skill run.

## Candidate register

See [CASE_REGISTER.md](CASE_REGISTER.md) for primary positives, cases awaiting reproduction, threat-model challenges, disputed/refuted controls and their source URLs.

## Evaluation protocol

See [BENCHMARK_PROTOCOL.md](BENCHMARK_PROTOCOL.md). The protocol requires pinned runtime/tool configuration, two independent human adjudicators, blinded review, paired vulnerable/fixed snapshots, isolated local-EVM execution, and separate evaluation strata.

## Status

- Research and candidate curation: completed.
- One paired source-level regression reproduction: verified in GitHub-hosted Foundry jobs on pinned vulnerable and fixed commits.
- AOSSIE skill execution in an agent runtime: not completed.
- Independent human adjudication and blinded evaluation: not completed.
- Precision, recall or F1 for the AOSSIE skill: no result exists.
- Upstream AOSSIE issue, PR, Discord message or maintainer approval: none. Public coordination is required before proposing upstream work.
- The earlier six-case Python/React/Go synthetic benchmark remains a separate same-model self-consistency exercise, not an independent accuracy result.

This branch is a personal research artifact, not an AOSSIE-approved contribution.
