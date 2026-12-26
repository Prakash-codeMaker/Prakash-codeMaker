# SraVaani 1.0 GGUF CPU benchmark protocol — 26 December 2026

## Candidate

- GGUF repository: `V3SPER/sravaani-1.0-gguf`
- Base model: `ARTPARK-IISc/SraVaani-1.0`
- Architecture: FastConformer-TDT, approximately 443.62M parameters.
- Weight licence declared by the source model card: MIT.
- Source-model revision identified by the GGUF publisher: `a7254684e699e464fb70d10ad301e28fa0330cad`.
- GGUF publisher reports 65 Indian languages/dialects and automatic language detection.
- This is an unofficial conversion and quantization of ARTPARK/IISc weights. It is not a SOVEREIGN model and must be attributed to ARTPARK and SPIRE Lab, IISc.

## Exact assets to be benchmarked

| Variant | File | Bytes | Expected SHA-256 |
|---|---|---:|---|
| Q8_0 | `sravaani-1.0-Q8_0.gguf` | 524,326,080 | `4d5a80ac254fcd523a27de0e60df2d10dd049b425c2114a6fa12eeb824a4b853` |
| Q5_K_M | `sravaani-1.0-Q5_K_M.gguf` | 388,814,016 | `5d0214e174bdf30a8f67286e5beea625d2e80f636587c2d64695ea1b8812f778` |

The workflow resolves the GGUF repository revision at run start, downloads the two named files from that immutable revision, and verifies both file size and SHA-256 before inference.

## Runtime

- Runtime: `transcribe.cpp v0.5.2`, specifically the version named as compatible in the model card.
- Built from source commit `af4ea6d44ebf23ab6b70b6d698b8bb50d2ec3982` (release commit; signed/verified by GitHub metadata). Submodules are initialized from that commit's gitlinks.
- Static CPU CLI build; Vulkan, CUDA and HIP are disabled. No downloaded CLI binary or unverified executable is used.
- Inference is forced to `--backend cpu`, two threads.
- Use the model's default TDT decoder and automatic language detection. No language hint is passed because the model card says the model has no language token and detects language automatically.
- Input is 16 kHz mono PCM16 WAV, prepared from the pinned FLEURS audio payload.
- The CLI's own batch JSONL interface loads each model once and processes the clips serially. It emits a batch header with model load time and one JSON record per input.

## Evaluation set

- Dataset: Google FLEURS, config `hi_in`.
- Revision: `70bb2e84b976b7e960aa89f1c648e09c59f894dd`.
- Exactly 200 test recordings, identical ordered sample IDs to the existing SOVEREIGN IndicConformer and Qwen3-ASR CPU benchmarks.
- Ordered sample-ID sequence SHA-256: `8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911`.
- The exporter rechecks each audio payload SHA-256 against the existing test selection and fails closed if the ordered sample sequence changes.
- Test references are used only for evaluation; no training or fine-tuning occurs in this workflow.

## Metrics and timing boundaries

The evaluation code reuses the SOVEREIGN benchmark's exact normalization: NFC, whitespace collapse, casefolding and punctuation/symbol removal for WER/CER, with grapheme-based CER and original script retained.

Each variant report records WER, CER, error/reference counts, model size, peak process RSS, model load time, p50/p95 per-clip latency, real-time factor, per-clip predictions and a full coverage check.

Per-clip latency is computed from transcribe.cpp's reported mel + encoder + decoder timings; it excludes model loading, WAV file read and CSV writing. Model load time and end-to-end process wall time are reported separately. Do not compare this latency to another backend unless the timing boundary is aligned.

## Interpretation caveats

1. The GGUF publisher's 7.8% Hindi FLEURS WER is from a 9-clip phone spot-check, not a 200-clip benchmark; it is not used as the result here.
2. The model card states that output omits punctuation and renders numbers as words. This can increase WER against standard FLEURS written references even when the spoken content is reasonable.
3. The 200-clip FLEURS test contains read speech only and does not establish noisy, spontaneous, code-switched or conversational performance.
4. Public FLEURS rows do not expose real speaker IDs in the exported manifest, so no speaker-cluster confidence interval or verified speaker-independence claim is made.
5. The published conversion workflow notes that the source model provides a TorchScript graph rather than a NeMo checkpoint and documents its reconstruction steps. Treat the GGUF as a third-party format conversion; the upstream model authors retain all credit.
6. No model should be labelled SOVEREIGN simply because it is used as a teacher or reference.

## Run

- Initial packaging attempt: [51905254578](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905254578) — failed before data/model export because the verified native release archive does not include the CLI executable.
- Source-build attempt: [51905446821](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905446821) — successfully compiled the pinned v0.5.2 CLI, but the workflow expected the wrong CMake output path (`build/examples/cli` rather than `build/bin`). It failed before data/model export or inference.
- Corrected source-build path: commit `5290ac0e9c36df052c9a373841c0406a39152f62` sets the CLI path to `build/bin/transcribe-cli`.
- Latest corrected run: [51905701312](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51905701312), pending in the GitHub Actions queue at report update time.
- Workflow: `.github/workflows/benchmark-sravaani-1-0-cpu.yml`.
- No measured SraVaani WER/CER is available yet.
- Expected artifact: `sovereign-sravaani-1-0-gguf-hindi-fleurs-cpu`.

## Next decision

Compare Q8_0 and Q5_K_M to each other and to the existing same-subset IndicConformer INT8 (11.7612% WER / 7.3321% CER) and Qwen3-ASR FP32 (18.6958% / 13.3916%). Prefer the SraVaani quant only if it provides a useful quality/footprint/RAM/latency trade-off. Do not rely on the publisher spot-check for a quality claim.
