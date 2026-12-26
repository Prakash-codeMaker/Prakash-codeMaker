# SOVEREIGN ASR — Hindi FLEURS benchmark report

**Date:** 26 December 2026  
**Branch:** `sovereign-fleurs-cpu-pilot`  
**Scope:** Research pilot; not a claim of commercial readiness or superiority.

## Executive result

SOVEREIGN v0.24 produces non-empty Hindi-script hypotheses, but it is not yet a usable ASR system. On a frozen 200-recording Hindi FLEURS test subset, its WER was 89.85% and CER was 66.21%. An external pretrained reference, `kapturecx/Kalam-tiny`, scored 16.96% WER and 11.82% CER on the exact same 200 recordings using the same evaluator and normalization.

This is a measurable pipeline improvement over SOVEREIGN v0.23, whose output collapsed to blank predictions (100% WER/CER), but the gap to pretrained models remains large.

## Experimental setup

- Dataset: Google FLEURS, `hi_in`, publisher license metadata CC-BY-4.0.
- Immutable dataset revision: `70bb2e84b976b7e960aa89f1c648e09c59f894dd`.
- Test set: 200 clips; identical `sample_id` sequence and source revision were verified in both system manifests.
- Total evaluated audio: approximately 0.663 hours.
- Scoring: NFC, whitespace collapse, casefold, punctuation/symbol removal; original script retained.
- Coverage: 200/200 predictions for each system.
- Compute: public GitHub Actions standard CPU runner, two threads, no paid GPU or hosted inference API.

## Results

| Metric | SOVEREIGN v0.24 | Kalam-tiny |
|---|---:|---:|
| Origin | Original SvaraGrid CTC, random initialization | Pretrained Whisper-tiny-derived ASR |
| Parameters | 622,965 | 37.8M (publisher count) |
| WER | 89.854% | 16.962% |
| CER | 66.214% | 11.816% |
| Word errors / reference words | 4,561 / 5,076 | 861 / 5,076 |
| Grapheme errors / reference graphemes | 7,649 / 11,552 | 1,365 / 11,552 |
| Artifact size | 2.399 MiB | 43.412 MiB (CTranslate2 int8) |
| Median measured latency / clip | 11.771 ms | 365.282 ms |
| p95 measured latency / clip | 24.429 ms | 502.891 ms |
| Median real-time factor | 0.00108 | 0.033472 |

Latency boundaries are close but not perfectly identical: SOVEREIGN measures FLAC read, resampling, log-mel extraction and model forward; faster-whisper wraps file-based transcription and segment generation. Do not present the latency ratio as a tightly controlled speedup claim. Artifact sizes also represent different packaging and precision choices (SOVEREIGN checkpoint vs int8 CTranslate2 directory).

## SOVEREIGN v0.24 training

- 1,200 human-labelled Hindi FLEURS training clips; 237 validation clips; 200 held-out test clips.
- 12 epochs, batch size 4, 300 optimizer steps per epoch, CPU.
- Two SvaraGrid blocks, dimension 96, four attention heads; 622,965 parameters.
- Random initialization; no third-party pretrained weights loaded.
- Training loss declined from 3.493 to 1.315; final validation WER was about 91.8%. The model learned some acoustic structure but transcription quality remained poor.
- The Unicode-codepoint CTC tokenizer fixed the previous grapheme-vocabulary/blank-collapse failure; it did not solve acoustic recognition.

## Licensing and use boundaries

- `kapturecx/Kalam-tiny` declares CC BY-NC 4.0. It was used only as a research comparison. Do not ship its weights, make a commercial derivative, or add it as a SOVEREIGN dependency without separate rights clearance.
- SOVEREIGN training used Google FLEURS data; the exporter records attribution and CC-BY-4.0 provenance.
- A second direct benchmark is being run against `zindagi-technologies/whisper-small-hindi`, which declares Apache-2.0. Its model card reports 19.54% WER on FLEURS Hindi; that is the publisher's result, not a SOVEREIGN measurement. The workflow resolves and records the exact model revision before inference.

## Caveats

1. The exposed FLEURS Parquet rows did not include per-recording speaker IDs. The manifests therefore contain split-specific sentinel values, not real speaker identities. No speaker-level bootstrap confidence interval is claimed from these rows.
2. Kalam-tiny's publisher reports 17.2% WER on the full 418-utterance FLEURS Hindi test set, with a separate 14.9% score after excluding references containing numerals. Our direct result is on the same 200-clip subset used by SOVEREIGN and uses the SOVEREIGN evaluator, so it is not an exact reproduction of the publisher's full-split protocol.
3. No performance superiority claim is justified. SOVEREIGN remains a research scaffold and tiny-model experiment, not a competitive transcription system.

## Reproducibility links

- SOVEREIGN v0.24 CPU run: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51833729843
- Direct Kalam-tiny comparison: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51892003860
- Apache-2.0 Whisper-small Hindi comparison: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51892694877
- Source branch: https://github.com/Prakash-codeMaker/Prakash-codeMaker/tree/sovereign-fleurs-cpu-pilot

## Next engineering direction

Stop extending random-initialization training on this tiny corpus. Reproduce a permissively licensed pretrained Hindi baseline on the same fixed test set, then develop a rights-compatible teacher/student route with train-only pseudo-label generation, normalization and consensus checks, and a frozen validation/test protocol. Preserve the compact model as a deployment target, not as the current high-accuracy baseline.
