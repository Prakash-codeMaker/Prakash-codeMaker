# Codex session notes — TeamPulse team-filter take-home

> **Status: implementation and automated verification completed in an assistant-operated remote Codex session. Applicant review and hiring-portal submission remain incomplete.**

This record distinguishes actions performed by the assistant-operated Codex session from actions personally performed by the applicant. The applicant must review and understand the changes before making any own-work attestation.

## Session details

- Date: 1 January 2027 (Asia/Kolkata)
- Codex surface: Codex CLI, in a remote Vercel Sandbox
- Codex CLI version: 0.180.0
- Authentication: ChatGPT device-code sign-in; codex login status reported “Logged in using ChatGPT”.
- Runtime: Node.js v24.22.3
- Starting point: candidate TeamPulse starter, initialized as a Git baseline commit named baseline: ID8NXT TeamPulse starter.
- Execution note: an initial nested Codex sandbox attempt failed before command execution with a bwrap capability error. The successful run used the outer Vercel Sandbox as the isolation boundary and disabled the incompatible inner Codex sandbox. This was an assistant-operated session, not a session personally operated by the applicant.

## Task and implementation

The task was to add a non-destructive team filter for All teams, Engineering, Design and Support while keeping summary cards global, showing a visible-task count, distinguishing an empty board from a no-match filter state, and preserving add/complete and task persistence behavior.

Codex inspected the repository instructions, README, task module, browser app and tests. It proposed a minimal plan and implemented the feature.

Changed files:

- src/tasks.js: added pure filterTasks(tasks, team); returns a new array, preserves order and task object references, and returns no results for unsupported team values.
- public/index.html: added a labelled native team-filter select and a separate filtered-empty message.
- public/app.js: renders only matching tasks and visible counts while deriving Total/Open/Completed from the full collection. Filtering does not change saved tasks; add and complete continue to preserve the selected filter.
- public/styles.css: styles the filter controls and responsive layout.
- test/tasks.test.js: added tests for All teams, supported teams, empty input, no matches, unsupported teams, ordering and non-mutation.
- test/server.test.js: added an HTTP smoke assertion for the accessible filter label and options.
- README.md: updated to describe the completed implementation and current verification count.

A second Codex review turn corrected a README contradiction after independent review identified stale wording that still described the filter as intentionally absent. No confirmed application-code defect was identified in that review.

## Verification evidence

| Check | Command or action | Observed result | Personally performed by applicant? |
|---|---|---|---|
| Baseline | npm test before edits | 13 tests passed, 0 failed | No — assistant-operated |
| Final | npm run verify after edits | 20 Node.js tests passed, 0 failed; JavaScript syntax checks passed | No — assistant-operated |
| Diff hygiene | git diff --check | Passed, no whitespace errors | No — assistant-operated |
| Browser | Headless Chromium with Playwright 1.66.1 | Passed initial render; Engineering/Design/Support filters; visible counts; global metrics unaffected by filter | No — assistant-operated |
| Browser | Add and complete while filtered | Passed; selected filter remained active and global counts updated correctly | No — assistant-operated |
| Browser | Refresh persistence | Passed; task changes persisted across reload | No — assistant-operated |
| Browser | Empty states | Passed; filtered-empty and genuinely empty-board states displayed separately | No — assistant-operated |
| Browser | Keyboard | Passed ArrowDown navigation through the native select options | No — assistant-operated |
| Browser | Runtime errors | No page runtime errors observed | No — assistant-operated |
| Visual | Human visual inspection | Not performed by applicant; no claim made | No |
| Python companion | Optional six-test Python suite | Not run in the remote Codex workspace because the optional Python companion directory was not included in the minimal workspace transfer; no Python files were changed | No |
| Publication | Open public candidate link in a signed-out browser | Not performed; candidate result has not yet been published as a separate submission repo | No |
| Hiring portal | Final take-home submission | Not submitted | No |

The browser test also covered the following concrete states: initial metrics 5 total / 4 open / 1 completed; Engineering and Design each displayed 2 tasks; Support displayed 1; adding a Support task while filtering Engineering left the filter selected and produced 6 / 5 / 1 global metrics; completing one visible Engineering task left the filter selected and produced 6 / 4 / 2; reloading preserved all six tasks; a Design filter against an Engineering-only dataset showed the filtered-empty state; an empty saved task array showed the empty-board state.

## Reflection and remaining work

- Most useful contribution: a small pure filter operation and a clear separation between the complete task collection and the visible filtered list.
- Human review contribution: spotted and corrected stale README wording after implementation.
- Remaining applicant responsibility: review the complete diff, understand and accept the implementation, perform any additional visual checks desired, verify the public submission link, and make the own-work attestation only if it is accurate under the hiring team's rules.
- Remaining external work: publish this completed candidate result to a dedicated public repository or other approved public link, then complete the ID8NXT hiring portal submission. Neither action is recorded as complete here.
- Further improvement: add an automated browser test to the repository's normal test workflow and run the optional Python companion suite from the complete package.

## Evidence links

- Local candidate archive and final public repository link: pending.
- Public reference demo (separate reference implementation, not the Codex candidate result): https://id8nxt-teampulse-reference.onrender.com/
- Final commit SHA: pending publication.
- Walkthrough recording: not recorded.
