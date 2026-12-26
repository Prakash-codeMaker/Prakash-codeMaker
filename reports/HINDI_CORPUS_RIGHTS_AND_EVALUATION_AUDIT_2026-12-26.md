# Hindi ASR corpus expansion — rights and evaluation audit

Date: 26 December 2026  
Branch: \`sovereign-fleurs-cpu-pilot\`

## Decision

SOVEREIGN needs substantially more diverse Hindi speech. Do not add a large mixed corpus merely because its dataset card displays a permissive aggregate tag. Each source row must retain its original license, dataset revision, source split, speaker provenance and audio hash. The default data-admission policy is fail-closed: a row is excluded unless its source and license are explicitly allow-listed and its rights review is recorded.

## Candidate findings

### 1. Large mixed Hindi ASR collection — promising but not admitted wholesale

\`fhai50032/asr-hindi\` currently describes 602.2 hours across 271,251 rows and 35.7 GB. Its source breakdown includes 300 hours from IndicVoices, 50 from Kathbath, 120 from Numo, 100 from Vaani, 20 from Hinglish and 12.2 from Lahaja. The repository-level license field is \`other\`, not a universal permissive license. The card says each row keeps its original source terms and explicitly warns that Svarah and Lahaja are public test sets, so training on those components invalidates official results on those benchmarks. This is therefore a metadata/provenance audit candidate, not a ready-to-train corpus. See [dataset card](https://huggingface.co/datasets/fhai50032/asr-hindi).

**Action:** do not ingest the combined dataset as-is. Inspect the real Parquet schema and source fields, verify per-row source component and license, exclude Lahaja/Svarah evaluation material, inspect the NPTEL source rights, deduplicate exact audio hashes, and only then export individual rights-reviewed subsets. A source whose license is missing or \`other\` remains excluded.

### 2. Numo Indic Speech — strong scale candidate, gated

\`psdn-ai/numo-indic-speech\` describes 3,845.5 hours across Bengali, Hindi, Tamil and Telugu, with reference transcripts, speaker metadata and automated validation metrics. The dataset card tags CC-BY-4.0 but repository access is gated. It is not admitted until the account holder accepts the current terms and a Hindi-specific config/split/rights audit is completed. The total across four languages must not be represented as Hindi hours. See [dataset card](https://huggingface.co/datasets/psdn-ai/numo-indic-speech).

### 3. IndicVoices — highest-value natural-speech scale candidate, gated

AI4Bharat reports 23.7K hours across 22 languages, 51K speakers and 400+ districts, with 11.2K hours transcribed as of its 23 December 2025 update. The license tag is CC-BY-4.0, but files require agreeing to the Hugging Face access conditions. Only Hindi-specific transcribed train rows with accepted access terms and intact speaker/source metadata should enter the student. Never use all-language totals as Hindi data totals. See [dataset card](https://huggingface.co/datasets/ai4bharat/IndicVoices).

### 4. Vaani ASR — candidate for supervised Hindi speech, pending source audit

\`psk/vaani-asr\` describes 172K+ short 16 kHz mono WAV clips from 12+ Indian states with verbatim transcripts. The model-card metadata currently lacks a clear license tag. Do not train on it until the complete source card, the underlying Vaani terms and any speaker/data consent conditions are verified. The mixed \`fhai50032/asr-hindi\` card attributes its Vaani portion as CC-BY-4.0, but that attribution alone does not replace checking the original source terms. See [dataset card](https://huggingface.co/datasets/psk/vaani-asr).

### 5. IndicVoices-R Hindi — good metadata coverage, but rights and task scope unresolved

\`SPRINGLab/IndicVoices-R_Hindi\` contains 26,318 rows (46.6 GB) with 213 speaker IDs, extempore scenario labels, district/state/area, duration, SNR and transcript variants. Its current Hugging Face card tags the task as text-to-speech and contains no visible license declaration or consent terms. The metadata is attractive for pronunciation and domain analysis, but the current evidence is insufficient to admit its audio/text into a commercial ASR training pipeline. Obtain explicit source/license confirmation first. See [dataset card](https://huggingface.co/datasets/SPRINGLab/IndicVoices-R_Hindi).

### 6. MAGICDATA-DUPLEX Hindi — valuable conversational evaluation, non-commercial only

The 10-hour corpus captures spontaneous Hindi/Hinglish conversation, backchannels, interruptions, turn-taking and overlapping speech on separate speaker channels. It reports timestamps and speaker IDs, but it uses the MagicHub Open-Source License for non-commercial research; commercial use requires a separate license. It is valuable for a clearly labelled non-commercial research evaluation of full-duplex handling, but it must not be used to train a commercial SOVEREIGN release without a commercial grant. The repository card also marks file layout and annotation QC details as incomplete. See [dataset card](https://huggingface.co/datasets/MagicHub/MAGICDATA-DUPLEX-Hindi).

### 7. Collabora Whisper Hindi — useful teacher, not a clean FLEURS benchmark

\`collabora/whisper-small-hindi\` declares CC-BY-4.0 and describes training on approximately 3,000 hours, including about 30 hours of FLEURS. Its published FLEURS score is therefore not an independent FLEURS test result for our benchmark. It may be evaluated on a separate, non-overlapping corpus after source rights and audio hashes are reviewed, and can be an additional Whisper-family teacher on train-only audio, but it does not count as an independent architecture family. See [model card](https://huggingface.co/collabora/whisper-small-hindi).

## Current training-data reality

The current XLS-R pilot uses:
- up to 1,200 human-labelled FLEURS Hindi train rows;
- up to 1,000 human-labelled Common Voice Hindi rows;
- up to 800 train-only audio-only Common Voice rows for pseudo-labelling, of which 729 rows were present in the earlier teacher run.

This is a small transfer-learning pilot, not enough to match a multi-thousand-hour training recipe. The current Common Voice test and FLEURS test must remain sealed.

## Required admission checks

For every row admitted into a training manifest:
1. \`source_dataset\`, \`source_revision\`, \`source_component\`, \`source_split\`, \`source_license\`, \`audio_sha256\`, and \`speaker_id_source\` must be retained.
2. The source repository and source-specific license must be explicitly approved for the intended use (research or commercial); a top-level mixed-dataset license is not enough.
3. No validation/test/evaluation rows, and no public Lahaja/Svarah benchmark rows, may enter training.
4. Audio SHA-256 must be present and unique across all training sources and the sealed validation/test sets.
5. Speaker IDs are only considered real when the source explicitly says they are row-level identities; split sentinels must never be used as speaker IDs.
6. For teacher labels, all three teacher-family IDs and transcript agreement metadata must be present. Agreement is a selection heuristic, not a calibrated correctness probability.
7. The final manifest and reports must include counts by source, license, language, split, scenario, duration and speaker provenance.

## New implementation

\`research/data_audit/audit_hindi_training_manifest.py\` and tests under \`research/data_audit/tests/\` implement a fail-closed audit for the manifest contract. It intentionally does not download corpora, accept terms or decide legal questions. The caller must provide explicit source/license allow-lists and a recorded rights-review reference.

## Recommended execution order

1. Continue the current three-teacher XLS-R CPU pilot to establish whether the fine-tuning path works.
2. Audit Numo and the 602-hour mixed ASR collection at row level; do not bulk-download or train until license/source provenance is resolved.
3. Obtain official access for IndicVoices (and Numo if required), then export only Hindi train components with speaker IDs and accepted terms.
4. Use MAGICDATA-DUPLEX only as non-commercial evaluation unless a commercial license is separately obtained.
5. Build a separate speaker-disjoint, spontaneous/noisy/code-switch test suite; keep it independent from all teacher training corpora.

## Rights and source references

- [BiBo 602-hour Hindi ASR mix](https://huggingface.co/datasets/fhai50032/asr-hindi)
- [Numo Indic Speech](https://huggingface.co/datasets/psdn-ai/numo-indic-speech)
- [AI4Bharat IndicVoices](https://huggingface.co/datasets/ai4bharat/IndicVoices)
- [Vaani ASR](https://huggingface.co/datasets/psk/vaani-asr)
- [SPRINGLab IndicVoices-R Hindi](https://huggingface.co/datasets/SPRINGLab/IndicVoices-R_Hindi)
- [MAGICDATA-DUPLEX Hindi](https://huggingface.co/datasets/MagicHub/MAGICDATA-DUPLEX-Hindi)
- [Collabora Whisper Small Hindi](https://huggingface.co/collabora/whisper-small-hindi)
