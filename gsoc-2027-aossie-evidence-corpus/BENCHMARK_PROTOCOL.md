# M1 benchmark protocol

1. **Freeze:** pin the AOSSIE `.skills` commit, corpus commit, model/agent runtime, prompt/configuration and exact commands.
2. **Adjudicate first:** two independent human reviewers decide vulnerable / not vulnerable / unresolved, function and statement localization, attacker capability, preconditions, impact, counterevidence and severity. Resolve disagreement or keep unresolved.
3. **Blind:** during the skill run, hide the CVE name, published description, ground-truth label and fix commit.
4. **Pair:** run vulnerable and fixed snapshots in the same local environment. Start with CVE-2025-46834. Do not interact with deployed contracts, wallets or mainnet.
5. **Measure:** calculate precision/recall only on adjudicated cases. Also measure function-localization accuracy, exploit-path evidence completeness, privilege/precondition accuracy, severity calibration, false-positive suppression on fixed versions and abstention on disputed cases.
6. **Separate strata:** CVEs, injected bugs, historical manually assessed contracts, paired fixed versions and disputed/refuted mappings must remain separate.
7. **Record limitations:** include unrun cases, failed builds, skipped checks, reviewer disagreements and the full AI session transcript required by AOSSIE.

No skill execution or independent accuracy result has yet been produced by this research package.
