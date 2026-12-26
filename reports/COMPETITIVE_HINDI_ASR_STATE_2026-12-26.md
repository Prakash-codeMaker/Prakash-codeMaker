# SOVEREIGN Hindi ASR — benchmark reality and competitive execution plan

Date: 26 December 2026  
Fixed comparison: Google FLEURS \`hi_in\`, revision \`70bb2e84b976b7e960aa89f1c648e09c59f894dd\`, 200 test utterances, ordered sample-ID SHA-256:

\`8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911\`

Normalization: NFC, whitespace collapse, case-fold and punctuation/symbol removal; CER is grapheme based. CPU measurements use the recorded per-model timing boundaries; they are not perfectly identical for every runtime, so latency rows are directional rather than a strict microbenchmark.

## Verified same-audio CPU baseline

| System | WER | CER | Model size | Peak RSS | p50 latency | RTF | Notes |
|---|---:|---:|---:|---:|---:|---:|---|
| SraVaani 1.0 Q5_K_M | **10.72%** | **6.54%** | 370.80 MiB | 810.51 MiB | 531 ms | 0.0473 | Best measured standalone Hindi result; Q5 CPU, 2 threads |
| SraVaani 1.0 Q8_0 | 10.72% | 6.57% | 500.04 MiB | 938.57 MiB | 781 ms | 0.0700 | Same WER, slower and larger than Q5 |
| IndicConformer Hindi INT8 ONNX | 11.76% | 7.33% | 131.14 MiB | 699.41 MiB | 769 ms | 0.0704 | Best measured small standalone model |
| Indic-Lekhan 160 ms packets (320 ms export) + IndicConformer final | 11.76% | 7.33% | 158.28 MiB | 759.83 MiB | **492 ms estimated first partial** | 0.0698 | Fastest first partial; final refiner adds 366 ms p50 |
| Indic-Lekhan 320 ms + IndicConformer final | 11.76% | 7.33% | 158.28 MiB | 782.38 MiB | 651 ms estimated first partial | 0.0669 | Same final text/accuracy, later first partial |
| Indic-Lekhan 640 ms + IndicConformer final | 11.76% | 7.33% | 158.28 MiB | 783.65 MiB | 1,296 ms estimated first partial | 0.0583 | Lowest compute RTF; slowest first partial |
| Kalam-tiny | 16.96% | 11.82% | 43.41 MiB | — | — | — | CC-BY-NC; non-commercial restrictions must be observed |
| Qwen3-ASR 0.6B FP32 | 18.70% | 13.39% | 1,503.35 MiB | 5,188.22 MiB | 11,854 ms | 1.0729 | Two-thread CPU; high memory and latency |
| Whisper-small-Hindi | 20.02% | 11.80% | — | — | — | — | Same fixed FLEURS sample IDs |
| SOVEREIGN v0.24 random-init CTC | 89.85% | 66.21% | 2.40 MiB | — | — | — | Research checkpoint; not a usable ASR recognizer |

SraVaani Q5 and Q8 both have complete 200/200 prediction coverage with zero inference errors. Q5 and Q8 use the same SraVaani 1.0 conversion family. Q5 is the current edge reference because it ties Q8 on WER while using less memory and lower p50 latency.

The two-stage online/offline cascade is not yet a SOVEREIGN-trained recognizer. The streaming model is `Henil1/indic-lekhan` (CC-BY-4.0); the final refiner is a third-party INT8 export of AI4Bharat IndicConformer. The online transducer alone remains weak at 24.65% WER (320 ms packets) and 23.74% WER (640 ms model). IndicConformer final refinement yields **11.7612% WER / 7.3321% CER**, exactly matching standalone IndicConformer across all 200 sample IDs. Corrected first-partial estimates are 492 ms p50 for 160 ms packets (using the 320 ms model), 651 ms for 320 ms packets and 1,296 ms for 640 ms packets. The end-of-utterance refiner adds 366 ms p50 (about 723 ms p95 in the 160 ms condition), so first-partial and final-transcript latency must be reported separately.

Artifacts and run records:
- SraVaani Q5/Q8: [run 51905701312](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905701312); results artifact from the run contains exact predictions, runtime logs, revisions and hashes.
- IndicConformer: [run 51903011137](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51903011137).
- Initial cascade benchmark: [run 51912528643](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51912528643).
- Corrected 160/320/640 ms timing and final comparison: [run 51915569934](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51915569934).
- Current XLS-R student path: [run 51914025030](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51914025030).

No speaker-level confidence intervals are reported: the public FLEURS Parquet export used here does not expose usable row-level speaker IDs. The results are a fixed 200-utterance read-speech pilot, not a generalization claim across districts, dialects, noise or code-switching.

## External systems: what is and is not comparable

### Sarvam Saaras V4

Sarvam's 25 September 2026 announcement describes Saaras V4 as an audio encoder plus an in-house 3B autoregressive hybrid state-space decoder, with five output modes (transcribe, translate, verbatim, transliteration and code-mix), keyterm prompting, and claimed robustness to noise, code-mixing and dialect variation. It reports broad Indian-language and English benchmark performance, but the announcement does not provide a directly comparable 200-clip FLEURS \`hi_in\` score using this project's exact normalization and subset.

Official references:
- https://www.sarvam.ai/blogs/introducing-saaras-v4
- https://docs.sarvam.ai/api/api-guides-tutorials/models/saaras

Sarvam states Saaras V4 has a **time-to-first-token below 150 ms** for streaming, in addition to its broad Indic language coverage. A third-party November 2026 same-clip benchmark reported 7.8% Hindi FLEURS WER for Saaras V4 on 300 clips, but used Latin-script conversion and Indic NLP normalization; that differs from this repository's native-script, 200-clip metric and must be treated as an external indicative target only, not a directly comparable result.

Additional references:
- https://www.sarvam.ai/blogs/introducing-saaras-v4
- https://huggingface.co/balasriharsha/dragonfly

### Google Gemini transcription

Google's December 2026 evaluation methodology PDF does publish Hindi FLEURS i18n results: **Gemini Transcribe 1 batch 6.09% WER** and **Gemini Transcribe Live 1 streaming 6.36% WER**. The same table reports Hindi as hi-IN. Those are the strongest public Hindi FLEURS targets in this comparison, but the published evaluation is not the exact 200-item subset and scoring boundary used by this repository, so it is a target reference, not a direct head-to-head score.

The current model card distinguishes batch audio up to eight hours, with timestamps and diarization for up to eight speakers on shorter recordings, from a live streaming model for continuous audio and 8 kHz telephony. Both support many languages; the card states 93 languages for batch and 88 for live. Documentation also describes language detection, diarization, word-level timestamps, smart transcription and custom vocabulary biasing.

Official references:
- https://deepmind.google/models/evals-methodology/gemini-transcribe-1/
- https://deepmind.google/models/model-cards/gemini-transcribe-1/
- https://docs.cloud.google.com/gemini/platform/models/gemini/3-5-transcribe
- https://docs.cloud.google.com/gemini/platform/models/live-api

### SraVaani 1.5

Project Vaani's current model page reports a ~458M FastConformer hybrid TDT-CTC model, 67 Indian languages/dialects, about 940 MB FP16 and a 9.61% best Hindi FLEURS WER. The Hugging Face repository is gated: access requires accepting its conditions. This is the most relevant next open-weight Hindi reference, but the published 9.61% must not be treated as our own same-split, same-normalization measurement. The official model card is explicit about the access gate and model details.

References:
- https://vaani.iisc.ac.in/models
- https://huggingface.co/ARTPARK-IISc/SraVaani-1.5

A direct SraVaani 1.5 experiment can proceed only after an authorized account accepts the current terms and the repository grants access. This workflow must not bypass gating.

## Competitive gap and execution strategy

The best measured local open CPU teacher is currently SraVaani 1.0 Q5 at 10.72% WER. The online/offline streaming cascade is 11.88% WER, with an estimated 656 ms p50 first token at 320 ms audio chunks. Against public reference targets, this remains about 4.6 absolute WER points behind Gemini Transcribe 1's 6.09% Hindi FLEURS result, and the measured first-token estimate is much slower than Saaras V4's vendor-reported <150 ms. These comparisons cross evaluation setups; the next step is to run the competitors or obtain comparable outputs on the exact local holdout before declaring a win or loss.

The project must now improve in three different ways:

1. **Accuracy:** move from random-init CTC to a pretrained acoustic encoder, use the three independent teacher families (Whisper sequence-to-sequence, IndicConformer CTC, SraVaani FastConformer-TDT) to create train-only consensus labels, and fine-tune with human labels weighted 1.0 and consensus labels capped at 0.25. The new trainer is \`research/teacher_student/train_xlsr_ctc_student.py\`. The first pilot is one epoch, two CPU threads, two unfrozen encoder blocks, and a bounded number of batches. It is a viability test; do not treat it as the final architecture.
2. **Fast stable streaming:** preserve the online Zipformer/Transducer path, persist transducer state across chunks, keep inference out of the ASGI event loop, and use SQLite worker leases to prevent two workers from owning one session. The 320 ms profile is the better current first-token latency candidate; the 640 ms profile is a possible accuracy/compute tradeoff. Final offline refinement is optional and its latency must remain visible.
3. **Edge efficiency:** evaluate INT8/FP16 and model distillation only after the high-quality student converges. Measure p50/p95 first-token, partial/final, end-of-utterance refinement, RTF, peak RSS and cold-start/model-load separately. Compare on the same exact audio IDs and CPU machine.

The primary architecture hypothesis after XLS-R transfer learning is a multi-rate Conformer/Zipformer-inspired encoder, a CTC head for stable alignment, and a streaming Transducer/TDT-style head with cached chunk state. This is a research hypothesis, not a measured winner. A future smaller student should be distilled from the best verified teacher ensemble and trained on more licensed Hindi speech; not simply quantized from a weak checkpoint.

## Immediate release gates

- **Pilot:** XLS-R student can train, save a reproducible adapter and produce complete held-out FLEURS and Common Voice reports without test leakage.
- **Accuracy gate:** improve on SraVaani Q5's 10.72% WER on the exact same 200-clip FLEURS set, then confirm on separate held-out Common Voice and spontaneous/noisy speech.
- **Streaming gate:** report first partial and stable final latency with actual real-time-paced audio, not only feed-all-chunks-as-fast-as-possible timing.
- **Deployment gate:** test concurrent sessions, client reconnect, worker restart, memory limits, CPU saturation and end-to-end WSS latency.
- **Release gate:** demonstrate each supported language independently; do not claim all-India coverage from Hindi metrics.

## Current status

The XLS-R training workflow is currently in its test-and-dependency repair phase. The previous attempt failed because the combined workflow invoked serving tests without installing FastAPI. The newest run includes FastAPI/Uvicorn. No XLS-R checkpoint or WER/CER exists yet.

The older three-teacher run is stale and remains at the teacher-inference step. Do not report it as a completed model experiment. The latest workflow has a dedicated concurrency group for the XLS-R student so it is no longer intentionally serialized behind that stale attempt.
