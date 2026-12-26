# SOVEREIGN Hindi ASR — Sarvam/Gemini competitive gates

Date: 26 December 2026  
Branch: \`sovereign-fleurs-cpu-pilot\`

## Executive position

SOVEREIGN is not yet better than Sarvam Saaras V4 or Gemini Transcribe. The strongest measured local reference in this repository remains SraVaani 1.0 Q5 at 10.72% WER on a fixed 200-clip Hindi FLEURS sample sequence. Google’s published Hindi FLEURS references are 6.09% WER for Gemini Transcribe 1 batch and 6.36% for Gemini Transcribe Live 1, measured under Google’s published methodology rather than this repository’s exact 200-clip sample sequence. Sarvam’s public Saaras V4 page claims under 150 ms time-to-first-token; that is a vendor-reported latency, not a direct local CPU measurement.

These are target references, not apples-to-apples head-to-head results. The release goal is to beat them on accuracy, latency and session reliability under the same audio, text normalization and hardware boundary, not to repeat publisher headline metrics.

## Current measured local position

| Dimension | Current best local result | Competitive gap |
|---|---|---|
| Standalone Hindi WER | SraVaani 1.0 Q5: 10.72% | 4.63 percentage points above Gemini Transcribe 1 published 6.09% |
| Native streaming first token | Indic-Lekhan 320 ms model with 320 ms packet arrival: estimated ~651 ms p50 | Not yet below Sarvam’s published <150 ms TTFT claim |
| Streaming + final refinement | Indic-Lekhan online partial + IndicConformer final: 11.76% WER final | Good lower-memory product architecture, but not yet target accuracy |
| Process memory | Indic-Lekhan online model ~27 MiB files; CPU peak ~143–157 MiB | Strong edge footprint, but lower accuracy than offline references |
| Session reliability | SQLite cursor journal, worker lease fencing, authenticated WebSocket, bounded CPU inference, replay on model failure | New failure replay and saturation gates being added; no production soak run completed |

Exact 200-row Hindi FLEURS sequence SHA-256:
\`8d68e27227ab6ee11cf87f175a5123f882bfdb4d7065d0d7125ae1edfba51911\`.

## Competitive release gates

### Gate 1 — accuracy

Run batch and streaming metrics on the exact 200 FLEURS rows, same native-script references, NFC, case-folding, punctuation removal and grapheme CER. Compare:
- Word error rate and character error rate.
- Per-clip error distribution and domain/dialect notes where available.
- Prediction coverage and empty/failure counts.
- Confidence intervals only when the sampling unit is defensible; do not pretend FLEURS split sentinel values are speaker identities.

**Target:** final-transcript WER below 6.0% on the local 200-row FLEURS sequence, then reproduce on a second, independently held-out Hindi test set. This is a target, not a current result.

### Gate 2 — real-time latency

Instrument separate values rather than one blended latency:
- Audio arrival / chunk accumulation time.
- Queue wait for a CPU inference slot.
- Encoder/decode compute time.
- First partial hypothesis (TTFT) from first audio byte at the server and from first client audio byte.
- Endpoint detection/final flush time.
- Offline refinement time.
- Final transcript availability.
- p50/p95 under 1, 5, 10, 25 and 50 concurrent sessions.

**Targets:** TTFT below 150 ms p50 and below 250 ms p95 on a clearly specified streaming chunk policy; endpoint finalization below 300 ms p50 for a short utterance; model real-time factor below 0.5 on the declared CPU; bounded memory and bounded request queue. These are engineering release targets, not current measurements.

A model that waits for a 320 ms packet cannot promise <150 ms end-to-end TTFT. The streaming encoder must be trained/evaluated at shorter chunks (eventually 80–160 ms) with the actual state/cache path. Merely sending smaller network packets to a model that buffers 320 ms does not establish a faster model.

### Gate 3 — stable sessions

Run a reproducible soak test with:
- 50 concurrent WebSocket clients, varied chunk arrival jitter and 8–30 minute sessions.
- At least 10,000 chunk messages total and repeated reconnects.
- Duplicate, delayed and out-of-order chunks.
- Worker crash/restart after uncommitted chunks and after segment commit.
- Backend exception mid-decode and while finalizing.
- CPU saturation and bounded queue timeout.
- SQLite lease takeover and stale-worker fencing.
- Exact assertion: every accepted audio sequence is either committed once or returned for replay; no silent loss and no duplicate committed segment.
- Track p50/p95/p99 queue wait, first partial, final, reconnect time, memory, session count and failure classes.

No “production-grade” claim until this run passes on the real online backend, not only fake backends.

### Gate 4 — model size and deployment

Keep two Pareto candidates:
1. **Edge/streaming:** causal Zipformer/Conformer-derived encoder, 25–80M parameter target, INT8, cached streaming state.
2. **Accuracy-first:** larger multilingual/Indic pretrained encoder fine-tuned on permitted Hindi and code-switched speech, with a distilled student target 100–300M only if accuracy needs it.

Quantization must be benchmarked against the unquantized model; do not trade away WER invisibly. The current 300M XLS-R CPU student is a transfer-learning viability test. It is not the final edge model.

### Gate 5 — licensed training data

Current training examples are too few for frontier Hindi ASR. Scale using:
- Common Voice Hindi CC0 after pinning each revision and preserving speaker/source metadata.
- IndicVoices Hindi transcribed train rows only after accepting current gated access conditions and reviewing the actual license/attribution terms.
- Numo Hindi rows only after access approval and Hindi-specific config/split/rights checks.
- The 602-hour mixed Hindi corpus only after per-row source/license/benchmark audit; its aggregate \`other\` license and mixed Lahaja/Svarah components mean it cannot be ingested wholesale.
- Exclude Lahaja/Svarah public evaluation components from training.
- Use MAGICDATA-DUPLEX Hindi only for a clearly labelled non-commercial research evaluation unless separately licensed for commercial use.

Do not use teacher transcripts on held-out test audio. Do not infer commercial rights from a dataset-level tag where underlying rows have mixed source terms.

## Recommended architecture path

1. Keep SraVaani Q5 and IndicConformer INT8 as fixed offline quality references.
2. Keep Indic-Lekhan as the current online partial model. Benchmark an SraVaani final refiner separately only if it can run persistently without process-per-utterance overhead.
3. Finish the three-teacher XLS-R transfer pilot and inspect the actual consensus acceptance, training curves, validation WER, FLEURS WER/CER and separate Common Voice test WER/CER. It is acceptable for this pilot to fail to improve; it will identify the remaining bottleneck.
4. Use independently verified three-family consensus for training-only audio. Calibrate the pseudo-label quality on a separate human-labelled train calibration slice; never call teacher agreement a probability until calibration is measured.
5. Move beyond random-init dense CTC and beyond tiny subsets. Fine-tune a strong Indic-acoustic encoder first; then distil into a causal streaming student with explicit chunk/cache training.
6. Use language-ID, code-switch-aware text normalization and domain-balanced batches after Hindi core quality is reproducible.
7. Build a second benchmark containing spontaneous/noisy/code-switched Hindi with speaker-disjoint splits. FLEURS alone does not test the breadth claimed by commercial assistants.

## Stable-session product contract

The WebSocket API accepts mono PCM16LE 16 kHz chunks and uses an authenticated Bearer token. Raw PCM is held in memory only; the SQLite journal stores transcript/session metadata and the committed sequence cursor. A disconnected client resumes at \`resume_from_sequence\` and replays uncommitted chunks.

The engine now:
- bounds active sessions and model inference concurrency;
- applies a CPU inference queue timeout to avoid unbounded waiting;
- drops an uncertain in-memory decoder after a backend failure and requests replay from the last committed sequence;
- uses worker leases to fence stale workers;
- moves CPU inference off the ASGI event loop.

The inference semaphore is per process, not a global cross-process scheduler. For a multi-worker deployment, configure worker concurrency deliberately or use a shared admission-control service. Do not oversubscribe CPUs by simply increasing Uvicorn workers.

## Status at time of writing

- SraVaani 1.0 Q5 and IndicConformer INT8 have complete same-audio local benchmarks.
- Indic-Lekhan streaming and cascade have successful prior 200-clip runs; latest session-recovery reruns are in progress.
- XLS-R three-teacher student: pseudo-label export, manifest merge and audio-hash split gate completed; XLS-R student training is in progress. No v0.25 WER/CER result yet.
- Session recovery CI: 23 tests passed on the latest full run before CPU queue-timeout additions.
- Hindi corpus provenance CI: 11 tests passed.
- CPU queue-timeout additions have new tests and are awaiting their latest CI outcome.

## Official competitive references

- Sarvam Saaras V4: https://www.sarvam.ai/blogs/introducing-saaras-v4
- Gemini Transcribe 1 evaluation methodology: https://deepmind.google/models/evals-methodology/gemini-transcribe-1/
- Gemini Transcribe 1 model card: https://deepmind.google/models/model-cards/gemini-transcribe-1/
- SraVaani 1.5: https://vaani.iisc.ac.in/models/sravaani-1.5

