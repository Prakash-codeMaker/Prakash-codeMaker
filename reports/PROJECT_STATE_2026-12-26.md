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


## Latest verified position — SraVaani reference and session-engine CI (26 December 2026)

### Best directly measured Hindi CPU reference

Run [51905701312](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905701312) completed successfully on the exact same pinned 200 Hindi FLEURS recordings used for IndicConformer and Qwen:

- **SraVaani 1.0 Q5_K_M:** 10.7171% WER / 6.5443% CER.
- SraVaani 1.0 Q8_0: 10.7171% WER / 6.5703% CER.
- Q5 model file: 370.802 MiB; process peak RSS 810.508 MiB; p50 531.0 ms; p95 947.8 ms; overall RTF 0.047321; zero failures.
- Q8 model file: 500.036 MiB; process peak RSS 938.570 MiB; p50 781.2 ms; p95 1,404.3 ms; overall RTF 0.069950; zero failures.
- Q5 keeps the same WER as Q8 with slightly lower CER and lower model/RAM/latency costs.

This is an unofficial quantization of ARTPARK-IISc SraVaani 1.0, not a SOVEREIGN-trained checkpoint. Retain ARTPARK-IISc/SPIRE Lab attribution. Full measured report: [SRAVAANI_1_0_GGUF_CPU_RESULTS_2026-12-26.md](SRAVAANI_1_0_GGUF_CPU_RESULTS_2026-12-26.md). Updated comparison: [HINDI_ASR_CPU_COMPARISON_2026-12-26.md](HINDI_ASR_CPU_COMPARISON_2026-12-26.md).

### Stateful session foundation

New implementation:
- \`research/serving/session_engine.py\`: sequence-safe chunk ingestion, duplicate-safe retries, explicit utterance endpoints, partial hypotheses, SQLite transcript/cursor journal, session limits and restart/replay support.
- \`research/serving/README.md\`: API and recovery contract.
- \`research/serving/tests/test_session_engine.py\`: session behavior tests.

CI run [51907889682](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51907889682) passed: compileall, restart-safe session tests, teacher-consensus tests and combined training-manifest provenance tests.

Important limitation: current IndicConformer adapter uses offline CTC and re-decodes the active utterance for partial hypotheses. This is session orchestration, not native cached-state streaming. Do not claim Sarvam-like first-token latency until an online Conformer/RNN-T/TDT backend is implemented and measured. Raw PCM is kept in memory and is not persisted; transcript segments and cursors are journalled.

### Current v0.25 dual-teacher experiment

Latest run [51907470126](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51907470126) passed CPU dependency installation, dual-teacher/session regression tests, archived package smoke tests, and pinned FLEURS export. It was still exporting Common Voice CC0 human train, train-only audio-only and held-out test data at the latest status check. Later workflow version [51907798757](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51907798757) was pending behind the current experiment.

No dual-teacher SOVEREIGN student checkpoint or v0.25 WER/CER has been verified. Do not use earlier failed/stale attempts as a student result. The new SraVaani score is teacher/reference performance, not SOVEREIGN student performance.

### Competitive interpretation

The best local open CPU reference in this experiment is SraVaani 1.0 Q5_K_M at 10.7171% WER. This does **not** establish that SOVEREIGN beats Sarvam Saaras V4 or Google Gemini Transcribe 1. Google's published evaluation card reports Hindi FLEURS WER 6.09% in batch and 6.36% in streaming under Google's own protocol; Sarvam publicly claims sub-150 ms first-token streaming for Saaras V4. These are vendor-reported results and do not use our exact sample-ID subset or timing harness. Reproduce vendor comparisons only with a common authorized evaluation set and equivalent task settings.


### v0.25 now uses three teacher families

The next student experiment has been upgraded to a three-teacher medoid pipeline:
- Whisper-small-Hindi (Apache-2.0 model-card declaration).
- IndicConformer Hindi INT8 ONNX (MIT model-card declaration).
- SraVaani 1.0 Q5_K_M (MIT conversion declaration; third-party ARTPARK-IISc conversion).

The medoid selector requires at least one of the other two teachers to agree at >=0.88 normalized grapheme similarity. It also applies the existing Whisper confidence and Devanagari letter-ratio screens. Scores remain uncalibrated heuristics. Only Common Voice train/audio-only rows can be pseudo-labelled; model and audio hashes are pinned. Teacher weights are never copied into the SOVEREIGN student.

New implementation: \`research/teacher_student/predict_sravaani_pseudo.py\`; three-family selector: \`research/teacher_student/build_teacher_consensus.py\`; manifest combiner now requires all three family IDs for consensus rows. The new workflow is triggered by the latest \`run-v025\` commit and will be tracked separately from older two-teacher attempts. There is still no verified v0.25 student WER/CER result.


### Stateful online session adapter — 26 December 2026

The session engine now supports two backend contracts:
- \`SherpaOfflineCTCBackend\`: existing Hindi IndicConformer CTC path; partials re-decode the active utterance.
- \`SherpaOnlineTransducerBackend\`: new adapter using online transducer encoder/decoder/joiner weights, one decoder stream per session, incremental chunk ingestion, ready-frame decoding and explicit finalization.

The online adapter is covered by fake-backend tests verifying that only newly received chunks are fed, stream state is reset after each utterance, and reconnect creates a fresh stream from the last committed cursor. CI run [51909700767](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51909700767) passed compilation, session tests and teacher-consensus tests.

**Deployment limitation:** this repository still does not contain a verified Hindi online encoder/decoder/joiner checkpoint. The adapter is implemented, not yet backed by a real Hindi streaming model. The currently measured IndicConformer remains offline CTC; don't claim native streaming or first-token latency until a permitted online checkpoint is integrated and measured.

### Latest three-teacher workflow

Run [51909362685](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51909362685) has passed the CPU dependency installation, dual-teacher/three-teacher script and provenance tests, archived package smoke tests, and pinned FLEURS export. It is currently in Common Voice train/human/audio-only/test export. Whisper, IndicConformer and SraVaani inference, consensus selection, student training and held-out scoring remain pending. No v0.25 student WER/CER is verified.
