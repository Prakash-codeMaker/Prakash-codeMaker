# CVE-2025-46834 reproduction status

## Reproduction plan

Use Alchemy's own Foundry test suite at two pinned commits:

- Vulnerable source: `fb3816fa964b4f8f1ce86ad5393b088e06229834`
- Patched source: `5e6f540d249afcaeaf76ab95517d0359fde883b0`

For the vulnerable checkout, the differential runner transplants only two regression-test files from the patched commit:

- `test/modules/AllowlistModule.t.sol`
- `test/utils/AccountTestBase.sol`

It does **not** transplant patched production source. This makes the same wrapped-UserOperation single and batch fuzz tests run against the pre-fix implementation and the fixed implementation.

## Expected differential

- Vulnerable snapshot: the new wrapped-UserOperation regression tests should fail.
- Fixed snapshot: the same tests should pass.

Each mode runs 32 fuzz iterations per target test. The workflow uploads raw Foundry logs and a summary.

## Environment limitations

This conversation's execution container does not have Foundry/solc installed and cannot resolve github.com for a direct clone. The local EVM test was therefore not run in this container. A GitHub Actions workflow is configured to perform the real upstream build and execution on a clean hosted runner. Until that workflow finishes and its artifacts are inspected, reproduction status remains **PENDING**, not reproduced.

## Scope and safety

- No live contracts, wallets, mainnet or testnet are touched.
- The workflow uses no secrets and has read-only repository permissions.
- It clones pinned upstream commits and uses the upstream project's documented CI dependency setup.
