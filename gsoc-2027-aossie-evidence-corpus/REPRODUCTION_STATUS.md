# CVE-2025-46834 reproduction status

## Result: reproduced; differential runner verified

Latest verified GitHub Actions run (#5): https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098

Run conclusion: **success**. Both vulnerable and fixed matrix jobs completed successfully, and both produced uploaded Foundry logs.

| Snapshot | Wrapped single-call test | Wrapped batch-call test |
|---|---|---|
| Vulnerable parent `fb3816fa964b4f8f1ce86ad5393b088e06229834` | Expected regression failure: `next call did not revert as expected`; trace reaches `executeUserOp -> execute` and a Counter method | Expected regression failure: same missing allowlist rejection; trace reaches `executeUserOp -> executeBatch` and `Counter.setNumber` |
| Fixed commit `5e6f540d249afcaeaf76ab95517d0359fde883b0` | Passes, 32 fuzz runs | Passes, 32 fuzz runs |

For the vulnerable checkout, the runner transplants only the two regression-test files from the fixed commit:

- `test/modules/AllowlistModule.t.sol`
- `test/utils/AccountTestBase.sol`

It does **not** transplant patched production Solidity source. The same upstream wrapped-UserOperation regression tests run against the vulnerable production snapshot and the fixed snapshot.

## Interpretation

The important security signal is not whether every random inner call succeeds. It is that, in the vulnerable snapshot, `preUserOpValidationHook` fails to reject the wrapped operation and execution proceeds into `executeUserOp` and the inner `execute` or `executeBatch` path. The upstream regression test expects rejection and fails with `next call did not revert as expected`. The fixed snapshot enforces the expected allowlist behavior and passes.

The latest runner asserts the expected test failure plus those inner-execution trace markers. This avoids false failures from over-specific assumptions about an arbitrary fuzz-generated selector.

## Build and runtime

- GitHub-hosted Ubuntu runner.
- Foundry nightly, following the upstream CI setup.
- Solidity 0.8.26.
- 162 Solidity files compiled; compiler run successful.
- Upstream `forge install` and `pnpm install` completed.
- The vulnerable regression tests fail on the first counterexample (Foundry reports runs: 0 after the first failing seed). Do not describe this as 32 failing fuzz iterations.
- The fixed single and batch tests each pass 32 fuzz iterations.

## Raw evidence

- [Latest verified workflow run #5](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53278495098)
- [Initial differential run #1](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056)
- [Initial vulnerable logs artifact](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056/artifacts/18458040437)
- [Initial fixed logs artifact](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/53277809056/artifacts/18457423222)

## Workflow hardening history

Runs #2–#4 exposed overly strict assertions in the research wrapper (for example, assuming an invalid-selector revert or a successful UserOperation event in every fuzz trace). The underlying upstream regression tests still showed the vulnerable behavior and fixed behavior. The wrapper was corrected to assert only the stable security-relevant markers: missing expected allowlist rejection, wrapped UserOperation execution, and the inner single/batch call. Run #5 verifies the corrected wrapper end-to-end.

## Limits

This is a local Foundry reproduction against pinned source commits, not a live exploit, a deployed-account test, or a complete security audit. It demonstrates the behavior exercised by the upstream regression tests, not all possible exploitation scenarios. It does not yet measure AOSSIE skill precision/recall. A separate AOSSIE skill execution, blinded corpus evaluation and independent human adjudication remain outstanding.

No AOSSIE issue, PR, Discord message or maintainer approval has been created or claimed.
