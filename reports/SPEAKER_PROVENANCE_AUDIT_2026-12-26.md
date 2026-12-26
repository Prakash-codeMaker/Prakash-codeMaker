# Speaker provenance audit correction — 26 December 2026

## Finding

The Common Voice and FLEURS manifests in the v0.25 pilot use split sentinel strings in `speaker_id` because row-level speaker IDs are not available in the exported manifests. The earlier `audit_speaker_disjoint` implementation compared speaker_id strings literally, which could report split sentinels as different speakers and incorrectly imply speaker independence.

## Correction committed to the v0.25 workflow

Commits:
- `28cdf707cc3165b995031079c61a3d80608cc791`: replace split audit logic; identify sentinel/no-row-level-ID fields as unknown rather than real speakers.
- `6c231122e653750100084854709e8e3e82ed591e`: add runtime smoke tests for unknown speaker identity and exact-audio leakage.
- `266f23c43a2fc70e0aee8b00af5762999860b3f3`: require complete audio-hash coverage and no hash overlap before training is allowed.

The corrected report distinguishes:
- `speaker_disjoint: true/false/null` — null means row-level identities are incomplete.
- `speaker_independence_verified` — true only when real speaker identity is present for every row and no overlap is found.
- `audio_disjoint` — determined only when every record has an audio hash.
- `no_confirmed_leakage` — training may proceed only when complete audio-hash coverage exists, hashes do not overlap, and no confirmed speaker overlap exists.
- `fully_disjoint` — true only when both speaker and audio independence are verified.

The trainer guard now uses `no_confirmed_leakage`, so unknown speaker identities are not misreported as either verified-disjoint or confirmed-overlapping. Speaker-holdout creation remains strict: it cannot claim a speaker holdout from sentinel IDs.

## Local validation

Applied the exact audit logic to a local validation copy of the uploaded SOVEREIGN v0.25.1 package and ran:
- Existing data tests: 5 passed.
- Explicit sentinel test: speaker independence remains unknown; distinct audio hashes pass the leakage gate.
- Explicit duplicate-audio test: exact hash overlap fails the leakage gate.
- Full project unit suite: **54 passed**.

This is local test validation of the uploaded v0.25.1 package with the patch applied. The remote workflow commit that contains the correction was skipped by the workflow's deliberate push guard because its commit message did not include `run-v025`; it has not yet been exercised in a remote training run. Earlier v0.25 runs were already in progress on older commits and are not retroactively corrected.

## Reporting rule

Do not describe these pilot results as speaker-independent unless future exports include genuine per-recording speaker IDs and the audit reports `speaker_independence_verified: true`. Until then, report official split separation and exact-audio hash checks separately.
