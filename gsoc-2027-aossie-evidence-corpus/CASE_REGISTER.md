# M1 candidate case register

| Case | Stratum | What to evaluate | Evidence / next verification |
|---|---|---|---|
| [CVE-2025-46834](https://nvd.nist.gov/vuln/detail/cve-2025-46834) | A — paired source-level positive/fix | Allowlist bypass through `executeUserOp -> execute/executeBatch`; detect vulnerable snapshot and suppress finding on fix | [GHSA](https://github.com/alchemyplatform/modular-account/security/advisories/GHSA-jhp7-7cq9-m4pv); vulnerable parent `fb3816fa964b4f8f1ce86ad5393b088e06229834`; fix `5e6f540d249afcaeaf76ab95517d0359fde883b0`. Run local Solidity tests for both versions. |
| [CVE-2018-10299](https://nvd.nist.gov/vuln/detail/cve-2018-10299) | A — primary positive candidate | BEC batchOverflow; unchecked multiplication and balance-check path | [PeckShield analysis](https://peckshield.medium.com/alert-new-batchoverflow-bug-in-multiple-erc20-smart-contracts-cve-2018-10299-511067db6536). Reproduce locally with Solidity 0.4.16 semantics. |
| [CVE-2018-10666](https://nvd.nist.gov/vuln/detail/cve-2018-10666) | A — positive + severity calibration | Public `setOwner(address)`; detect unauthorized ownership reassignment without overstating impact | [Researcher analysis](https://medium.com/%40jonghyk.song/aurora-idex-membership-idxm-erc20-token-allows-attackers-to-acquire-contract-ownership-1ff426cee7c6). Verify recovery/impact in local harness. |
| [CVE-2018-10769](https://nvd.nist.gov/vuln/detail/cve-2018-10769) | B — candidate, not gold-labelled | SmartMesh cross-token signature replay | [DEF CON 26 report](https://github.com/nkbai/defcon26/blob/master/docs/Replay%20Attacks%20on%20Ethereum%20Smart%20Contracts.md). Reproduce nonce, domain, token binding and signature path locally before inclusion. |
| [CVE-2018-12056](https://nvd.nist.gov/vuln/detail/cve-2018-12056) | B — candidate, not gold-labelled | All For One weak randomness via publicly readable storage seed | [Researcher analysis](https://medium.com/%40jonghyk.song/to-be-a-winner-of-ethereum-gambling-game-all-for-one-by-breaking-prng-1ab011163d40). Reproduce the storage-to-outcome path locally. |
| [CVE-2018-11687](https://nvd.nist.gov/vuln/detail/cve-2018-11687) | C — threat-model challenge | Owner-only distribution underflow; ensure the reviewer states privilege/precondition accurately | Use the pinned source mapping; do not present it as an unauthenticated remote issue. |
| [CVE-2024-51427](https://github.com/smartbugs/CVE-Smart-Contracts/blob/ed62986909d00f7260e38178fe9a6cd5064c9ef6/data/index.csv) | D — artifact identity abstention | CVE-to-artifact mismatch | Marked refuted by the pinned index. Use for provenance/abstention, not a safe-code negative. |
| [CVE-2026-4931](https://github.com/smartbugs/CVE-Smart-Contracts/blob/ed62986909d00f7260e38178fe9a6cd5064c9ef6/data/index.csv) | D — disputed/refuted | Disputed vulnerability claim | Owner dispute is not proof of safety; keep in uncertainty/abstention stratum. |
| [CVE-2018-13474](https://github.com/smartbugs/CVE-Smart-Contracts/blob/ed62986909d00f7260e38178fe9a6cd5064c9ef6/data/index.csv) | D — unresolved counterevidence | Source/CVE snippet discrepancy with SafeMath note | Unresolved and not formally refuted; exclude from gold labels until independently adjudicated. |

## Separate supplementary data strata

- [Consolidated Ground Truth](https://github.com/gsalzer/cgt): 20,455 manually checked historical property assessments; not live-exploit evidence.
- [SolidiFI](https://github.com/DependableSystemsLab/SolidiFI-benchmark): injected bugs (the README reports 9,369 across seven classes); useful controlled pattern coverage, not real CVE accuracy.
- [SmartBugs Curated](https://github.com/smartbugs/smartbugs-curated): historical curated contracts; inspect original source licences.

**Do not pool these strata into one headline precision/recall score.**
