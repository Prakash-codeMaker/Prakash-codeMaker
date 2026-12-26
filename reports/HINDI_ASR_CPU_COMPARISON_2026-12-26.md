# Hindi ASR CPU comparison — 26 December 2026

## Executive result

Two contemporary open CPU-capable systems were benchmarked independently in GitHub Actions on the same pinned 200-recording Hindi FLEURS test subset:

- IndicConformer Hindi INT8 ONNX: 11.7612% WER / 7.3321% CER.
- Qwen3-ASR 0.6B-hf, FP32: 18.6958% WER / 13.3916% CER.

IndicConformer is the strongest of the systems measured by this project on this exact test subset so far. It is not a SOVEREIGN-trained model; it is a community INT8 conversion of an MIT AI4Bharat IndicConformer checkpoint. SOVEREIGN's own random-initialized v0.24 student remains far behind.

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

1. **Best measured quality/CPU candidate:** retain IndicConformer INT8 as the current Hindi offline reference. It delivers the strongest direct WER/CER result of the systems benchmarked so far while using a much smaller footprint and RAM budget than Qwen FP32.
2. **SOVEREIGN student:** do not rebrand or silently ship the third-party checkpoint as SOVEREIGN. Use it as a teacher/reference only after source and training-data rights review.
3. **Distillation:** first obtain correct, labelled development references for teacher calibration; confidence filters alone do not certify pseudo-label accuracy. Use at least two independent permissible teacher families where possible, preserve human references, and only pseudo-label training-only unlabelled audio.
4. **Student architecture:** use the 131 MiB Conformer as the quality reference, then test an efficient multi-rate Conformer/Zipformer-inspired student with CTC plus optional streaming transducer/TDT heads. Do not assume a smaller student can retain teacher quality.
5. **CPU product gate:** record WER, CER, model bytes, peak RSS, p50/p95 latency, RTF, cold-start, and quantization loss on the same hardware and same timing harness. The desired fully offline target must be specified as a measurable RAM/latency/quality envelope.
6. **Evaluation integrity:** FLEURS public manifests do not expose row-level speaker IDs. Speaker independence must remain unknown unless actual IDs are made available. Exact audio hashes, split boundaries and speaker provenance must be recorded separately.

## Scope

These results cover Hindi read speech on a small pinned FLEURS subset. They say nothing yet about noisy or spontaneous Hindi, regional and non-native accents, code-switching, streaming, diarization, TTS, translation, multilingual coverage, or performance across all world speech models. No system has been shown to outperform every model in the world.
