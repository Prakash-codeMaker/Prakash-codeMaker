# SOVEREIGN — competitive research and execution roadmap
Date: 26 December 2026

## Executive assessment
SOVEREIGN is a reproducible ASR research pipeline, not yet a competitive recognizer. The verified v0.24 checkpoint is random-initialized SvaraGrid dense CTC, 622,965 parameters, trained for 12 epochs on 1,200 FLEURS Hindi records, with 237 validation records and 200 held-out tests. Same-evaluator held-out results: WER 89.85%, CER 66.21%, 200/200 coverage. On those same 200 clips, Kalam-tiny measured 16.96%/11.82% and Whisper-small-Hindi 20.02%/11.80% (WER/CER). Therefore the current student is far behind pretrained references.

The strongest directly measured open CPU Hindi reference in this branch is now the third-party SraVaani 1.0 Q5_K_M conversion: 10.7171% WER / 6.5443% CER on the same 200 ordered FLEURS test sample IDs. Q8_0 achieved 10.7171% / 6.5703%. IndicConformer INT8 remains the smaller-memory alternative at 11.7612% / 7.3321%. None of these are SOVEREIGN-trained models. The current SOVEREIGN student is still v0.24 and is not competitive.

## Architecture status
The package implements seven random-init research candidates: dense, chunked, pyramid, MoE, hybrid-CTC, Atlas and RNN-T. The common SvaraGrid path uses 16 kHz mono, 80-bin log-Mel features, ~4x conv subsampling, and Conformer-inspired blocks (FFN, attention and temporal convolutions). The RNN-T candidate has a prediction/joint network; chunked attention is not yet a complete stateful streaming implementation. Synthetic architecture timings are not evidence of recognition quality. Teacher adapters for Qwen, SraVaani, IndicConformer and Whisper exist, but most have not been benchmarked or distilled.

A resumable session engine is now implemented under `research/serving/`. It accepts sequenced chunks, rejects out-of-order data, acknowledges duplicates, commits transcript segments/cursors to SQLite and allows replay from the last committed sequence after a worker restart. CI run [51907889682](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51907889682) passed. The included IndicConformer adapter is offline CTC: partial results are obtained by re-decoding the active utterance, so native cached-state streaming is not yet implemented.

## Current run
Run 51897579405: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51897579405
At last check, FLEURS export/setup had passed and Common Voice export was still in progress; Whisper conversion, pseudo-labelling, student training and evaluation had not started. Planned v0.25 uses up to 1,000 Common Voice human-labelled train clips, up to 800 train-only unlabelled clips, Whisper-small-Hindi as one teacher, a 5-epoch bounded CPU student run and sealed FLEURS/Common Voice tests. No v0.25 score is established yet.

## Competitor map
- **Sarvam Saaras V4:** Sarvam describes an audio encoder plus an in-house 3B hybrid state-space decoder; five output modes (transcribe, translate, verbatim, transliteration, code-mix); targets 22 Indian languages plus English. Hosted commercial reference; do not assume downloadable weights or permission to train on its outputs.
- **Gemini Transcribe 1 / Live 1:** Google documents separate batch and streaming ASR models. Batch supports up to 8-hour audio and word timestamps; diarization for up to 8 speakers is limited to recordings under 15 minutes. Hindi is supported. These are hosted services, not local CPU weights.
- **SraVaani 1.5:** Project Vaani reports a 458M FastConformer with hybrid CTC/TDT, ~940 MB FP16, MIT, ONNX/TorchScript/NeMo and CPU/mobile support. It reports 9.61% best Hindi FLEURS WER. Its published average WER over 18 Indic languages is 20.1%, compared with Saaras V4 20.9% and Gemini 3.5 Transcribe 35.7% in the same publisher's December 2026 comparison. The new Gemini Transcribe 1 was not measured in that comparison. HF access is gated; accept terms and review custom code before use.
- **Qwen3-ASR 0.6B/1.7B:** Official card says 52 languages/dialects, offline and streaming modes, Apache-2.0. Qwen reports FLEURS† aggregate WER 10.37% (0.6B) and 6.62% (1.7B); this combines Hindi with seven other languages and is not Hindi-only.
- **Whisper-small-Hindi / Kalam-tiny:** already measured on the identical 200-clip SOVEREIGN FLEURS subset; Kalam-tiny has CC-BY-NC-4.0 restrictions.

