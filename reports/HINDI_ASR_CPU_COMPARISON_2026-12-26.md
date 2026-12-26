# Hindi ASR CPU comparison — 26 December 2026

## Executive result

Three contemporary open CPU-capable systems have now been benchmarked independently in GitHub Actions on the same pinned 200-recording Hindi FLEURS test subset:

- **SraVaani 1.0 Q5_K_M:** 10.7171% WER / 6.5443% CER.
- SraVaani 1.0 Q8_0: 10.7171% WER / 6.5703% CER.
- IndicConformer Hindi INT8 ONNX: 11.7612% WER / 7.3321% CER.
- Qwen3-ASR 0.6B-hf, FP32: 18.6958% WER / 13.3916% CER.

SraVaani 1.0 Q5_K_M is now the strongest directly measured open CPU reference in this branch. It is an unofficial community quantization of ARTPARK-IISc's FastConformer-TDT model, not a SOVEREIGN-trained model. SOVEREIGN v0.24's independently trained random-init student remains far behind.

## Test identity

Both runs use:
- Dataset: `google/fleurs`, config `hi_in`.
- Dataset revision: `70bb2e84b976b7e960aa89f1c648e09c59f894dd`.
- Test records: exactly 200.
- Newline-joined ordered sample-ID SHA-256: `8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911`.
- Exact shared SOVEREIGN evaluator, same reference transcripts and WER/CER normalization.
- Complete coverage: 200/200, no missing predictions, no unknown prediction IDs for both runs.
- Audio duration: approximately 0.6625 hours.

## Measured comparison

| System | WER ↓ | CER ↓ | Model footprint | Peak process RAM | CPU result |
|---|---:|---:|---:|---:|---|
| SOVEREIGN v0.24 SvaraGrid Dense CTC | 89.8542% | 66.2136% | 2.399 MiB | Not recorded in comparable form | 200/200 |
| Kalam-tiny | 16.96% | 11.82% | 43.41 MiB | Not recorded here | Prior direct run |
| Whisper-small-Hindi | 20.02% | 11.80% | 241.7M parameters; weight footprint not captured in that report | Not recorded here | Prior direct run |
| Qwen3-ASR 0.6B-hf (FP32) | 18.6958% | 13.3916% | 1,503.354 MiB | 5,188.223 MiB | 2 threads; overall RTF 1.0729 |
| **SraVaani 1.0 Q5_K_M** | **10.7171%** | **6.5443%** | **370.802 MiB** | **810.508 MiB** | 2 threads; overall RTF **0.04732** |
| SraVaani 1.0 Q8_0 | 10.7171% | 6.5703% | 500.036 MiB | 938.570 MiB | 2 threads; overall RTF 0.06995 |
| **IndicConformer Hindi INT8 ONNX** | **11.7612%** | **7.3321%** | **131.14 MiB** | **699.406 MiB** | 2 threads; overall RTF 0.07039 |

Lower WER/CER is better. SOVEREIGN v0.24 has only 622,965 parameters. Qwen's model repository calls the checkpoint 0.6B; its measured files were approximately 1.47 GiB on disk and its process peak RSS approximately 5.07 GiB.

## Detailed new CPU measurements

### IndicConformer INT8 ONNX

- Run: [51903011137](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51903011137)
- Model: `daxpatel235/sherpa-onnx-indicconformer-hi-ctc-int8`
- Revision: `a8ffc1367991f55519533c4f83f5bc383a7a35a4`
- Model card declares MIT; base model is `ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large`.
- WER 11.7612%; CER 7.3321%; 597 word errors / 5,076 reference words; 847 grapheme errors / 11,552 reference graphemes.
- p50 latency 769.207 ms; p95 latency 1,495.827 ms; RTF 0.070391.
- Footprint 131.14 MiB; process peak RSS 699.406 MiB.
- INT8 ONNX, sherpa-onnx CPU, two threads, zero inference failures.
- Timing includes FLAC read, audio validation, sherpa-onnx frontend, model inference and greedy CTC decoding; excludes model/process startup.
- Artifact: `sovereign-indicconformer-hi-int8-fleurs-cpu`, ID `17894730957`, SHA-256 `57c53a7e78183d43a339c5ad392b095063846aac778f99acc6da03788062bf6c`.

### Qwen3-ASR 0.6B-hf

