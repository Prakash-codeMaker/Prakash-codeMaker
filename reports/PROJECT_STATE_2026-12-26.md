# SOVEREIGN — current verified project state

**Code version:** 0.24.0  
**Research state:** 26 December 2026  
**Execution branch:** `sovereign-fleurs-cpu-pilot`

## Verified

- 49/49 local tests passed when v0.24 source was imported with the project directory explicitly on `PYTHONPATH`.
- A real CPU training run completed using original random-initialized SvaraGrid CTC on 1,200 Hindi FLEURS training clips and 237 validation clips.
- 200 held-out Hindi FLEURS test recordings were all scored. SOVEREIGN v0.24: 89.85% WER, 66.21% CER.
- The checkpoint is 2.399 MiB; measured CPU median latency was 11.771 ms per clip under the documented timing boundary.
- A direct research-only benchmark of `kapturecx/Kalam-tiny` on the identical 200 FLEURS test sample IDs achieved 16.96% WER and 11.82% CER. Its license is CC BY-NC 4.0; it is not part of SOVEREIGN.
- A second benchmark is running against `zindagi-technologies/whisper-small-hindi`, whose model card declares Apache-2.0. The workflow pins and records the exact Hugging Face model revision.

## Honest performance status

The codepoint tokenizer removed the previous blank-output collapse and training loss declined, but the model still makes many transcription errors. v0.24 is not yet a competitive or production-ready ASR system. No claim of superiority to Sarvam, Gemini, or open speech models is supported.

## Data and provenance

- Dataset: Google FLEURS `hi_in`, revision `70bb2e84b976b7e960aa89f1c648e09c59f894dd`, publisher license metadata CC-BY-4.0.
- Raw audio is kept in ephemeral runner storage; repository and benchmark artifacts retain manifests, reports, predictions and checkpoints rather than audio files.
- The accessible Parquet schema did not expose row-level speaker IDs. Split-specific sentinels are metadata placeholders, not identities. No speaker-level bootstrap confidence interval is claimed.

## Next step

Complete the Apache-2.0 model baseline on the same fixed FLEURS sample IDs. Use a rights-compatible pretrained teacher/student design and preserve the held-out test set. Do not keep adding epochs to the random-init model until acoustic pretraining, model capacity, labels and decoding have been addressed.

## Run records

- v0.24 SOVEREIGN training and evaluation: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51833729843
- Kalam-tiny direct comparison: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51892003860
- Apache-2.0 Whisper-small Hindi comparison: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51892694877


## Expanded v0.24 diagnostic — 26 December 2026

Completed run: [51899040297](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51899040297). FLEURS Hindi export: 1,200 train clips (3.656 h), 237 validation clips (0.698 h), 200 held-out test clips (0.663 h). The model completed 12 epochs, 300 optimizer updates per epoch (3,600 total), with a random-initialized two-block SvaraGrid dense CTC model of 622,965 parameters. Training loss fell from 3.493 to 1.315; validation WER/CER reached 91.80%/66.54%; vocabulary OOV count and CTC-infeasible sample count were both zero. Held-out WER/CER remained 89.854%/66.214%. The model is still not a usable recognizer. The next strategy must use pretrained acoustic representations and substantially more licensed Hindi speech, not just expand the small random-init model.

Artifact: `sovereign-v024-fleurs-hindi-results`, 30,373,064 bytes, SHA-256 `9258ed5de588bb02fe4d2edd1e0b350ebea0a3dc7aa81c726b017b04e5bddf79`.

Full diagnostic and data plan: [V024_DIAGNOSTIC_AND_INDIC_ASR_DATA_PLAN_2026-12-26.md](V024_DIAGNOSTIC_AND_INDIC_ASR_DATA_PLAN_2026-12-26.md).

## Refreshed external-run status

