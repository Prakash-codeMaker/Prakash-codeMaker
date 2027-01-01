# Start here in Codex — TeamPulse take-home

Use this file as the first message after opening this exact project folder in Codex.
The complete timed exercise is in [`FIRST_HOUR.md`](FIRST_HOUR.md).

## First prompt (inspect and plan only)

> I am completing a developer-relations take-home and want to learn the coding-agent workflow, not blindly accept generated code. Read `AGENTS.md`, `README.md`, `docs/FIRST_HOUR.md`, `package.json`, `server.js`, `src/tasks.js`, `public/app.js`, and the relevant tests. Do not edit any files yet.
>
> 1. Explain how the app starts, where tasks are stored, how add/complete works, and how tests run. Cite exact file paths and function names.
> 2. Tell me whether you found and followed `AGENTS.md`.
> 3. Identify the current task-list rendering and summary-count logic.
> 4. Run only the baseline verification command `npm run verify` after explaining what it will execute. Report the exact observed result.
> 5. Propose a minimal implementation plan for the team-filter request in `docs/FIRST_HOUR.md`. List the files you expect to change, acceptance criteria, edge cases, and tests. Explain how global summary totals will remain independent of the filtered list.
>
> Stop after the plan. Do not implement until I have reviewed and approved it. Do not claim manual browser checks that have not happened.

## After reviewing the plan

Use the implementation prompt in the **12–20 / 20–38** sections of `docs/FIRST_HOUR.md`. Keep the change small and dependency-free. Ask Codex to explain any design choice you do not understand. Review the diff yourself.

## Your verification record

After implementation:

1. Run `npm run verify` yourself and record the real output.
2. Follow every manual browser check in `docs/FIRST_HOUR.md`.
3. Inspect the diff and make sure no unrelated files, secrets, credentials or private data were included.
4. Complete `docs/CODEX_SESSION_NOTES.md` from your actual session. Never copy expected counts if your observed run differs.
5. Publish only after all evidence is complete and you have reviewed the staged file list.

## Install / launch references

- [Codex getting started](https://chatgpt.com/features/codex-get-started/)
- [Codex CLI quickstart](https://learn.chatgpt.com/docs/cli)
- [Codex permissions](https://learn.chatgpt.com/docs/permission-modes)

For the CLI on Windows, install Node.js 20+ first, then run `npm install -g @openai/codex` in PowerShell. Open this folder and run `codex`; sign in with ChatGPT when prompted. Desktop and IDE Codex surfaces are also supported.
