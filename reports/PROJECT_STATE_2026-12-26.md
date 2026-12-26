# SOVEREIGN — current verified project state

**Code version:** 0.24.0  
**Research state:** 26 December 2026  
**Execution branch:** `sovereign-fleurs-cpu-pilot`

## Verified

- 49/49 local tests passed when v0.24 source was imported with the project directory explicitly on `PYTHONPATH`.
- A real CPU training run completed using original random-initialized SvaraGrid CTC on 1,200 Hindi FLEURS training clips and 237 validation clips.
- 200 held-out Hindi FLEURS test recordings were all scored. SOVEREIGN v0.24: 89.85% WER, 66.21% CER.
- The checkpoint is 2.399 MiB; measured CPU median latency was 11.771 ms per clip under the documented timing boundary.
- A direct research-only benchmark of `kapturecx/Kalam-tiny` on the identical 200 FLEURS test sample IDs achieved 16.96% WER and 11.82% CER. Its license is CC BY-NC 4.0; it is not part of SOVEREIGN.
- A second benchmark is running against `zindagi-technologies/whisper-small-hindi`, whose model card declares Apache-2.0. The workflow pins and records the exact Hugging Face model revision.

## Honest performance status

The codepoint tokenizer removed the previous blank-output collapse and training loss declined, but the model still makes many transcription errors. v0.24 is not yet a competitive or production-ready ASR system. No claim of superiority to Sarvam, Gemini, or open speech models is supported.

## Data and provenance

- Dataset: Google FLEURS `hi_in`, revision `70bb2e84b976b7e960aa89f1c648e09c59f894dd`, publisher license metadata CC-BY-4.0.
- Raw audio is kept in ephemeral runner storage; repository and benchmark artifacts retain manifests, reports, predictions and checkpoints rather than audio files.
- The accessible Parquet schema did not expose row-level speaker IDs. Split-specific sentinels are metadata placeholders, not identities. No speaker-level bootstrap confidence interval is claimed.

## Next step

Complete the Apache-2.0 model baseline on the same fixed FLEURS sample IDs. Use a rights-compatible pretrained teacher/student design and preserve the held-out test set. Do not keep adding epochs to the random-init model until acoustic pretraining, model capacity, labels and decoding have been addressed.

## Run records

- v0.24 SOVEREIGN training and evaluation: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51833729843
- Kalam-tiny direct comparison: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51892003860
- Apache-2.0 Whisper-small Hindi comparison: https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51892694877
