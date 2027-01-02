# Blind evaluation pilot — AOSSIE M1

Status: packaging and protocol only. The AOSSIE skill has **not** been executed in its intended agent runtime in this environment.

## What this pilot tests

One paired Solidity source case is packaged as two workspaces named `Version-A` and `Version-B`. One is the vulnerable parent snapshot and one is its fixed snapshot for CVE-2025-46834. The source commit IDs, advisory, tests, release notes and CVE labels are deliberately excluded from the review artifact. The workspaces receive synthetic local Git histories so the skill can use Git-based scoping without exposing the upstream commit IDs.

The package includes first-party `src/`, available `lib/` dependencies, Foundry configuration and a neutral scope note. Tests, docs, issue reports, advisory metadata, changelogs and upstream Git history are excluded. The reviewer is asked to review first-party Solidity code and inspect dependencies only as needed.

## Important blinding limitation

This is a **pseudoblinded pilot**, not cryptographically secure blinding. The source is public and may be recognizable from code structure. Do not give reviewers the research-branch URL or this protocol document before they submit their reports. Ask reviewers not to use web search or vulnerability databases. A reviewer who independently recognizes the code may still infer its identity; record that as a protocol deviation and do not call the result blinded.

The A/B mapping is randomized per packaging run and kept outside the downloaded review ZIP. The workflow does not upload the coordinator key as an artifact.

## Reviewer procedure

1. Use the exact AOSSIE `security-review` skill version and a supported agent runtime (for example, Claude Code with the skill loaded).
2. Use the exact prompt in `REVIEW_INSTRUCTIONS.md` verbatim for both workspaces.
3. Run Version-A and Version-B in separate fresh agent sessions. Do not carry chat history, memory, notes or findings from one run into the other.
4. Use the same model, settings, skill version, permissions and available tools for both runs. Disable network/web access.
5. Do not run remediation or edit source files. Save the report produced by the skill.
6. Preserve the complete shareable activity transcript for each run: prompt, tool calls, files inspected, commands, outputs, generated report and errors. Do not represent hidden model reasoning as a transcript.
7. Before opening the coordinator key, have two independent reviewers adjudicate the submitted reports against the pinned source evidence and record agreement or disagreement.
8. Only after reports and adjudications are frozen should the coordinator reveal the A/B mapping and compare detection, suppression, localization, path completeness, preconditions, impact and severity.

## What this pilot can and cannot establish

A correct finding on Version-A and suppression of that same finding on Version-B is a useful paired-case signal. It is not a reliable precision, recall or F1 estimate. One pair cannot establish broad vulnerability coverage or performance. Additional independently adjudicated vulnerable, fixed and safe cases are required before publishing aggregate metrics.

The upstream advisory classifies CVE-2025-46834 as Low. Reviewers should still assign severity independently from the source evidence; the advisory label is reference context for adjudication, not a substitute for reasoning.

## Package provenance and integrity

The packaging script pins the vulnerable parent and fixed commits, exports source-only workspaces, initializes clean synthetic Git repositories and writes SHA-256 checksums. The coordinator derives the A/B mapping from the workflow run ID after packaging. No source commit IDs or answer key are included in the review ZIP.

## Current blockers

- No compatible agent CLI or Claude Code installation is available in this execution environment.
- No independent human adjudicators have been recruited or completed reviews.
- Discord public coordination and GitHub–Gitcord linking remain necessary before approaching AOSSIE about upstream contribution.
- Do not claim an AOSSIE skill-runtime result, blinded benchmark score, maintainer approval or upstream contribution until each is independently verified.
