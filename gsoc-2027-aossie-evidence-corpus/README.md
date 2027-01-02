# AOSSIE GSoC 2027 M1 — Evidence-backed security-review research

This branch contains a research-only, source-pinned candidate corpus and evaluation protocol for AOSSIE's M1 idea, **Better security review skills**. It is not an AOSSIE-approved contribution.

## Why this research exists

AOSSIE M1 asks contributors to improve the `security-review` and `security-remediation` skills using evidence of real vulnerabilities, fewer false positives and measured improvements. Current AOSSIE work includes [PR #4](https://github.com/AOSSIE-Org/.skills/pull/4) (Solidity checklist/benchmark improvements) and [PR #5](https://github.com/AOSSIE-Org/.skills/pull/5) (evidence-backed exploitability gate). This research is intended as a complementary evaluation direction, not another checklist rewrite.

## Key external source and reproduction

[CVE-2025-46834](https://github.com/alchemyplatform/modular-account/security/advisories/GHSA-jhp7-7cq9-m4pv) is a source-level allowlist bypass involving the `executeUserOp` path. The upstream Foundry regression tests ran against pinned vulnerable and fixed snapshots in [GitHub Actions run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098). On the vulnerable snapshot, the wrapped single-call and batch tests fail their expected allowlist-rejection assertion and traces enter the inner execution paths. On the fixed snapshot, both pass 32 fuzz runs each. This is isolated regression-test reproduction on GitHub-hosted runners, not a live exploit or an AOSSIE skill accuracy result.

The [SmartBugs CVE Smart Contracts dataset](https://github.com/smartbugs/CVE-Smart-Contracts/tree/ed62986909d00f7260e38178fe9a6cd5064c9ef6) is pinned in the candidate register. Its CVE claims are candidate cases for adjudication, not automatic gold labels; the dataset maintainers state exploitability is not systematically verified.

## Research and evaluation documentation

- [Candidate case register](CASE_REGISTER.md)
- [Foundry reproduction results](REPRODUCTION_STATUS.md)
- [Non-blinded manual checklist sanity review](MANUAL_SKILL_SANITY_CHECK.md)
- [AI session disclosure](AI_SESSION_DISCLOSURE.md)
- [Benchmark protocol](BENCHMARK_PROTOCOL.md)
- [Blind evaluation protocol and integrity correction](BLIND_EVALUATION_PROTOCOL.md)
- [Reviewer run-record template](REVIEW_RUN_RECORD_TEMPLATE.md)
- [Maintainer coordination brief](FOLLOWUP_VERIFICATION_AND_COORDINATION.md)

## Blind evaluation starter kit

The currently valid reviewer attachment has case ID `M1-24001149169B5158` and was delivered separately from its coordinator key. It contains two source-only workspaces, review instructions and a 464-entry SHA-256 manifest. The local A/B assignment was generated using cryptographically secure randomness. Do not substitute the earlier public Actions artifacts: their A/B order was derived from the public run ID and was predictable.

For future CI-created packages, set a high-entropy repository Actions secret named `M1_BLIND_SEED` before running the packaging workflow. Use the included key-resolution helper locally with that secret and the workflow run ID. Never commit or publish the secret or coordinator key.

This is still a **pseudoblinded** case: the underlying source is public and may be recognized. Reviewers must disclose any recognition. One paired case is not enough to report precision, recall or F1.

## Status

- Research curation: completed.
- Paired Foundry regression reproduction: verified on pinned vulnerable and fixed snapshots.
- Locally randomized reviewer package: generated and checksum-validated.
- AOSSIE skill execution in its intended agent runtime: not completed.
- Two independent reviewer reports: outstanding.
- Independent adjudication: outstanding.
- Precision, recall or F1 for the AOSSIE skill: no result exists.
- AOSSIE issue, PR, Discord message or maintainer approval: none.

This branch is a personal research artifact, not an AOSSIE-approved contribution.
