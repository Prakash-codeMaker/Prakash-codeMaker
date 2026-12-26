# SOVEREIGN v0.25 — dual-teacher consensus pipeline

Date: 26 December 2026  
Branch: \`sovereign-fleurs-cpu-pilot\`

## Objective

Replace single-teacher pseudo-labeling with a conservative two-family agreement filter, then train an independently initialized SOVEREIGN student. This is a data-quality experiment, not teacher-weight copying or a claim that transcript agreement proves correctness.

## Pinned teacher sources

| Role | Model | Pinned revision | Declared licence | Runtime |
|---|---|---|---|---|
| Sequence-to-sequence teacher | \`zindagi-technologies/whisper-small-hindi\` | \`292b4b1b11fb7383405f269834b78a3ba19a03f5\` | Apache-2.0 model-card declaration | faster-whisper CPU INT8 |
| Acoustic CTC teacher | \`daxpatel235/sherpa-onnx-indicconformer-hi-ctc-int8\` | \`a8ffc1367991f55519533c4f83f5bc383a7a35a4\` | MIT model-card declaration | sherpa-onnx CPU INT8 |

IndicConformer is a third-party ONNX conversion of AI4Bharat's Hindi IndicConformer checkpoint, not an original SOVEREIGN model. The benchmark/pseudo-label pipeline pins both model revision and SHA-256 for the ONNX weights and tokenizer. The base AI4Bharat model card is gated; the pipeline uses the public community ONNX export and does not bypass the upstream gate or execute remote custom code.

## Consensus policy

1. Only Common Voice Hindi train-side audio-only rows can be pseudo-labelled. Rows with human text are rejected.
2. Whisper and IndicConformer independently produce transcripts from exactly the same audio sample IDs.
3. The selector compares NFC-normalized, punctuation-stripped grapheme sequences.
4. Keep the IndicConformer transcript only when its normalized grapheme similarity to Whisper is at least 0.88, Whisper's existing confidence heuristic is at least 0.60, and the selected transcript's Devanagari alphabetic-letter ratio is at least 0.45.
5. Agreement score is stored as a selection heuristic, not a calibrated probability. Pseudo-labels remain fallible and carry both model IDs, revisions, teacher families and audio SHA-256.
6. The combined-manifest builder accepts consensus rows only when both independent teacher families are present. Exact sample IDs and audio hashes are deduplicated against human data.

The default minimum consensus pool is 30 records. The workflow refuses to train if fewer than 30 survive. This prevents a small accidental pool from being presented as a meaningful distillation experiment.

## Data isolation and evaluation

- Pseudo-label inference reads only Common Voice train/audio-only rows.
- FLEURS validation remains the student validation source; its test subset is reserved for final evaluation.
- Common Voice test is held out for student evaluation and separate Whisper comparison.
- The workflow audits every training and validation audio SHA-256 and refuses to train on missing hashes or any hash overlap.
- Current Common Voice and FLEURS exports expose split sentinels rather than row-level speaker identities. Therefore audio-hash separation is checked, but speaker independence remains unknown and is not claimed.
- The student starts from random initialization. The two teacher checkpoints are never copied into the SOVEREIGN student weights.
- Student fitting uses the existing bounded dense CTC pilot (five epochs, at most 150 train batches, two CPU threads) and a pseudo-label loss cap of 0.25. The run records whether per-example agreement weighting is carried through the legacy data loader.

## New code

- \`research/teacher_student/predict_indicconformer_pseudo.py\`: hash-verified independent IndicConformer inference on train-only audio.
- \`research/teacher_student/build_teacher_consensus.py\`: two-teacher alignment, agreement thresholds, split/hash validation and report.
- \`research/teacher_student/combine_training.py\`: provenance-gated consensus rows in the final training manifest.
- \`research/teacher_student/tests/test_teacher_consensus.py\`: threshold, script ratio, split isolation, hash integrity and provenance tests.
- \`research/teacher_student/tests/test_combine_training.py\`: combined-manifest teacher-family, deduplication and legacy compatibility tests.
- \`.github/workflows/sovereign-v025-teacher-student.yml\`: reproducible CPU workflow with pinned teacher snapshots and test-data exclusion.

## Execution status

The dual-teacher workflow is wired and the next run is queued. Earlier attempts exposed brittle assumptions in the archived v0.23 source patching; those assertions have been replaced with tolerant compatibility handling. Another mismatch between the old manifest combiner and the new \`teacher_consensus\` source label has been corrected and has regression tests.

No result is published from this experiment until a run produces:
- a complete Whisper pseudo-label report;
- complete IndicConformer predictions and zero inference failures;
- a consensus report with the accepted/rejected counts;
- a combined manifest and a passing audio-hash leakage gate;
- a student checkpoint;
- complete FLEURS and Common Voice held-out reports.

There is currently **no verified v0.25 dual-teacher WER/CER result**. A successful workflow step or accepted pseudo-label count is not a model-quality result.

## Interpretation limits

- Agreement between two systems can reproduce shared errors; it does not prove correctness.
- Whisper's confidence score is an uncalibrated heuristic.
- The IndicConformer export is a community conversion, not an independent training run.
- FLEURS and Common Voice cover particular read-speech domains; they do not establish spontaneous, noisy, code-switched or multilingual quality.
- Because row-level speaker IDs are unavailable, results must not claim speaker-disjoint evaluation or speaker-independent confidence intervals.


## Three-teacher upgrade — 26 December 2026

The candidate selector has been upgraded from two-teacher agreement to a three-family medoid:

1. Whisper-small-Hindi — sequence-to-sequence teacher.
2. IndicConformer INT8 ONNX — CTC acoustic teacher.
3. SraVaani 1.0 Q5_K_M — FastConformer-TDT teacher, using the pinned transcribe.cpp v0.5.2 CPU runtime.

SraVaani model revision: \`28989d6c7e9dea41d41b234a5afada7aa6db82c9\`; base model revision: \`a7254684e699e464fb70d10ad301e28fa0330cad\`; Q5 model SHA-256: \`5d0214e174bdf30a8f67286e5beea625d2e80f636587c2d64695ea1b8812f778\`. The runtime is built from source revision \`af4ea6d44ebf23ab6b70b6d698b8bb50d2ec3982\`.

For each training-only audio item, the pipeline computes pairwise NFC, punctuation-stripped grapheme similarities across all three teacher transcripts. It accepts a medoid only when at least one independent peer agrees at or above 0.88, then applies the Whisper confidence screen (>=0.60) and selected-transcript Devanagari alphabetic-letter ratio (>=0.45). The medoid is the transcript with the greatest total similarity to the other two, with deterministic tie-breaking favoring SraVaani, then IndicConformer, then Whisper. This is a selection heuristic, not a calibrated probability; a pair of teachers may share an error.

The training-manifest combiner now requires all three teacher-family IDs for \`teacher_consensus\` records. The SraVaani teacher runner accepts only Common Voice train/audio-only manifests, validates the Q5 weight hash, pins the CLI source commit, writes only transcript predictions/metadata to artifacts, and never incorporates teacher weights into the SOVEREIGN student.

New file: \`research/teacher_student/predict_sravaani_pseudo.py\`. The selector and provenance tests have been updated for three teachers. The current workflow adds the SraVaani CPU runtime/model stage before three-teacher consensus; it is a new experiment and does not change or rewrite the outcome of earlier two-teacher/stale runs.

The latest integration run must produce complete 3-teacher predictions, at least 30 accepted medoids, exact audio-hash separation before training, a student checkpoint and both held-out reports before any SOVEREIGN quality claim is made.