- Run: [51899133769](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51899133769)
- Model: `Qwen/Qwen3-ASR-0.6B-hf`
- Revision: `7f1569a48a89f3e3f4dc3a5c9d28bddd903bc76c)
- Model card declares Apache-2.0.
- WER 18.6958%; CER 13.3916%; 949 word errors / 5,076 reference words; 1,547 grapheme errors / 11,552 reference graphemes.
- p50 latency 11,853.533 ms; p95 latency 21,668.335 ms; RTF 1.072867.
- Footprint 1,503.354 MiB; process peak RSS 5,188.223 MiB.
- FP32, native Transformers, CPU, two threads, zero inference failures.
- Timing includes FLAC read, resampling, log-mel feature generation and model forward; excludes process startup and CSV writing.
- Artifact: `sovereign-qwen3-asr-0-6b-fleurs-cpu`, ID `17894980476`.
- Test manifest ordered sample-ID SHA-256 equals the IndicConformer run: `8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911`.

The two CPU latency measurements have different documented timing boundaries and different frontends. Treat the WER/CER comparison as controlled by the same test IDs and evaluator; treat latency as indicative only until both systems are wrapped in the same timing harness.

## Prior baselines and caveats

Kalam-tiny and Whisper-small-Hindi figures above are from earlier direct runs on the same 200-recording FLEURS test subset. Kalam-tiny's weights are declared CC-BY-NC-4.0, so they are not an unrestricted commercial teacher. Whisper-small-Hindi's model card declares Apache-2.0, but upstream training data/attribution obligations still require review before redistribution or distillation.

Publisher-reported metrics are not mixed into this table. For example, a multi-language average or a publisher-reported Hindi score from a different test protocol is not comparable to these directly measured same-ID Hindi scores.

## Decisions

1. **Best measured quality/latency candidate:** SraVaani 1.0 Q5_K_M now leads on WER/CER among measured systems on this fixed subset and has the best measured per-clip latency/RTF. It consumes more RAM and model storage than IndicConformer.
2. **Smallest high-quality reference:** retain IndicConformer INT8 as the smaller-memory alternative at 131.14 MiB model size and 699.406 MiB process peak RSS.
3. **SOVEREIGN student:** do not rebrand or silently ship either third-party checkpoint as SOVEREIGN. Use them as teachers/reference models only after source and training-data rights review.
4. **Distillation:** use at least three independent teacher families where licensing and data terms permit (Whisper, IndicConformer and SraVaani 1.0), preserve human references, and pseudo-label only training-side unlabelled audio. Teacher agreement is an unreliable proxy unless calibrated against a separate human-labelled calibration set.
5. **Student architecture:** move beyond the current 623k-parameter random-init dense CTC model. Start from pretrained acoustic representations, test a multi-rate Conformer/Zipformer-like encoder with CTC plus a genuine RNN-T/TDT streaming head, and measure model scaling rather than assuming it wins.
6. **Streaming:** the SraVaani benchmark used a batch C++ CLI. The new session wrapper has sequence-safe chunking and restart recovery but re-decodes partials through an offline backend; native cached-state streaming remains a release requirement.
7. **CPU product gate:** record WER, CER, model bytes, peak RSS, p50/p95 latency, first-token latency, end-to-end RTF, cold-start, concurrency and quantization loss on the same hardware/timing harness. Keep an accuracy-first reference and a lower-memory edge variant.
8. **Evaluation integrity:** FLEURS public manifests do not expose row-level speaker IDs. Speaker independence must remain unknown unless actual IDs are made available. Exact audio hashes, split boundaries and speaker provenance must be recorded separately.

## Scope

These results cover Hindi read speech on a small pinned FLEURS subset. They say nothing yet about noisy or spontaneous Hindi, regional and non-native accents, code-switching, streaming, diarization, TTS, translation, multilingual coverage, or performance across all world speech models. No system has been shown to outperform every model in the world.


## SraVaani 1.0 GGUF — completed direct benchmark

Run: [51905701312](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905701312). The corrected source-build workflow completed successfully, including both Q8_0 and Q5_K_M on the exact same 200 sample IDs.

| Variant | WER ↓ | CER ↓ | Model size | Peak RSS | p50 | p95 | Overall RTF |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Q5_K_M** | **10.7171%** | **6.5443%** | **370.802 MiB** | **810.508 MiB** | **531.0 ms** | **947.8 ms** | **0.047321** |
| Q8_0 | 10.7171% | 6.5703% | 500.036 MiB | 938.570 MiB | 781.2 ms | 1,404.3 ms | 0.069950 |

Q5_K_M retained the Q8_0 WER, slightly improved CER and reduced model file size by 25.84%, process peak RSS by 13.64%, p50 latency by 30.97% and overall RTF by 32.77%. It is the preferred SraVaani 1.0 CPU conversion in this experiment.

The conversion card says punctuation is omitted and numbers are rendered as words, which can affect written-reference WER. Its published 7.8% Hindi FLEURS result was a nine-clip phone spot-check, not this result. The full benchmark report contains all hashes, per-clip predictions and runtime details: [SraVaani 1.0 CPU results](SRAVAANI_1_0_GGUF_CPU_RESULTS_2026-12-26.md).

## What the competitor references mean

- Sarvam's September 25, 2026 Saaras V4 announcement describes an audio encoder with a 3B in-house hybrid state-space decoder, five output formats and low-latency streaming with a vendor-claimed first token below 150 ms. The announcement reports broad Indian-language benchmark strength but does not provide an independently reproduced same-200-clip result in this project.
- Google's December 2026 Gemini Transcribe 1 model card reports Hindi FLEURS WER 6.36% in streaming and 6.09% in batch. Google also describes a distinct live streaming model, 93 languages for batch and 88 for live, and batch audio up to eight hours. These are Google-reported figures using its evaluation protocol, not the exact SOVEREIGN 200-recording sample-ID sequence.
- Consequently, the 10.7171% SraVaani score is the strongest local open baseline measured here, but it is **not evidence of beating Sarvam or Gemini**. A fair direct vendor comparison requires the same audio IDs, transcript mode, normalization, language settings and timing boundary.

