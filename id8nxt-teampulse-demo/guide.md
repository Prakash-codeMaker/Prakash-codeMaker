# The first hour with a coding agent

**Audience:** engineers who have not used a coding agent before.  
**Duration:** 60 minutes.  
**Outcome:** one small working change that the participant can explain, review and verify.

## Session plan

| Time | Activity | Evidence of learning |
|---|---|---|
| 00–05 | Orient: inspect folders, entry points, data model and test command. | Participant can describe where the feature lives. |
| 05–12 | Baseline: run tests and manually try the existing task board. | Baseline test result and known behaviour recorded. |
| 12–20 | Plan: ask the agent for the smallest team-filter implementation. Challenge scope, edge cases and acceptance criteria before approving edits. | Agreed plan; no premature code changes. |
| 20–38 | Implement: add All teams, Engineering, Design and Support filters. Filtering changes only visible rows. | Working filter; original task collection remains unchanged. |
| 38–48 | Verify: run tests, inspect diffs and manually test each filter, global counts, empty state, task add/complete and refresh. | Test output and review notes. |
| 48–60 | Explain: participant explains the change, what the agent got wrong, which tests were run and what remains unverified. | Short written reflection. |

## Acceptance criteria

1. All teams shows every task.
2. Each named team shows only tasks owned by that team.
3. Filtering never mutates or persists a filtered copy of the task data.
4. Summary cards remain global and do not change when the filter changes.
5. Empty-state copy distinguishes no matching tasks from an empty board.
6. Task creation, completion and browser persistence still work.
7. Keyboard users can activate every filter and completion control.
8. Automated tests cover all teams, no matches, unknown team values and the global summary invariant.

## Four-week enterprise rollout

### Week 1 — Safe first change
Run cohorts of 6–12 developers through the first-hour lab. Establish baseline time-to-change, test pass rate and confidence. Target: at least 80% of participants complete and explain one verified change.

### Week 2 — Real workflows
Select low-risk, team-owned backlog work in approved repositories. Require a named human reviewer, normal CI and a short record of agent suggestions accepted or rejected.

### Week 3 — Quality and safety
Teach data classification, secrets handling, permissions, dependency review, prompt-injection awareness and rollback. Run a tabletop exercise with synthetic data. No production credentials or unapproved client code in prompts.

### Week 4 — Evidence and scale
Compare matched tasks with the baseline; interview maintainers; publish sanitised lessons; nominate champions. Follow up on continued usage at day 30.

## Scorecard

| Measure | Definition | Suggested success signal |
|---|---|---|
| Activation | Participants completing the first verified change / starters | ≥80% |
| Accepted-change rate | Agent-assisted changes accepted after review / submitted | Establish baseline; improve without lowering quality |
| CI pass rate | Changes passing required checks first time | No regression against baseline |
| Review rework | Material changes requested by reviewer | Downward trend |
| Time to review | Median elapsed time from PR open to first human review | No increase; preferably lower |
| Security incidents | Secret/data exposure or policy violation | Zero |
| Confidence | Participant self-rating before and after | Improvement with sample size reported |
| Day-30 use | Participants using approved workflows after 30 days | ≥60% target |

Report sample sizes, task mix and confidence intervals where meaningful. Attendance, prompt volume and generated lines of code are not evidence of impact.

## Facilitator guardrails

- Use synthetic examples and approved repositories only.
- Do not paste secrets, customer information or confidential employer material into an agent.
- Inspect every diff; do not merge based solely on an agent's statement that tests passed.
- Run the test command independently and retain normal CI and code review.
- Make uncertainty and unverified behaviour explicit.
- Keep the exercise small enough that the learner can explain the entire change.