Publisher scores are not direct SOVEREIGN head-to-head results unless evaluated on the same audio, splits, normalization and decoding policy.

## Data strategy
- FLEURS Hindi pilot: 1,200 train / 237 validation / 200 test in v0.24; test audio was ~0.66 hours. Train duration was not recorded.
- Common Voice Hindi 28.0: current Mozilla dataset card lists 19,118 clips, 26.84 hours total, 15.33 validated hours, 491 speakers, CC0-1.0. Respect no speaker identification/voice-cloning restrictions and no re-hosting.
- AI4Bharat IndicVoices: dataset card lists 23.7K hours across 22 languages, 51K speakers and 400+ districts; 11.2K hours transcribed; 745 GB; CC-BY-4.0 and gated. Requires accepting current terms, attribution and provenance tracking.
- AI4Bharat Kathbath: 1,684 labelled hours across 12 Indian languages (IndicSUPERB reports about 150.2 Hindi hours); gated. HF metadata tags CC-BY-4.0 while card text discusses CC0 packaging; resolve complete source and annotation terms before use.
- AI4Bharat Shrutilipi: more than 6,400 total hours from All India Radio news across 12 Indian languages; CC-BY-4.0 and gated. Inspect Hindi-specific config/split hours before counting Hindi training volume.
- Project Vaani reports 31,255 hours of untranscribed pretraining speech, an audio-image alignment stage using 11 million pairs, and about 39,000 hours of transcribed speech in the SraVaani 1.5 recipe. These figures explain the scale gap; they are not a claim that SOVEREIGN has the corpus.

No unauthorised scraping, private recording reuse, speaker re-identification, or commercial API output training. Model-card weight licences do not automatically resolve upstream dataset or output-distillation rights.

## Recommended path
1. Finish the current v0.25 dual-teacher run and verify all three gates: complete teacher predictions, a nontrivial consensus pool, and zero train/validation audio-hash overlap. Then inspect student checkpoint and sealed FLEURS/Common Voice reports. Do not treat a successful workflow as a successful model.
2. Add SraVaani 1.0 Q5_K_M as a third, independent FastConformer-TDT teacher candidate alongside Whisper and IndicConformer. Calibrate pairwise agreement on a separate human-labelled Common Voice training calibration slice before using it to select student labels. Use only training-side unlabelled audio; preserve provenance.
3. Replace random-init dense CTC with transfer learning from a permitted pretrained acoustic encoder. Benchmark a multi-rate Conformer/Zipformer-like encoder and compare CTC-only, hybrid CTC/RNN-T and TDT-style heads. Acknowledge that a 100M–300M target is a hypothesis, not an evidence-backed optimum.
4. Implement native cached-state streaming (online Conformer or RNN-T/TDT) behind the new session protocol. The current offline CTC session adapter re-decodes each partial; it does not meet the true streaming requirement. Measure first partial latency, stable-token latency, endpoint delay, real-time factor and drift during 30-minute / multi-hour sessions.
5. Improve robustness: code-switching and transliteration normalization, number/punctuation restoration, accent/district coverage, noise and far-field evaluation, endpoint/VAD policies, interruption/barge-in and transcript revision semantics.
6. Scale supervised Hindi with permitted Common Voice and, after the account accepts access and terms are reviewed, IndicVoices/Kathbath/Shrutilipi. Add train-only self-supervised learning only for rights-cleared audio.
7. Export ONNX/INT8 and compare quality/memory on identical hardware. Keep accuracy-first and edge variants rather than forcing one model into every constraint.
8. Evaluate diarization, timestamps, translation and TTS independently; TTS is not implemented/trained in the current project.

