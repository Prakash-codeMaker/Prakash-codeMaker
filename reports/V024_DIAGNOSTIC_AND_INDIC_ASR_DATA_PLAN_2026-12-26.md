# SOVEREIGN v0.24 diagnostic and Indic ASR data plan
Date: 26 December 2026

## Verified expanded v0.24 run
Run: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51899040297

Google FLEURS Hindi India (hi_in) at immutable revision 70bb2e84b976b7e960aa89f1c648e09c59f894dd:

| Split | Clips | Audio |
|---|---:|---:|
| Train | 1,200 | 3.656 h |
| Validation | 237 | 0.698 h |
| Test | 200 | 0.663 h |

The workflow requested 256 validation clips; 237 usable rows were exported. The test set was not used in training or validation.

### Architecture / optimization
- Original SvaraGrid dense CTC, 622,965 parameters, random initialization; no third-party pretrained weights.
- 16 kHz mono, 80-bin log-Mel features (n_fft=400, hop_length=160), per-utterance feature mean/std normalization.
- Two stride-2 convolutional subsampling stages (~4x temporal reduction); dimension 96; two Conformer-inspired blocks; four attention heads; multi-scale temporal depthwise convolutions; CTC head.
- 117 NFC Unicode-codepoint output symbols; validation OOV count 0; CTC-infeasible samples 0.
- 12 epochs; batch size 4; 300 optimizer updates per epoch (3,600 total); two CPU threads.
- Augmentation: time/frequency SpecAugment. No pretrained acoustic encoder, speed perturbation, reverberation/noise simulation, or external LM rescoring.

### Measured results
| Metric | Result |
|---|---:|
| Held-out WER | **89.854%** |
| Held-out CER | **66.214%** |
| Word errors | 4,561 / 5,076 |
| Grapheme errors | 7,649 / 11,552 |
| Coverage | 200 / 200 |
| Model checkpoint | 2.399 MiB |
| CPU latency p50 / p95 | 15.03 / 32.79 ms |
| Median RTF | 0.00141 |

Training loss fell from 3.493 to 1.315. Validation WER fell from 100% to 91.80%, and validation CER from 99.60% to 66.54%. The model learned some signal, but quality remains poor. Zero vocabulary OOVs and zero CTC-infeasible samples mean the next bottleneck is not the tokenizer. The dominant limits are random initialization and only 3.66 hours of labelled Hindi audio.

The exporter uses split-specific speaker sentinels because public FLEURS Parquet rows do not expose per-recording speaker IDs. Do not interpret the sentinel count in the report as the number of speakers. FLEURS documents disjoint speakers across train and dev/test splits.

## Same-audio baselines already measured
All three were scored on the same 200 FLEURS clips using the SOVEREIGN evaluator:

| Model | WER | CER | Caveat |
|---|---:|---:|---|
| SOVEREIGN v0.24 | 89.85% | 66.21% | Random-init student |
| Kalam-tiny | 16.96% | 11.82% | CC-BY-NC-4.0; research-only comparison |
| Whisper-small-Hindi | 20.02% | 11.80% | Publisher declares Apache-2.0 weights; keep Kathbath CC-BY-4.0 attribution |

## High-value open references
- **SraVaani 1.5:** publisher reports ~458M FastConformer with CTC/TDT decoding, FP16 TorchScript (~940 MB), CPU/mobile support, MIT, and Hindi FLEURS WER 9.61%. Its model card describes 31,255 h untranscribed pretraining, 11M audio-image alignment pairs, and about 39,000 h transcribed fine-tuning speech. These are publisher numbers, not the SOVEREIGN test result. Model files are gated behind an information-sharing condition. Sources: https://huggingface.co/ARTPARK-IISc/SraVaani-1.5 and https://vaani.iisc.ac.in/models/sravaani-1.5
- **Qwen3-ASR 0.6B / 1.7B:** Apache-2.0 declaration, Hindi support, offline and streaming modes. HF reports ~782M parameters for the 0.6B HF checkpoint. Its 6.31% mean WER in the published Open ASR leaderboard is based on English corpora, not Hindi FLEURS. We need the same-audio SOVEREIGN benchmark. Sources: https://huggingface.co/Qwen/Qwen3-ASR-0.6B-hf and https://github.com/QwenLM/Qwen3-ASR
- **AI4Bharat IndicConformer-600M-Multi:** 600M multilingual Conformer hybrid CTC/RNNT, 22 Indian languages, MIT metadata; gated weights. Its card recommends Indic-Transcribe for higher transcription quality. https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual
- **Bodhan Indic-Transcribe Core:** ~1.22B, 25 Indian languages, Canary/FastConformer family, gated, custom code and license label "other"; review full terms before reuse/distillation. https://huggingface.co/bodhan-ai/indic-transcribe-core

## Licensed Indic data plan
| Dataset | Published scale | Rights / access |
|---|---|---|
| Common Voice Hindi 28.0 | 19,118 clips; 26.84 h total; 15.33 validated h; 491 speakers | CC0-1.0; no speaker identification, voice cloning or re-hosting |
| Kathbath | 1,684 labelled hours / 12 languages; IndicSUPERB table lists ~150.2 Hindi hours | Gated. HF metadata tag says CC-BY-4.0 while card text discusses CC0 packaging; resolve complete source/raw-text/annotation obligations before reuse |
| Shrutilipi | >6,400 h across 12 languages, mined from All India Radio | CC-BY-4.0 metadata, gated; inspect Hindi-specific split hours |
| IndicVoices | 23.7K h across 22 languages; 11.2K h transcribed; 51K speakers; 400+ districts | CC-BY-4.0 metadata, gated; inspect Hindi-specific coverage |

Dataset sources:
- https://mozilladatacollective.com/datasets/cmxnvf0jj00a107o0f9rcrwis
- https://huggingface.co/datasets/ai4bharat/Kathbath
- https://huggingface.co/datasets/ai4bharat/Shrutilipi
- https://huggingface.co/datasets/ai4bharat/IndicVoices
- https://huggingface.co/datasets/google/fleurs

## Engineering decision
Do not keep scaling the random-init two-block CTC model on a few hours of FLEURS. Keep it as the small regression baseline. The main quality path should be:
1. Finish the pinned Qwen benchmark and, after the official gate is accepted, review and benchmark SraVaani 1.5 on the exact same audio.
2. Add licensed Hindi partitions of Kathbath, Shrutilipi and IndicVoices after access and terms review; balance read, radio/news, extempore, spontaneous conversation and Hinglish.
3. Start from a rights-compatible pretrained acoustic encoder (FastConformer/Zipformer or wav2vec2/HuBERT style) and fine-tune against human labels.
4. Use independent teachers for train-only sequence pseudo-labels and, where permitted and technically available, hidden-state/logit distillation. Keep teacher revision, confidence and corpus provenance; pseudo-labels are not truth.
5. Build a smaller CTC/transducer student. Compare multi-rate encoders and intermediate CTC objectives. The present pyramid, hybrid_ctc and rnnt variants are candidates, not demonstrated winners. Current chunk-bounded attention is not yet full cached-state streaming.
6. Compare codepoint/grapheme labels with SentencePiece unigram/BPE plus byte fallback; preserve NFC and grapheme-aware scoring.
7. Measure FP32, INT8 and lower-bit CPU variants on real laptop-class x86 CPUs, reporting cold start, peak RSS, model size, p50/p95, RTF and WER/CER delta.

Release target: a measured accuracy/latency/memory/licence Pareto frontier under a clearly published CPU budget. “Best at every metric worldwide” is not an engineering-verifiable guarantee.
