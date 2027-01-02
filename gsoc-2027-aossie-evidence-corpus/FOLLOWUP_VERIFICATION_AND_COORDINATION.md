# Follow-up verification and maintainer coordination

Date: 2027-01-02 (Asia/Kolkata)  
Status: research note and draft only; no message has been sent to AOSSIE maintainers.

## 1. Current upstream location and rules

AOSSIE's 2027 M1 idea now points to the security skills in [AOSSIE-Org/.skills](https://github.com/AOSSIE-Org/.skills), under `plugins/contributor/skills/`. The latest repository move was recorded in commit [6bd0a29](https://github.com/AOSSIE-Org/.skills/commit/6bd0a29ee68ced7e1ea8c44b8fcaa30849ed6049).

AOSSIE's [contribution rules](https://github.com/AOSSIE-Org/Info/blob/main/CONTRIBUTING.md) say Discord is the official channel, contributors should link GitHub through Gitcord, public project discussion is preferred, larger changes should be discussed before a PR, and candidates must not privately DM GSoC mentors.

## 2. Competing work checked before proposing anything

- [PR #4](https://github.com/AOSSIE-Org/.skills/pull/4) is already adding Solidity checklist coverage and reports its own 5-vulnerability / 3-safe-pattern benchmark.
- [PR #5](https://github.com/AOSSIE-Org/.skills/pull/5), opened 2027-01-02, adds an evidence-backed exploitability gate and explicitly says the repository has no known-vulnerability benchmark corpus; it identifies broader corpus-based evaluation as useful follow-up work.
- [Issue #6](https://github.com/AOSSIE-Org/.skills/issues/6), opened 2027-01-02, reports gaps around untracked files, the native ETH `.transfer()` rule, Node.js/Express coverage and unsafe downcasts.

The strongest non-duplicative direction appears to be **evaluation evidence for the existing skill**, not another broad checklist rewrite. The maintainer should decide whether to test PR #5 with an external-CVE paired case, contribute tests to that work, or redirect to a different confirmed gap.

## 3. Reproduction evidence independently rechecked

[GitHub Actions run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098) completed successfully on 2027-01-02. Its two matrix jobs both completed successfully:

| Snapshot | Test result | Interpretation |
|---|---|---|
| Vulnerable parent `fb3816fa964b4f8f1ce86ad5393b088e06229834` | The single-call and batch-call Foundry tests fail at `next call did not revert as expected`; traces enter the wrapped inner execution path. | Expected regression failure: allowlist validation did not reject the wrapped operation. The CI wrapper checks for this expected failure and the trace markers. |
| Fixed commit `5e6f540d249afcaeaf76ab95517d0359fde883b0` | Both tests pass 32 fuzz runs each. | The fix passes the exercised upstream regression tests. |

The [vulnerable logs artifact](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098/artifacts/18457334970) and [fixed logs artifact](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098/artifacts/18458245917) were downloaded and inspected. The workflow's success does **not** mean the vulnerable tests passed; the workflow passes because those failures are the expected result on the vulnerable source.

This is an isolated Foundry/EVM regression reproduction on GitHub-hosted Ubuntu runners, not a live exploit, deployed-account test, full security audit or independent AOSSIE-skill accuracy result. The vulnerable tests stop at the first counterexample (Foundry reports `runs: 0`); do not claim 32 fuzz iterations on the vulnerable snapshot. The fixed tests report 32 runs each.

## 4. Limitations

- The AOSSIE security-review skill has not been run in its intended agent runtime (for example, Claude Code with the published skill loaded).
- The manual GPT-6 checklist application is non-blinded because the CVE and fix were known in advance.
- No independent skill-runtime review reports or source adjudications have been received.
- One paired CVE case is not enough to report meaningful precision, recall or F1.
- This chat's local container could not resolve `github.com` during the initial clone attempt, and Foundry is not installed here; the reproduction evidence comes from the verified GitHub-hosted run.
- The current `AI_SESSION_DISCLOSURE.md` is an activity summary, not a verbatim raw transcript. A shareable transcript can list prompts, tools, commands and outputs; hidden model reasoning should not be represented as a transcript.

## 5. Discord message draft for AOSSIE maintainers

This should be posted only after joining the official server, linking GitHub through Gitcord, and choosing the M1 project channel. It has not been sent.

> Hi AOSSIE folks — I’m preparing for M1 and checked the current `.skills` work first so I don’t duplicate it. I saw PR #4’s Solidity benchmark and PR #5’s evidence-backed review gate.
>
> I have a small source-pinned paired case using the upstream wrapped-UserOperation single-call and batch regression tests. On the vulnerable commit, both tests reach the wrapped inner execution path and fail the expected allowlist-rejection assertion; on the fixed commit, both pass 32 fuzz runs. This is Foundry regression evidence only — not an AOSSIE skill-runtime run or an accuracy claim.
>
> Would it be useful to use this as one external positive/fixed-version case to evaluate the evidence gate in PR #5, or would you prefer I help test/review that PR instead? I haven’t opened an upstream issue or PR and will follow the project’s direction.

## 6. Blind package integrity correction

The earlier public packaging workflow used the public GitHub Actions run ID to derive the A/B order. That made the mapping predictable to anyone who inspected the public workflow and run ID. That earlier public artifact must **not** be distributed as a blinded package. It is retained only as development history.

A replacement reviewer package was generated locally using cryptographically secure randomness and a new case ID:

- Case ID: `M1-24001149169B5158`.
- Reviewer archive: `aossie-m1-reviewer-pack-randomized.zip` (delivered separately in chat).
- Private coordinator file: `aossie-m1-coordinator-key-randomized.txt` (delivered separately; do not share with reviewers).
- 1,095 ZIP entries including the two workspaces, synthetic local Git histories, review instructions and checksum manifest.
- 464 file checksums were recomputed and verified.
- No CVE identifier, advisory identifier or upstream vulnerable/fixed commit SHA was found in reviewer-visible text files.

The package is still only pseudoblinded because the source is public and may be recognized by a reviewer. Use the randomized local package only; do not use earlier GitHub Actions artifacts for blind review.

For future CI runs, the preparation workflow now requires the high-entropy repository secret `M1_BLIND_SEED`. The value is included only in the separate private coordinator file. Add it in the repository's Settings → Secrets and variables → Actions before using future CI artifacts. Resolve a specific future run's A/B mapping locally with `scripts/resolve-blind-key.py <run-id>` while that secret is set in the local environment. Never commit or post the secret or the resolved mapping.

## 7. Reviewer recruitment

A public recruitment issue is being used on the personal research repository to seek two independent Solidity security reviewers. Volunteers should state their available coding-agent runtime and agree to run each version in a fresh session with identical settings, then provide the generated report and shareable activity record. The A/B mapping and CVE identity must not be disclosed before both reports are frozen.

This is a request for independent evaluation, not a claim that reviewers have already volunteered or completed work.

The public recruitment call is now open in [Prakash-codeMaker/llm-safety-evaluator issue #155](https://github.com/Prakash-codeMaker/llm-safety-evaluator/issues/155). It asks for two independent skill-runtime reviewers and does not disclose the case identity or A/B mapping. No volunteers or reports have been received yet.

## 8. Source links

- [AOSSIE GSoC 2027 M1 idea](https://github.com/AOSSIE-Org/Info/blob/main/Programs/GoogleSummerOfCode/2027/Ideas.md)
- [AOSSIE contribution rules](https://github.com/AOSSIE-Org/Info/blob/main/CONTRIBUTING.md)
- [Current security-review skill](https://github.com/AOSSIE-Org/.skills/blob/main/plugins/contributor/skills/security-review/SKILL.md)
- [Current security-remediation skill](https://github.com/AOSSIE-Org/.skills/blob/main/plugins/contributor/skills/security-remediation/SKILL.md)
- [Alchemy security advisory](https://github.com/alchemyplatform/modular-account/security/advisories/GHSA-jhp7-7cq9-m4pv)
- [NVD record](https://nvd.nist.gov/vuln/detail/CVE-2025-46834)
