# SOVEREIGN v0.25 pseudo-label pipeline diagnostic

Date: 26 December 2026
Previous run: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51897579405
Corrected run: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51902529671

## What actually completed in the previous run

The v0.25 CPU workflow successfully exported pinned Hindi FLEURS train/validation/test manifests, exported Common Voice Hindi CC0 train/test data, and downloaded/converted the pinned `zindagi-technologies/whisper-small-hindi` teacher at revision `292b4b1b11fb7383405f269834b78a3ba19a03f5`.

It transcribed 729 audio-only Common Voice training clips, covering 4,093.944 seconds of audio in 1,453.114 seconds of inference. Its report claimed 729/729 accepted. However, the Devanagari ratio counted every codepoint in the Devanagari block—including combining marks—in the numerator but counted only alphabetic characters in the denominator. The reported ratio could exceed 1.0, so the script-screen acceptance result was invalid and must not be treated as meaningful. The other confidence screens reported no rejection, but pseudo-labels are teacher predictions, not human truth.

## Exact failure after pseudo-label generation

The next inline merge raised:

`TypeError: string indices must be integers, not 'str'`

The code indexed raw strings returned by `read_text().splitlines()` as if each were already a dictionary. The producer writes JSON Lines, so each non-empty line must first be decoded with `json.loads`.

This happened before the combined training manifest, student training, or either held-out test evaluation. **No v0.25 student checkpoint or accuracy result exists from run 51897579405.**

## Fixes committed

1. Parse pseudo-label JSONL rows with `json.loads` before building the sample-ID map.
2. Reject duplicate pseudo-label sample IDs rather than silently choosing one.
3. Verify the pseudo-label manifest row count equals the producer's accepted count.
4. Calculate the Devanagari share using alphabetic characters only; combining marks no longer inflate the ratio.
5. Add a runtime bounds check requiring every script ratio to lie in `[0, 1]` before proceeding to merge/training.
6. Preserve audio-only train inputs, human-label protections, teacher revision/confidence provenance, and the existing conservative pseudo-label loss weight.

## Regression verification

Local tests: **57/57 passed**. Python compile check passed. Tests cover pure Devanagari, mixed Latin/Devanagari, combining marks, bounded ratios, JSONL merge of the v0.25 pseudo-label record shape, and preservation of human transcripts.

## Current status and interpretation

Corrected run 51902529671 was queued from a valid workflow definition with the merge and script-ratio fixes. Earlier runs 51902171439 and 51902218258 were also active from earlier commits and must be treated as separate attempts. The first completed corrected run with a valid pseudo-label report, successful manifest merge, student checkpoint and held-out FLEURS/Common Voice reports will be the only source for a v0.25 model-quality claim.
