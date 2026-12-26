# Hindi IndicConformer INT8 CPU benchmark — 26 December 2026

## Result

Run [51903011137](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51903011137) completed successfully on CPU. It evaluated every item in the same pinned 200-clip Hindi FLEURS test subset used by the SOVEREIGN v0.24 benchmark.

| Metric | Measured result |
|---|---:|
| Dataset | Google FLEURS `hi_in`, revision `70bb2e84b976b7e960aa89f1c648e09c59f894dd` |
| Test coverage | 200 / 200; no missing predictions |
| Word error rate (WER) | **11.7612%** |
| Character error rate (CER) | **7.3321%** |
| Word errors / reference words | 597 / 5,076 |
| Character errors / reference graphemes | 847 / 11,552 |
| Model size (ONNX + tokens) | 131.14 MiB |
| Peak process RSS | 699.41 MiB |
| CPU | 2 threads |
| Precision / runtime | INT8 ONNX / sherpa-onnx CPU |
| Overall real-time factor | 0.07039 |
| Median per-clip latency | 769.207 ms |
| p95 per-clip latency | 1,495.827 ms |
| Inference failures | 0 |

The run's full report and per-clip predictions are in GitHub artifact `sovereign-indicconformer-hi-int8-fleurs-cpu` (artifact ID `17894730957`, SHA-256 `57c53a7e78183d43a339c5ad392b095063846aac778f99acc6da03788062bf6c`). The test sample IDs were independently compared against the v0.24 artifact: both manifests contain the same 200 IDs in the same order; SHA-256 of the newline-joined ID sequence is `8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911`.

## Exact model identity

- Model repository: `daxpatel235/sherpa-onnx-indicconformer-hi-ctc-int8`
- Pinned revision: `a8ffc1367991f55519533c4f83f5bc383a7a35a4`
- Model-card licence declaration: MIT
- Base model: `ai4bharat/indicconformer_stt_hi_hybrid_ctc_rnnt_large` (MIT)
- Export: Hindi-only CTC branch, INT8 ONNX; no retraining performed in this benchmark.
- ONNX SHA-256: `00da0b531b40ca5e85047d228be4737d3d2b2a7c3b02cb47b43c74a512a7db3e`
- Token file SHA-256: `152e58dc9469feb8f74fb006245616ad7cd91b3f7a5ace72ec53f970db10c981`

This is a third-party format conversion of an existing MIT checkpoint, not SOVEREIGN's own model and not an original model trained by this project.

## Comparison against existing same-subset results

| System | WER | CER | Footprint | Notes |
|---|---:|---:|---:|---|
| SOVEREIGN v0.24 | 89.8542% | 66.2136% | 2.399 MiB | Random-init dense CTC student |
| Kalam-tiny | 16.96% | 11.82% | 43.41 MiB | Previously measured on the same 200 clips |
| Whisper-small-Hindi | 20.02% | 11.80% | Not recorded here | Previously measured on the same 200 clips |
| **IndicConformer Hindi INT8** | **11.7612%** | **7.3321%** | **131.14 MB** | This run, same ordered 200-clip IDs |

Lower WER/CER is better. Relative to the previous baselines, the measured IndicConformer export has lower WER and CER than Kalam-tiny and Whisper-small-Hindi on this test subset. It is dramatically more accurate than SOVEREIGN v0.24, but uses a much larger footprint and memory budget than our compact student.

The p50/p95 latency boundary for this run includes FLAC read, audio validation, sherpa-onnx frontend, model inference and greedy CTC decode; it excludes model/process startup. Do not compare its per-clip latency to another benchmark unless the same timing boundary is used.

## Evaluation limitations

- FLEURS test contains 200 clips / approximately 0.663 hours. It is a useful controlled read-speech benchmark, not a comprehensive measure of noisy, spontaneous, conversational, accented or code-switched Hindi.
- The public export has no per-row speaker identifiers in the manifest. `speakers_evaluated=1` in the shared evaluator is a split-sentinel artefact, not evidence that the test set contains one actual speaker. Speaker-cluster confidence intervals are unavailable.
- The report has no bootstrap confidence interval. Do not interpret small WER differences as statistically significant.
- The model card and MIT licence are source-repository declarations; the report preserves the exact model revision and binary hashes for reproducibility.
- This benchmark is for offline CPU ASR. It does not benchmark transcription timestamps, diarization, streaming latency, TTS, translation or hosted Gemini/Sarvam services.

## Engineering decision

1. Keep this INT8 IndicConformer export as the current strongest independently measured open Hindi CPU reference in this project.
2. Do not replace the SOVEREIGN product model with a third-party model and call that SOVEREIGN. Use it as a quality teacher/reference and preserve its licence and attribution.
3. Compare the forthcoming v0.25 student against this exact checkpoint on the same audio and evaluator. Any attempt to distil its outputs must use training-only audio, retain provenance and avoid using the sealed FLEURS or Common Voice test references.
4. Prioritise quality before shrinking: measure the accuracy/latency/memory curve, then distil and quantise with a held-out regression gate.
5. Keep claims language- and task-specific. This result is strong Hindi read-speech evidence, not proof of beating every speech model worldwide.
