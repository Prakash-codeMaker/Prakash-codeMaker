# The first hour with a coding agent

**Audience:** a software developer who has never used a coding agent.  
**Required tool:** Codex (desktop app, CLI or IDE extension).  
**Outcome:** one small feature that the learner can explain and independently verify.  
**Timebox:** 60 minutes. Reduce scope if needed; never skip verification or reflection.

## Before the clock starts

1. Download or clone this repository and open the project root (the folder containing `package.json`) in a terminal.
2. Confirm Node.js 20+: `node --version`.
3. Choose one Codex surface:
   - **Desktop app or IDE extension:** open this project folder in Codex and sign in. See the [desktop getting-started guide](https://chatgpt.com/features/codex-get-started/).
   - **CLI:** in PowerShell, Terminal or your shell, install with `npm install -g @openai/codex`, move into the project folder and run `codex`. On first launch, choose the ChatGPT sign-in option. See the [Codex CLI quickstart](https://learn.chatgpt.com/docs/cli).
4. Keep the default permission boundaries. Approve individual commands deliberately; do not enable broad access just to complete this exercise. See [Codex permissions](https://learn.chatgpt.com/docs/permission-modes).
5. Use only this synthetic repository. Never paste secrets, access tokens, regulated data, customer records or confidential employer code into an agent.

If you already use Git, create a checkpoint before starting. If not, keep the original ZIP untouched so you can restore the starter. Do not commit, push or publish until the final review.

## 00–05 — Orient yourself before asking for code

Start the app:

```bash
npm run dev
```

Open <http://localhost:4173>. In Codex, ask:

> Read this repository without editing anything. Explain how the browser app starts, where task data and operations live, how browser persistence works, and how tests run. Point to the exact files that support each statement. Confirm whether you found and read `AGENTS.md`. Tell me what you cannot verify from reading alone.

Check the answer against `package.json`, `AGENTS.md`, `server.js`, `public/app.js`, `src/tasks.js` and `test/`. Do not accept a confident explanation without opening the cited files.

**Checkpoint:** you can name the app entry point, data model, persistence mechanism and verification command.

## 05–12 — Establish a baseline

In a second terminal, run:

```bash
npm run verify
```

The starter baseline is 13 Node.js tests plus syntax checks. Record the observed result; do not copy this expected count if your local run differs. In the browser, add a task, complete it and refresh. Confirm the task remains in the same browser profile.

Ask Codex:

> Based on the current code, identify two edge cases in the task flow. Do not edit files. For each one, cite the relevant file and explain how I could reproduce it or rule it out.

**Checkpoint:** the baseline passes before the feature request, and you know the current behaviour.

## 12–20 — Understand and plan the request

**Product request:**

> Add a team filter to the TeamPulse board with All teams, Engineering, Design and Support. Filtering must change only which tasks are visible. It must not delete, reorder or mutate saved tasks. The Total, Open and Completed summary cards must continue to describe every task. The task-count label must show the number currently visible. If the selected team has no tasks, show a helpful filtered-empty message; if the board itself has no tasks, show the normal empty-board message.

Ask Codex to plan, not implement:

> Inspect the current UI, task model and tests. Propose the smallest implementation for this request. List the files you would change, the state you would add, the acceptance criteria, edge cases and at least six checks. Preserve the dependency-free architecture. Do not edit files yet. Explicitly describe how global summary values remain independent of the selected filter.

Review the plan. Push back if it introduces a library, changes persistence, rewrites unrelated UI, or calculates global totals from the filtered list.

**Checkpoint:** you approve a small plan and can explain what must remain unchanged.

## 20–38 — Implement one bounded change

Give Codex the approved task:

> Implement the approved team-filter plan. Add a pure exported `filterTasks(tasks, team)` operation in `src/tasks.js`: `All teams` returns a new array containing every task, a supported team returns a new array containing only matching tasks in their original order, and an unknown team returns an empty array. Use an accessible, labelled native select with All teams, Engineering, Design and Support. Keep the source task array and task objects unchanged; derive a visible list from them. Keep Total, Open and Completed global; make the task-count label reflect the visible list. Distinguish “no tasks exist” from “no tasks match this team”. Filtering must not be saved as a destructive task update or erase hidden tasks. Keep the selected filter stable while rendering and after add/complete actions. Add unit tests for All teams, each supported team, empty input, a team with no matches, an unknown value, original ordering and input non-mutation. Preserve the dependency-free stack and unrelated behaviour. List every changed file and why it changed.

If the agent proposes a broad rewrite, ask it to return to the smallest implementation. If it changes files beyond the agreed scope, review each one rather than accepting the batch.

**Checkpoint:** the filter works and every acceptance criterion is covered by tests or an explicit manual check.

## 38–50 — Verify; do not outsource responsibility

Run the checks yourself:

```bash
npm run verify
```

Manually verify in the browser:

- All teams shows every task in the original order.
- Engineering, Design and Support show only their matching tasks.
- The task-count label reflects visible tasks, not total tasks.
- The three summary cards remain global when a filter is active.
- A team with no matches gets the filtered-empty message; an empty board gets the empty-board message.
- Add and complete still work; switching filters does not erase hidden tasks.
- Refresh preserves tasks; the selected filter may reset to All teams because filter persistence is not required.
- The filter is operable by keyboard and has an accessible label.

Then ask Codex:

> Review only the current diff for correctness, regressions, accessibility and missing tests. Do not edit files. Give each finding a severity, file and line reference. Separate confirmed defects from suggestions. Do not claim a manual browser check was performed. If there are no confirmed defects, say so.

Inspect every finding yourself. Fix only issues you understand, then rerun the relevant checks.

**Checkpoint:** you personally ran the tests and observed the UI.

## 50–56 — Make the hand-off trustworthy

Ask:

> Update the README only where it is now inaccurate. Explain the team-filter behaviour and give a reviewer the exact commands and checks. Do not claim anything that is not implemented or tested. Show the documentation diff separately from the code diff.

Inspect the final diff and run `git diff --check` if Git is available. Check for secrets, local paths, generated files and accidental employer/client material before publication.

**Checkpoint:** the docs match the code and the staged files are safe to share.

## 56–60 — Explain the work

Without asking Codex to write the answers, explain:

1. What user problem does the filter solve?
2. Which files changed, and why were those the minimum necessary?
3. How is the visible list derived without mutating source data?
4. Why do summary cards use the full collection?
5. Which automated tests and manual checks did you personally run?
6. What did you challenge, correct or reject, and what remains unverified?

**Definition of done:** the app runs; the filter supports all four choices; task order and source data are preserved; visible count and empty states are clear; global totals remain correct; tests pass; the diff is understandable; and the learner can explain the result. A generated change the learner cannot explain is not a successful first hour.

## Reusable prompt pattern

A useful request includes four elements:

- **Goal:** observable user outcome.
- **Context:** relevant files and current behaviour.
- **Constraints:** what must not change, including data and permission boundaries.
- **Done when:** automated tests, manual checks and review criteria.

For ambiguous or multi-file tasks, ask for a plan before implementation. For small tasks, a focused prompt may be enough, but still inspect the diff. The human remains accountable for what is merged.

## Troubleshooting

- **`node` or `npm` is not recognised:** install Node.js 20+, open a new terminal and retry `node --version` and `npm --version`.
- **Port 4173 is busy:** PowerShell: `$env:PORT=4174; npm run dev`; macOS/Linux: `PORT=4174 npm run dev`.
- **The app shows old data:** clear the `teampulse.tasks.v1` key in the current browser's local storage and refresh. This resets only the local demo.
- **A test fails:** inspect the first failed assertion, reproduce it and read the relevant function before asking the agent to fix it.
- **Codex suggests too much:** ask it to restate the minimal plan and list what it will leave untouched.
- **The agent cannot see project files:** confirm Codex opened the project root rather than its parent directory or a single file.

## Optional second-stack follow-on

After finishing the JavaScript lab, use [`SECOND_STACK_PYTHON.md`](SECOND_STACK_PYTHON.md) and `python-companion/` to repeat the same goal/context/constraints/done loop in Python. This is an optional stretch, not part of the required 60-minute core.
