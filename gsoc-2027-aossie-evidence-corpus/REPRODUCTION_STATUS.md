# CVE-2025-46834 reproduction status

## Result: reproduced with upstream Foundry regression tests

GitHub Actions run: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056

Run conclusion: **success**. Both jobs completed and the raw Foundry logs were uploaded.

| Snapshot | Wrapped single-call test | Wrapped batch-call test |
|---|---|---|
| Vulnerable parent `fb3816fa964b4f8f1ce86ad5393b088e06229834` | Fails as expected: allowlist prevalidation did not revert; trace shows `executeUserOp` followed by a successful `UserOperationEvent` | Fails as expected: allowlist prevalidation did not revert; trace reaches `Counter.setNumber` before a separate invalid selector reverts |
| Fixed commit `5e6f540d249afcaeaf76ab95517d0359fde883b0` | Passes, 32 fuzz runs | Passes, 32 fuzz runs |

For the vulnerable checkout, the runner transplants only the two regression-test files from the fixed commit:

- `test/modules/AllowlistModule.t.sol`
- `test/utils/AccountTestBase.sol`

It does **not** transplant patched production Solidity source. The same upstream wrapped-UserOperation tests are run against the vulnerable production snapshot and then the fixed snapshot.

## Key evidence in the vulnerable single-call trace

- `AllowlistModule.preUserOpValidationHook(...)` returned `0` rather than the expected allowlist rejection.
- The account proceeded through `ModularAccount.executeUserOp`.
- The inner `ModularAccount.execute(...)` call reached `Counter.number()`.
- The EntryPoint emitted `UserOperationEvent(... success: true ...)`.
- The upstream test then failed with `next call did not revert as expected`.

This is direct local evidence that a wrapped single UserOperation can pass the prevalidation hook and execute a call that the test's allowlist model expected to reject. The batch regression test also reaches the inner batch path; its sampled second selector is invalid, so the overall UserOperation later reverts for that separate reason.

## Build and runtime

- GitHub-hosted Ubuntu runner.
- Foundry nightly, matching the upstream CI setup.
- Solidity 0.8.26.
- 162 Solidity files compiled; compiler run successful.
- Upstream `forge install` and `pnpm install` completed.
- Vulnerable fuzz tests fail on the first counterexample (Foundry reports runs: 0 after the first failing seed). Do not describe this as 32 failing fuzz runs.
- Fixed fuzz tests each pass 32 iterations.

## Raw evidence

- Vulnerable job logs and traces: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056
- [Vulnerable logs artifact](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056/artifacts/18458040437)
- [Fixed logs artifact](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056/artifacts/18457423222)

## Limits

This is a local Foundry reproduction against pinned source commits, not a live exploit, a deployed-account test, or a complete security audit. It proves the behavior covered by these upstream regression tests and fixtures, not all possible exploitation scenarios. Independent human review is still needed before proposing anything upstream.

No AOSSIE issue, PR, Discord message or maintainer approval has been created or claimed.
