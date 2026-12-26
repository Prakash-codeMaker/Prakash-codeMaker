# Next Hindi ASR teacher candidates — 26 December 2026

This shortlist is for reproducible CPU-first Hindi evaluation. Published model-card WER values are hypotheses for candidate selection, not our benchmark results.

## Priority 1 — SraVaani 1.5 (official, gated)

- Publisher: ARTPARK-IISc / Project Vaani.
- Architecture: FastConformer encoder with hybrid TDT–CTC decoder.
- Parameters: approximately 458M.
- Languages: official Project Vaani page currently lists 67 Indian languages and dialects.
- Model-card licence declaration: MIT.
- Published best Hindi FLEURS WER: 9.61% (publisher-reported; not independently reproduced in this project).
- FP16 checkpoint: approximately 940 MB.
- Access: Hugging Face page is gated; the account holder must accept the access condition before weights can be fetched.
- Sources: https://vaani.iisc.ac.in/models and https://huggingface.co/ARTPARK-IISc/SraVaani-1.5

**Decision:** highest priority quality reference, but no claim until a same-ID 200-clip FLEURS CPU run is completed. The official inference path includes custom model code; inspect and pin the exact revision and dependencies before execution.

## Priority 2 — SraVaani 1.0 GGUF CPU conversion (community conversion)

- Base model: ARTPARK-IISc/SraVaani-1.0, FastConformer-TDT, approximately 430M parameters.
- Official Vaani model page reports 10.9% Hindi FLEURS WER for SraVaani 1.0; this is not our direct measurement.
- Community conversion: Henil1/Sravaani-1.0-GGUF, compatible with `parakeet.cpp`.
- Published quantized options: Q8_0 approximately 660 MB, Q4_K approximately 471 MB; F16 approximately 1,016 MB.
- The model card says CPU inference can run using a standalone C++ CLI without Python, PyTorch, NeMo or ONNX Runtime; use the TDT decoder and 16 kHz mono WAV.
- Licence is declared MIT and inherited from the base model; verify the exact source revision, file hash and bundled conversion provenance before benchmarking or redistribution.
- Sources: https://huggingface.co/Henil1/Sravaani-1.0-GGUF and https://vaani.iisc.ac.in/models/sravaani

**Decision:** benchmark Q8_0 first, then Q4_K on the same test set to measure the accuracy/footprint trade-off. Confirm current `parakeet.cpp` CLI compatibility with this exact GGUF revision.

## Priority 2A — SraVaani 1.0 GGUF (public CPU conversion; benchmark completed)

- Model repository: `V3SPER/sravaani-1.0-gguf`; source model: `ARTPARK-IISc/SraVaani-1.0`.
- Publisher describes a FastConformer-TDT model with roughly 443.62M parameters and 65 Indian languages/dialects.
- Model card declares MIT; it is an unofficial conversion. Retain ARTPARK-IISc/SPIRE Lab attribution and inspect upstream data conditions before redistribution.
- Candidate quantizations: Q8_0 (524,326,080 bytes; SHA-256 `4d5a80ac254fcd523a27de0e60df2d10dd049b425c2114a6fa12eeb824a4b853`) and Q5_K_M (388,814,016 bytes; SHA-256 `5d0214e174bdf30a8f67286e5beea625d2e80f636587c2d64695ea1b8812f778`).
- Publisher says no language hint is required; it detects the language. It also says output is unpunctuated and writes numbers as words, which can affect WER against written references.
- The publisher's 7.8% Hindi FLEURS figure is a 9-clip phone spot-check, not a 200-clip comparable result.
- Runtime pinned to `transcribe.cpp v0.5.2`, built from source commit `af4ea6d44ebf23ab6b70b6d698b8bb50d2ec3982`. The workflow runs Q8_0 and Q5_K_M on the same ordered 200 FLEURS test recordings as the IndicConformer and Qwen benchmarks.
- Completed direct run: [51905701312](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905701312), successful on the exact 200 ordered FLEURS Hindi sample IDs used by the SOVEREIGN comparisons.
- Q5_K_M measured 10.7171% WER / 6.5443% CER, 370.802 MiB model, 810.508 MiB process peak RSS, p50 531.0 ms, p95 947.8 ms, RTF 0.047321, 0/200 failures.
- Q8_0 measured 10.7171% / 6.5703%, 500.036 MiB model, 938.570 MiB peak RSS, p50 781.2 ms, p95 1,404.3 ms, RTF 0.069950, 0/200 failures.
- Q5 is preferred: same WER, slightly better CER and lower file size, RSS and latency. See [full reproducible result](reports/SRAVAANI_1_0_GGUF_CPU_RESULTS_2026-12-26.md).
- This is an unofficial third-party conversion/quantization of ARTPARK-IISc weights and is not a SOVEREIGN model. The card's output omits punctuation and writes numbers as words; interpret written-reference WER accordingly.
- Sources: [GGUF model card](https://huggingface.co/V3SPER/sravaani-1.0-gguf), [transcribe.cpp v0.5.2 source](https://github.com/handy-computer/transcribe.cpp/tree/v0.5.2).

## Priority 3 — Maya Transcribe (Hindi/Hinglish fine-tune)

- Model: `maya-research/maya-transcribe`.
- Hugging Face metadata: Apache-2.0 declaration; 782.4M parameters; Qwen3-ASR architecture; fine-tuned from Qwen/Qwen3-ASR-0.6B-hf.
- Language focus: Hindi and English code-switching; model card says native Devanagari and mixed-script modes.
- Sources: https://huggingface.co/maya-research/maya-transcribe

**Decision:** useful secondary test for Hinglish/code-switching and natural speech; not presumed stronger than base Qwen or IndicConformer.

## Exploratory — packed ternary Hindi Qwen derivative

- Model: `yassssniw/penut-asr-hi-v0`.
- Model card describes a 1.58-bit packed Qwen3-ASR derivative, approximately 144 MB, targeting Hindi/Hinglish and Devanagari-only output.
- Custom base-3 packing and loader are required; not a standard Transformers checkpoint.
- Source: https://huggingface.co/yassssniw/penut-asr-hi-v0

**Decision:** keep as an exploratory edge-runtime candidate only. Require code audit, source revision, weight hashes, license verification, and the same full WER/CER/latency/RAM benchmark before considering it a deployment option.

## Benchmark gate for all candidates

1. Exact immutable model commit and SHA-256 of every checkpoint/tokenizer asset.
2. Identical pinned FLEURS Hindi test sample IDs and SOVEREIGN evaluator.
3. Complete prediction coverage; no hidden missing or empty outputs.
4. Report WER, CER, normalized WER, script-preservation errors, model size, process peak RSS, cold-start and warm p50/p95 latency, overall real-time factor, and CPU thread count.
5. Run a separate spontaneous/noisy and code-switched Hindi evaluation after the read-speech benchmark. Never tune on the final sealed test set.
6. Review model code, model licence, training-data provenance and attribution obligations separately. A permissive weight licence does not prove that all upstream datasets or redistribution practices are unrestricted.

## Current project position

The current best independently measured open Hindi CPU result in this branch is SraVaani 1.0 Q5_K_M at 10.7171% WER / 6.5443% CER on the pinned 200-clip FLEURS subset; IndicConformer INT8 remains the smaller-memory reference at 11.7612% / 7.3321%. SraVaani 1.5's 9.61% figure is a publisher-reported candidate result and uses a different declared benchmark protocol until we reproduce it on our exact sample IDs.
