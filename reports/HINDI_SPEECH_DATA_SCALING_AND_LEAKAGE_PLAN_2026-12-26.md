# SOVEREIGN Hindi speech scaling plan — 26 December 2026

## Why data is now the main bottleneck

The best same-audio CPU baseline is SraVaani 1.0 Q5_K_M at 10.72% Hindi FLEURS WER / 6.54% CER. SOVEREIGN v0.24's random-init model reached 89.85% / 66.21%. The next XLS-R experiment changes the acoustic initialization and adds three-teacher pseudo-labeling, but it still begins from a small collection: 1,200 FLEURS train clips plus up to 1,000 Common Voice human-labelled clips and 729 Common Voice train-side audio-only clips in the current export. That is a useful pilot, not enough scale to claim frontier-quality Hindi ASR.

Official external references set demanding targets: Google's December 2026 Hindi FLEURS methodology reports 6.09% WER for Gemini Transcribe 1 batch and 6.36% for Gemini Transcribe Live 1. Those published results do not use this repository's exact 200-ID sequence/normalization; they are reference targets, not direct head-to-head scores. Sarvam claims <150 ms streaming time-to-first-token for Saaras V4; that is vendor-reported and not a local measurement.

## Candidate corpus inventory and access constraints

| Corpus | Published scale / scope | Declared rights / access | How SOVEREIGN should use it |
|---|---|---|---|
| Google FLEURS \`hi_in\` | Current pilot export: 1,200 train, 237 validation, 200 fixed test utterances | CC-BY-4.0 dataset metadata; public | Keep as fixed read-speech diagnostic and cross-run regression benchmark; preserve test IDs. |
| Common Voice Hindi via \`dhruvkys/hi-asr-1k\` | Current subset yielded 1,000 human train rows, 729 train-side audio-only rows and a separate held-out test | Dataset packaging declares CC0-1.0; verify the underlying source attribution and current dataset card in every refresh | Primary open pilot data and pseudo-label pool; do not relabel human rows; deduplicate by audio SHA-256. |
| AI4Bharat IndicVoices | Publisher describes 23.7K hours across 22 languages, 51K speakers and 400+ districts; 11.2K hours transcribed as of its 23 Dec 2025 update | Gated; dataset metadata declares CC-BY-4.0 | Highest-priority scale candidate once the user account has accepted the official access terms. Audit Hindi configs, transcript coverage, speaker IDs, consent/usage text and split definitions before ingest. |
| AI4Bharat Shrutilipi | More than 6,400 hours total across 12 languages, from All India Radio news bulletins | Gated; metadata declares CC-BY-4.0 | Add only after gate acceptance and Hindi-specific duration/split audit. Treat as a news/register domain; avoid letting it dominate spontaneous conversational evaluation. |
| AI4Bharat Kathbath | 1,684 labelled hours across 12 languages and 203 districts | Gated; metadata tags CC-BY-4.0, but the README contains additional raw-text ownership/licensing qualifications | Do not train on it until both the dataset card and the complete licensing section are resolved for the exact Hindi configuration and annotations. |
| Project Vaani untranscribed speech | Project reports large unlabeled Indian speech collections used in SraVaani pretraining | Source-specific access/terms apply; SOVEREIGN does not possess or receive these files by default | A future self-supervised pretraining candidate only after lawful access and explicit storage/training review. It is not part of current data totals. |

Dataset facts above are publisher-reported summaries; Hindi-specific usable durations are intentionally not inferred from all-language totals.

## Required authorization before scaling gated corpora

The Hugging Face account connected to this session is authenticated as the user's account, with read-repository access. That does not establish acceptance of each gated dataset's conditions. The workflow must not try to bypass access controls.

Before a gated corpus is downloaded:
1. The user must open its official dataset page and accept the current access terms as the account holder.
2. Re-check that the account can access the repo and pin the exact immutable dataset revision.
3. Read the full card and license/consent terms, including attribution, redistribution, commercial use, speaker handling, derivative data and model-training clauses.
4. Export a small metadata/sample audit first; confirm Hindi config names, row-level speaker IDs, audio/text alignment, duration and split integrity.
5. Only then run an approved bulk export. Do not commit audio or private source files to GitHub artifacts.

## Scaling curriculum

1. **Current pilot:** retain FLEURS train/validation, Common Voice human rows and three-teacher consensus labels from Common Voice train-only audio. Keep held-out FLEURS and Common Voice test rows sealed.
2. **Hindi supervised scale-up:** once accepted, add IndicVoices Hindi first because it offers broad speaker/district/domain diversity. Add verified Hindi Kathbath and Shrutilipi subsets after license and split audits.
3. **Domain balance:** sample by source, speaker, district, read/extempore/conversational/news domain and duration. Do not let Common Voice or AIR news overwhelm natural conversation.
4. **Speaker-disjoint splits:** use genuine row-level speaker IDs when present. If a corpus does not expose them, state speaker independence as unknown; exact audio-hash deduplication alone does not prove speaker disjointness.
5. **Teacher labels:** use Whisper, IndicConformer and SraVaani only on train-side audio. Store each teacher's immutable model revision, license declaration and audio SHA-256. Select a medoid transcript only when two independent teachers support it; agreement remains a heuristic, not calibrated probability.
6. **Calibration:** reserve a human-labelled calibration subset inside training data (not the sealed test) to measure per-teacher WER by confidence bin, script, domain, district and noise. Only calibrated error estimates should justify any increase above the current 0.25 pseudo-label weight.
7. **Acoustic pretraining:** use the pretrained multilingual XLS-R student pilot to prove the transfer path, then compare partially unfrozen, fully fine-tuned and adapter-based variants with the same data and validation split.
8. **Streaming student:** train a separate cached-state Transducer/TDT/Zipformer student on the same approved expanded speech; do not assume an offline CTC checkpoint is streaming capable. Measure partial and final hypotheses separately.
9. **Edge compression:** once accuracy converges, export ONNX and evaluate INT8 per-channel quantization, operator fusion and chunk/context choices. Report quality loss and p95 latency after every compression step.

## Proposed split and leakage rules

- Reserve at least one speaker-disjoint Hindi test set per major domain where row-level identities permit it.
- Keep the current 200-ID FLEURS test only for historical comparability; do not tune thresholds or select checkpoints on it.
- Build training/validation splits by speaker where possible, then stratify by domain, duration, script and district.
- Verify every train/validation/test file with SHA-256. Reject exact duplicate audio across all splits and source corpora.
- Store manifests with source dataset, revision, config, split, language, transcript provenance, speaker-ID provenance, audio hash and duration.
- Keep test references inaccessible to pseudo-label inference and optimizer code. Load them only after selecting the checkpoint.

## Release gates

| Gate | Accuracy target | Streaming/edge target | Evidence required |
|---|---|---|---|
| A — transfer pilot | Beat the 10.72% SraVaani Q5 WER on the exact fixed 200-item FLEURS set | No production claim yet | Full coverage, zero failures, checkpoint and immutable data/model revisions |
| B — scale Hindi | Below 8% WER on independently held-out Hindi read speech | Stable session recovery and CPU RTF below 1 | Multi-corpus speaker-aware reports, p50/p95 and RAM |
| C — competitive quality | Below the published 6.09% Gemini batch Hindi FLEURS reference on an independently controlled comparable test | First partial under 150 ms on the target edge CPU is a research target, not yet achieved | Exact same audio/normalization, paired error analysis, confidence intervals, real-time-paced streaming, concurrency tests |
| D — robust product | No single read-speech benchmark substitutes for dialect/noise/code-mix validation | 320 ms-class chunk profile only if the measured first-partial/final tradeoff is acceptable | Spontaneous, noisy, code-switched and multi-domain Hindi plus language-by-language releases |

The published Gemini result is not directly comparable to the current 200-sample SOVEREIGN subset, so Gate C requires a common controlled evaluation before a public “beats Gemini” claim.

## Current implementation references

- XLS-R Hindi CTC student: \`research/teacher_student/train_xlsr_ctc_student.py\`
- Three-teacher train-only consensus: \`research/teacher_student/build_teacher_consensus.py\`
- IndicConformer teacher: \`research/teacher_student/predict_indicconformer_pseudo.py\`
- SraVaani Q5 teacher: \`research/teacher_student/predict_sravaani_pseudo.py\`
- Common Voice export: \`research/teacher_student/export_commonvoice.py\`
- Session engine and admission control: \`research/serving/session_engine.py\`
- Competitive benchmark report: \`reports/COMPETITIVE_HINDI_ASR_STATE_2026-12-26.md\`

## External references

- IndicVoices: https://huggingface.co/datasets/ai4bharat/IndicVoices
- Shrutilipi: https://huggingface.co/datasets/ai4bharat/Shrutilipi
- Kathbath: https://huggingface.co/datasets/ai4bharat/Kathbath
- SraVaani 1.5: https://huggingface.co/ARTPARK-IISc/SraVaani-1.5
- Gemini Transcribe 1 evaluation: https://deepmind.google/models/evals-methodology/gemini-transcribe-1/
- Sarvam Saaras V4: https://www.sarvam.ai/blogs/introducing-saaras-v4