## Release gates (targets, not results)
- Gate A: Hindi FLEURS WER <30%, complete coverage, major improvement over v0.24.
- Gate B: <=15% WER on pinned held-out Hindi read speech with acceptable CPU RTF.
- Gate C: <=10% WER on that benchmark plus independent spontaneous/noisy evaluation.
- Gate D: add each language only after its own held-out language-specific evaluation.
Every release must state exact dataset/model revisions, normalization, speaker/data leakage controls, confidence intervals, CPU/RAM/latency, model size, quantized quality delta and reproducible commands.

## Why “beat everyone at everything” is not a valid engineering promise
Frontier quality, model size, low-latency streaming, CPU-only inference, multilingual coverage, diarization, long-form stability and zero operating cost compete. We should target a measured Pareto frontier: best accuracy possible under a published CPU, memory, licence and offline-use budget. Free redistribution/inference is possible subject to rights; large-scale training still consumes compute and curation effort.

## References
- Sarvam Saaras V4: https://www.sarvam.ai/blogs/introducing-saaras-v4
- Gemini Transcribe 1 model card: https://deepmind.google/models/model-cards/gemini-transcribe-1/
- Gemini model docs: https://docs.cloud.google.com/gemini/platform/models/gemini/transcribe-1
- SraVaani 1.5: https://vaani.iisc.ac.in/models/sravaani-1.5
- Qwen3-ASR: https://huggingface.co/Qwen/Qwen3-ASR-0.6B
- IndicVoices: https://huggingface.co/datasets/ai4bharat/IndicVoices
- Common Voice Hindi 28.0: https://mozilladatacollective.com/datasets/cmxnvf0jj00a107o0f9rcrwis


## Expanded v0.24 diagnosis — verified 26 December 2026

Run 51899040297 completed successfully. The actual FLEURS Hindi export contained 1,200 train recordings (3.656 h), 237 validation recordings (0.698 h), and 200 held-out test recordings (0.663 h). Training used a random-init 622,965-parameter SvaraGrid dense CTC model, two blocks, dimension 96, 12 epochs and 300 optimizer steps per epoch. Training loss decreased from 3.493 to 1.315, validation WER/CER ended at 91.80%/66.54%, and held-out WER/CER were 89.854%/66.214%. The 117-symbol codepoint inventory had zero validation OOVs; CTC-infeasible samples were zero. This evidence points to data and pretrained-acoustic-representation limits, not tokenizer sparsity.

Detailed analysis: [V024 diagnostic and Indic data plan](V024_DIAGNOSTIC_AND_INDIC_ASR_DATA_PLAN_2026-12-26.md). It also documents the currently measured same-audio baselines (Kalam-tiny 16.96% WER, Whisper-small-Hindi 20.02% WER) and gated/licence checks for Kathbath, Shrutilipi and IndicVoices.

The long-running CPU workflows are now manual-dispatch only; previously queued jobs continue, but future research-file commits do not start further duplicates.


## v0.25.3 pseudo-label pipeline correction — verified 26 December 2026

The previous teacher-student run 51897579405 successfully generated pseudo-labels for all 729 unlabelled Common Voice Hindi training clips, but then failed before training because the merge step indexed JSONL strings instead of parsing each line with JSON. No SOVEREIGN student was trained in that run. The report also revealed a script-ratio bug: Devanagari combining marks were counted as letters, which could inflate the ratio above 1.0.

The current branch now parses JSONL records, rejects duplicate IDs, validates producer/manifest counts, computes the ratio from alphabetic Devanagari letters only, and enforces a [0, 1] bound. Local regression suite: 57/57 passed. The corrected run is queued at https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51902529671. Earlier attempts 51902171439 and 51902218258 use separate earlier commits. No student-quality result exists yet.

Full diagnostic: [V025_PSEUDOLABEL_MERGE_DIAGNOSTIC_2026-12-26.md](V025_PSEUDOLABEL_MERGE_DIAGNOSTIC_2026-12-26.md).
