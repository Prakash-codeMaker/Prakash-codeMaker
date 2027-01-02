# Blind evaluation pilot — AOSSIE M1

Status: the reviewer ZIP and private coordinator key for case `M1-24001149169B5158` were regenerated locally with a cryptographically secure random A/B assignment. No AOSSIE skill-runtime report or human review has yet been completed.

## What this pilot tests

One paired Solidity source case is packaged as two workspaces named `Version-A` and `Version-B`. One is the vulnerable parent snapshot and one is its fixed snapshot for CVE-2025-46834. The source commit IDs, advisory, tests, release notes and CVE labels are excluded from the reviewer ZIP. The workspaces receive synthetic local Git histories so Git-based scoping is possible without exposing upstream commit IDs.

The package includes first-party `src/`, relevant Solidity dependencies, Foundry configuration and a neutral scope note. Tests, issue reports, advisory metadata, release notes and upstream Git history are excluded.

## Blinding limitations and handling

This is **pseudoblinded**, not cryptographically secure blinding: the source is public and may be recognizable from code structure. Reviewers must not use web search, vulnerability databases or public commit history, and must disclose if they recognize or suspect the source.

**Important correction:** an earlier public GitHub Actions packaging run derived the A/B order from its public run ID. That assignment was therefore predictable and is not a valid secret answer key. Do not distribute either of the earlier Actions artifacts as the blinded package. Use only the separately delivered local ZIP with case ID `M1-24001149169B5158` and its separate coordinator key. The local package's assignment was generated with cryptographically secure randomness and is not derived from the public run ID.

For future CI packages, the workflow now requires a high-entropy `M1_BLIND_SEED` repository secret. The key-resolution helper uses that secret and the run ID to reproduce the mapping. Do not publish the secret or coordinator output.

## Reviewer procedure

1. Use the exact AOSSIE `security-review` skill version and a supported agent runtime, with the skill actually loaded.
2. Use the exact prompt in `REVIEW_INSTRUCTIONS.md` verbatim for both workspaces.
3. Run Version-A and Version-B in separate fresh agent sessions. Do not carry chat history, memory, notes or findings from one run into the other.
4. Use the same model, settings, skill version, permissions and available tools for both runs. Disable network/web access.
5. Do not run remediation or edit source files. Save the report produced by the skill.
6. Preserve the complete shareable activity transcript: prompt, tool calls, files inspected, commands, outputs, generated report and errors. Do not represent hidden model reasoning as a transcript.
7. Have two reviewers execute the pair independently. Freeze both reports and their transcripts before revealing the coordinator key.
8. After the reports are frozen, use independent source adjudication to assess the detection, suppression, localization, path completeness, preconditions, impact and severity.

## What this pilot can and cannot establish

A correct finding on the vulnerable snapshot and suppression of that same finding on the fixed snapshot is a useful paired-case signal. One pair cannot establish broad vulnerability coverage or reliable precision, recall or F1. More independently adjudicated vulnerable, fixed and safe cases are required before publishing aggregate metrics.

The upstream advisory classifies CVE-2025-46834 as Low. Reviewers should still assign severity independently from source evidence; the advisory label is reference context for adjudication, not a substitute for reasoning.

## Package provenance and integrity

The reviewer ZIP contains a SHA-256 manifest for 464 source/configuration files. It was checked for the CVE identifier, advisory identifier and upstream snapshot commit IDs before delivery. The coordinator key is a separate local file and must never be placed in the reviewer ZIP or a public repository.

## Current blockers

- No compatible AOSSIE agent runtime was available in the current environment, so no skill-runtime execution is claimed.
- Two independent reviewer reports have not yet been received.
- Independent human adjudication has not been completed.
- Future Actions-based randomization requires the coordinator to configure the `M1_BLIND_SEED` repository secret.
- AOSSIE public Discord coordination and GitHub–Gitcord linking remain necessary before proposing upstream work.