- Expanded v0.24 run 51899040297 completed successfully; metrics are unchanged from the previous 200-clip baseline.
- v0.25 run 51897579405: Common Voice export and Whisper teacher download/conversion succeeded; train-only confidence-filtered pseudo-labelling was still in progress at the last check. Student training and held-out evaluation are not complete.
- Qwen CPU runs 51899133769 and 51899470894 had reached inference but had not produced final reports at the last check. These are earlier commits. The current Qwen source disables remote custom code and its workflow is manual-dispatch only.
- SraVaani 1.5 remains gated; no access approval has been detected. IndicConformer, Kathbath, Shrutilipi and IndicVoices also require gated access. Do not bypass those gates or assume a license tag resolves all upstream terms.
- The long-running v0.24/v0.25/Qwen workflows are now manual-dispatch only to prevent further accidental duplicate jobs.


## v0.25.3 pseudo-label pipeline correction — 26 December 2026

Run 51897579405 completed FLEURS/Common Voice exports and pinned Whisper teacher conversion. Its pseudo-label generator transcribed 729 train-only Common Voice audio clips (4,093.944 seconds of audio). The next merge step failed because it indexed raw JSONL text lines as dictionaries rather than parsing each with `json.loads`. No student training or held-out evaluation occurred, so no v0.25 student score exists.

Investigation also found the Devanagari script-ratio diagnostic counted combining marks in its numerator but only alphabetic characters in its denominator, permitting ratios above 1.0. This metric was invalid. The current branch corrects the numerator, validates all ratios are in [0, 1], checks producer/manifest row counts, and rejects duplicate sample IDs.

Local package 0.25.3: 57/57 tests passed; compileall passed. Full failure and fix notes: [V025_PSEUDOLABEL_MERGE_DIAGNOSTIC_2026-12-26.md](V025_PSEUDOLABEL_MERGE_DIAGNOSTIC_2026-12-26.md).

Corrected CPU run queued: [51902529671](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51902529671). Earlier attempts [51902171439](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51902171439) and [51902218258](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51902218258) use earlier commits and must be assessed separately. No v0.25 accuracy claim is made until a student checkpoint and held-out reports exist.

## v0.25 dual-teacher consensus implementation — 26 December 2026

The latest branch adds a second, architecturally distinct Hindi teacher and a strict agreement-based pseudo-label selector:

- Whisper-small-Hindi is pinned at revision \`292b4b1b11fb7383405f269834b78a3ba19a03f5\` (Apache-2.0 model-card declaration).
- The Hindi IndicConformer INT8 ONNX community export is pinned at revision \`a8ffc1367991f55519533c4f83f5bc383a7a35a4\` (MIT model-card declaration), with model/tokenizer SHA-256 checks.
- Only Common Voice train-side audio-only inputs can be pseudo-labelled. The IndicConformer transcript is retained only when independent Whisper agreement is >=0.88 normalized grapheme similarity, Whisper's existing confidence heuristic is >=0.60, and the selected text's Devanagari alphabetic-letter ratio is >=0.45.
- The agreement score is not a calibrated probability. Teacher predictions remain fallible pseudo-labels.
- The combined-manifest builder now accepts \`teacher_consensus\` rows only when both teacher-family identities are present. Training/validation audio hashes must be complete and non-overlapping before fitting.
- Row-level speaker IDs are not available in the relevant exports. Speaker independence remains unknown; split sentinels are not treated as identities.
- The student remains independently initialized SvaraGrid CTC. Teacher checkpoints are not copied into student weights.

New implementation files:
- \`research/teacher_student/predict_indicconformer_pseudo.py\`
- \`research/teacher_student/build_teacher_consensus.py\`
- \`research/teacher_student/tests/test_teacher_consensus.py\`
- \`research/teacher_student/tests/test_combine_training.py\`
- Updated \`research/teacher_student/combine_training.py\`
- Updated \`.github/workflows/sovereign-v025-teacher-student.yml\`

Implementation report: [V025_DUAL_TEACHER_CONSENSUS_2026-12-26.md](V025_DUAL_TEACHER_CONSENSUS_2026-12-26.md).

Latest workflow: [51906903758](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51906903758). At the latest check it had started but was still installing CPU speech dependencies; no teacher inference, student checkpoint or v0.25 WER/CER result was available yet. Earlier runs from older commits had source-patching failures or stale/incomplete evaluation states and must not be used to claim a completed dual-teacher experiment.
