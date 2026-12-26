# SraVaani 1.0 GGUF — Hindi FLEURS CPU results

Date: 26 December 2026  
Workflow: [51905701312](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905701312)  
Artifact: \`sovereign-sravaani-1-0-gguf-hindi-fleurs-cpu\` (ID \`17896120549\`)  
Artifact SHA-256: \`1a7faa09079be89607de8703a5a757f33be190a09835fc8ccb2664bbfa009c21\`

## Executive result

**SraVaani 1.0 Q5_K_M is the best currently measured Hindi CPU reference in this repository** on the pinned 200-clip FLEURS test subset:

- WER: **10.7171%**
- CER: **6.5443%**
- Model file: **370.802 MiB**
- Peak process RSS: **810.508 MiB**
- p50 model inference latency: **531.0 ms**
- p95 model inference latency: **947.8 ms**
- Overall real-time factor: **0.047321** (about 21.1× faster than audio duration under this timing boundary)
- Inference failures: **0/200**

This is a third-party quantized community conversion of ARTPARK-IISc weights. It is a benchmark reference/teacher, **not a SOVEREIGN-trained checkpoint**.

## Reproducibility and evaluation set

- GGUF repository: \`V3SPER/sravaani-1.0-gguf\`
- GGUF repository revision: \`28989d6c7e9dea41d41b234a5afada7aa6db82c9\`
- Base model: \`ARTPARK-IISc/SraVaani-1.0\`
- Base revision: \`a7254684e699e464fb70d10ad301e28fa0330cad\`
- Architecture: FastConformer-TDT, approximately 443.62M parameters according to the publisher.
- Model card declares MIT; this is an unofficial conversion. Retain ARTPARK-IISc / SPIRE Lab attribution and check upstream data conditions before redistribution.
- Runtime: \`transcribe.cpp v0.5.2\`, source commit \`af4ea6d44ebf23ab6b70b6d698b8bb50d2ec3982\`.
- CLI SHA-256: \`3e77eb6950d8230be94150ea0306a280f736e4c9eba769b821ba25a248d9fc33\`.
- CPU only, two threads.
- Dataset: Google FLEURS Hindi \`hi_in\`, pinned revision \`70bb2e84b976b7e960aa89f1c648e09c59f894dd\`.
- Exactly 200 recordings, ordered sample-ID SHA-256 \`8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911\`.
- 200/200 predictions, zero missing IDs, zero unknown IDs, zero empty outputs, zero inference errors.
- Audio duration: 2,385.06 seconds (0.66252 hours).

The exact test sample sequence and shared SOVEREIGN evaluator match the IndicConformer and Qwen runs. Speaker independence is not verified because the accessible FLEURS rows expose split sentinels, not row-level speaker identities.

## Quantization comparison

| Variant | WER ↓ | CER ↓ | Model size | Peak RSS | p50 | p95 | Overall RTF |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Q5_K_M** | **10.7171%** | **6.5443%** | **370.802 MiB** | **810.508 MiB** | **531.0 ms** | **947.8 ms** | **0.047321** |
| Q8_0 | 10.7171% | 6.5703% | 500.036 MiB | 938.570 MiB | 781.2 ms | 1,404.3 ms | 0.069950 |

Q5_K_M preserved the same WER as Q8_0, had slightly lower measured CER, and reduced model file size by 25.84%, peak RSS by 13.64%, p50 latency by 30.97%, and overall RTF by 32.77%. **Q5_K_M is therefore the preferred SraVaani 1.0 CPU quantization in this experiment.**

## Comparison against previous same-ID baselines

| Model | WER ↓ | CER ↓ | Model size | Peak RSS | p50 latency |
|---|---:|---:|---:|---:|---:|
| **SraVaani 1.0 Q5_K_M** | **10.7171%** | **6.5443%** | 370.802 MiB | 810.508 MiB | 531.0 ms |
| SraVaani 1.0 Q8_0 | 10.7171% | 6.5703% | 500.036 MiB | 938.570 MiB | 781.2 ms |
| IndicConformer Hindi INT8 ONNX | 11.7612% | 7.3321% | 131.14 MiB | 699.406 MiB | 769.207 ms |
| Kalam-tiny | 16.96% | 11.82% | 43.41 MiB | not captured comparably | not captured comparably |
| Qwen3-ASR 0.6B-hf FP32 | 18.6958% | 13.3916% | 1,503.354 MiB | 5,188.223 MiB | 11,853.533 ms |
| Whisper-small-Hindi | 20.02% | 11.80% | not captured comparably | not captured comparably | not captured comparably |
| SOVEREIGN v0.24 random-init SvaraGrid CTC | 89.8542% | 66.2136% | 2.399 MiB | not captured comparably | 15.03 ms |

Compared with IndicConformer, Q5_K_M reduces WER by 1.0441 percentage points (8.88% relative), CER by 0.7878 points (10.74% relative), and p50 inference latency by about 31%. It uses a larger model and higher peak RSS, so IndicConformer remains the smaller-memory option. Timing boundaries differ slightly by backend; WER/CER comparison is stronger than latency comparison until all runtimes are placed behind one timing harness.

## Limitations that matter

1. The conversion card says the model omits punctuation and writes numbers as words. This can influence WER/CER against written references.
2. The publisher's 7.8% Hindi FLEURS figure refers to a nine-clip phone spot-check, not this 200-clip test. The measured 10.7171% result above is the reproducible result for this run.
3. This is read speech on one language and one test subset. It does not establish noisy, spontaneous, code-switched or conversational quality.
4. A third-party teacher result is not a SOVEREIGN model result.
5. It does not show that SOVEREIGN beats Sarvam Saaras V4 or Gemini Transcribe 1. Public vendor results use different test protocols and remain better targets.

## Decision

1. Keep SraVaani 1.0 Q5_K_M as the current best open CPU Hindi teacher/reference in this branch.
2. Add it as a third teacher candidate alongside Whisper and IndicConformer. A 3-teacher agreement/medoid selector should be evaluated on training-only audio; agreement is still not proof of correctness.
3. Build the next student around pretrained acoustic representations and substantially more permitted human-labelled Hindi data. The current 623k-parameter random-init model is not a credible path to frontier ASR.
4. Keep an accuracy-first reference and a separate edge deployment profile. Do not force the 370 MiB teacher into a tiny RAM target without measuring the accuracy loss.
5. Do not claim streaming from the batch GGUF CLI. The serving wrapper currently emits re-decoded partials from an offline CTC backend; a native stateful streaming encoder is still required.

## Files and model checksums

- Q5_K_M SHA-256: \`5d0214e174bdf30a8f67286e5beea625d2e80f636587c2d64695ea1b8812f778\`.
- Q8_0 SHA-256: \`4d5a80ac254fcd523a27de0e60df2d10dd049b425c2114a6fa12eeb824a4b853\`.
- Ordered FLEURS test sequence SHA-256: \`8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911\`.
- The artifact contains predictions, per-variant reports, runtime JSONL, CLI logs, FLEURS manifest and pinned model metadata; no raw audio or model weights are included.
