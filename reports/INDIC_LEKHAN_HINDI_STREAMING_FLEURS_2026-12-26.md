# Indic-Lekhan Hindi streaming benchmark — fixed FLEURS CPU subset

Date: 26 December 2026  
Run: [51911315072](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51911315072)  
Artifact: \`sovereign-indic-lekhan-hindi-streaming-fleurs\`, ID \`17898045793\`  
Model: \`Henil1/indic-lekhan\`, revision \`d13a34654cf84f5db266d3e36737f9f22e1183f4\`  
License declared by model card: CC-BY-4.0  
Architecture: 25.8M-parameter icefall Zipformer causal streaming Transducer, Hindi/Tamil/Telugu/Urdu.  
Runtime: sherpa-onnx OnlineRecognizer, CPU, two threads.  
Dataset: Google FLEURS Hindi \`hi_in\`, revision \`70bb2e84b976b7e960aa89f1c648e09c59f894dd\`, exactly 200 IDs in order, SHA-256 \`8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911\`.

## Measured results

| Metric | 320 ms chunks | 640 ms chunks |
|---|---:|---:|
| WER | 24.7242% | **23.6210%** |
| CER | 17.1572% | **16.0405%** |
| INT8 model files | 27.138 MiB | 27.137 MiB |
| Process peak RSS | 142.652 MiB | 156.605 MiB |
| First partial decode compute p50 | 15.544 ms | 23.884 ms |
| First partial decode compute p95 | 17.006 ms | 26.123 ms |
| Estimated first-token p50 | **335.5 ms** | 663.9 ms |
| Estimated first-token p95 | 337.0 ms | 666.1 ms |
| Final flush p50 | 43.34 ms | 42.56 ms |
| Final flush p95 | 56.99 ms | 46.75 ms |
| Clip compute RTF | 0.04935 | **0.03754** |
| Failed/empty predictions | 0/200 | 0/200 |

The first partial decode compute is measured after the first complete chunk is available. Estimated first-token timing adds the configured chunk accumulation duration (320 or 640 ms); it excludes client buffering, network transit and server queue time. It is not an end-to-end deployed latency measurement.

## Interpretation

- The 640 ms configuration is the stronger online choice on this read-speech subset: lower WER/CER and lower overall compute RTF, with an estimated first token about 664 ms.
- The 320 ms configuration emits earlier, with an estimated first token about 336 ms, but WER is about 1.10 percentage points worse than the 640 ms configuration.
- At roughly 27 MiB model size and 143–157 MiB process peak RSS, this is a compact real online transducer path.
- Its 23.62% WER is not competitive with the offline IndicConformer INT8 11.76% or SraVaani Q5 10.72% results on the same references. It is a streaming front-end candidate, not a standalone final-transcript replacement.
- These are third-party pretrained weights, not a SOVEREIGN-trained model.

## Product direction

Use the online Zipformer for immediate partial text, then refine the final utterance with a stronger offline IndicConformer or SraVaani recognizer. Return both the online partial/final and the refined final, with separate measurements for first-token, endpoint finalization and offline refinement. The combined cascade needs its own measurement before any end-to-end quality or latency claim.

## Attribution and licence

Attribute \`Henil1/indic-lekhan\` and its upstream AI4Bharat IndicVoices, Kathbath and Shrutilipi datasets in accordance with the CC-BY-4.0 card. Review the exact upstream dataset terms and checkpoint provenance before redistribution or commercial deployment. The benchmark artifact contains predictions, hashes, reports and manifests, not raw audio or model weights.
