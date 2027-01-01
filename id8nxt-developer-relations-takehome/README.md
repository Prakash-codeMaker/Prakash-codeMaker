# TeamPulse — your first hour with a coding agent

**A practical 60-minute onboarding lab for developers who are new to coding agents.** Learners start with a small, working task board, use Codex to implement one bounded feature, then verify and explain the change themselves.

TeamPulse uses plain HTML, CSS, browser JavaScript and Node.js. It has no third-party runtime dependencies, API keys, external services or real user data.

## Run it in under ten minutes

**Prerequisites:** Node.js 20+ and a Codex surface you can use (desktop app, CLI or IDE extension). No `npm install` is needed.

```bash
node --version
npm run dev
```

Open <http://localhost:4173>. Add a fictional task, complete it and refresh the page. Tasks are stored in that browser's local storage. In another terminal, run:

```bash
npm run verify
```

The Node.js suite currently contains 20 tests, including team-filter unit coverage and an HTTP smoke check for the filter control. Run `npm run verify` for the full Node.js suite and JavaScript syntax checks. The optional Python companion has its own six-test baseline.

## What learners will be able to do

By the end, a learner can orient themselves in an unfamiliar repository, establish a baseline, make a bounded request, review an agent's plan, inspect a diff, run independent checks and explain what remains uncertain.

## The 60-minute lab

Start with [`docs/FIRST_HOUR.md`](docs/FIRST_HOUR.md). The feature request is to add a team filter for **All teams, Engineering, Design and Support**. The filter must change only the visible list; global summary cards must continue to describe all tasks. The task-count label must describe the visible list, and the empty state must distinguish an empty filtered view from an empty board.

This candidate branch is the completed take-home result, not an untouched starter: the team-filter feature is implemented here. It changes the visible task list while the Total, Open and Completed cards continue to summarize all saved tasks. The task-count label follows the visible list, and the board distinguishes an empty task collection from a team with no matching tasks. The learning loop is **understand → baseline → plan → implement → verify → explain**. The learner owns review and the final result.

## Four-week enterprise programme

[`PROGRAM.md`](PROGRAM.md) is the one-page rollout outline. It moves from a synthetic first change to approved real workflows, quality and safety practice, then an evidence-based scale decision. [`docs/PILOT_SCORECARD.csv`](docs/PILOT_SCORECARD.csv) defines the measures, formulas, sources, owners and guardrails; [`docs/PILOT_RESULTS_TEMPLATE.csv`](docs/PILOT_RESULTS_TEMPLATE.csv) is the blank cohort-level results capture sheet.

## Reviewer path

1. **Run:** `npm run dev`, open the app and try add/complete/refresh.
2. **Learn:** read [`docs/FIRST_HOUR.md`](docs/FIRST_HOUR.md) and inspect the Codex task prompt.
3. **Scale:** read [`PROGRAM.md`](PROGRAM.md) and the operational scorecard.
4. **Facilitate:** use [`docs/FACILITATOR_GUIDE.md`](docs/FACILITATOR_GUIDE.md).
5. **Verify the submission:** compare the actual session notes against [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md).

## Repository map

```text
.
├── AGENTS.md                  # Durable agent instructions and safety boundaries
├── PROGRAM.md                 # One-page, four-week enterprise programme
├── TAKEHOME_MAP.md            # Brief-to-evidence map for reviewers
├── SUBMISSION_CHECKLIST.md    # Final review and application response guidance
├── docs/
│   ├── CODEX_START_PROMPT.md # First message to start a guided Codex session
│   ├── FIRST_HOUR.md          # Learner-facing 60-minute tutorial
│   ├── FACILITATOR_GUIDE.md   # Cohort delivery and assessment guide
│   ├── PILOT_SCORECARD.csv    # Metric definitions, formulas, owners and guardrails
│   ├── PILOT_RESULTS_TEMPLATE.csv # Blank cohort-level results capture sheet
│   ├── CODEX_SESSION_NOTES.md # Blank evidence record; complete after real Codex use
│   ├── DESIGN_NOTES.md        # Product and teaching rationale
│   ├── SECOND_STACK_PYTHON.md # Optional second-stack exercise
│   ├── ALTERNATE_AGENT_GUIDE.md # Practice guidance only; not a Codex substitute
│   ├── TALK_ABSTRACT.md       # Optional conference-talk stretch
│   └── WALKTHROUGH_SCRIPT.md  # Optional 3–5 minute demo script
├── public/                    # Accessible, responsive browser UI
├── src/tasks.js               # Pure task operations and synthetic data
├── test/                      # Unit and HTTP smoke tests
├── python-companion/          # Optional standard-library Python lab
├── tools/publish.ps1           # Review-gated Windows publishing helper
└── package.json
```

## Safety and project boundaries

- Every person, team and task is fictional.
- Never add secrets, credentials, customer information or confidential employer/client code.
- The local server binds to `127.0.0.1`; this is a learning sample, not a production service.
- Treat agent output as a proposal. A human owns the code, tests, security decisions and submission.
- Do not claim a test, manual check, Codex session or video happened unless it actually happened.

## Codex references

This lab uses Codex's repository-first workflow: inspect the project, make a focused change, run checks and review the diff. `AGENTS.md` holds the durable project instructions. Start with default permission boundaries and approve commands deliberately.

- [Codex CLI quickstart](https://learn.chatgpt.com/docs/cli)
- [Codex best practices](https://learn.chatgpt.com/guides/best-practices)
- [Codex permissions](https://learn.chatgpt.com/docs/permission-modes)
- [GitHub Skills](https://github.com/skills)

## Optional extensions

The `python-companion/` directory and [`docs/SECOND_STACK_PYTHON.md`](docs/SECOND_STACK_PYTHON.md) provide a second-stack stretch. The conference abstract and walkthrough script are also optional. These extend the core; none replaces the required Codex exercise on TeamPulse.

## Before publishing

This branch contains the implemented team-filter feature and its recorded assistant-operated Codex session. Before publishing, review and understand the full diff, complete any additional applicant-specific checks, and open the public candidate link in a signed-out browser. Update [`docs/CODEX_SESSION_NOTES.md`](docs/CODEX_SESSION_NOTES.md) only with checks you actually performed. Make the own-work attestation only if it accurately reflects your contribution and complies with the hiring team’s rules. The publishing helper asks for an explicit `PUBLIC` confirmation before it creates a public GitHub repository.

On Windows PowerShell, from the project root, run:

```powershell
.\tools\publish.ps1
```

The helper requires Git, GitHub CLI and an authenticated `gh` session. Review the staged file list before confirming publication.

## License

MIT. TeamPulse is a fictional learning project that uses synthetic sample data.
