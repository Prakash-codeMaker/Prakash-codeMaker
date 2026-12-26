# SOVEREIGN v0.25 pseudo-label merge diagnosis — 26 December 2026

## Run inspected

- GitHub Actions run: [51897579405](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51897579405)
- Artifact: `sovereign-v025-hindi-teacher-student.zip`
- Artifact SHA-256: `8e0bdbbad75ddba0f2919c421c6f1c7adf58a37765449fbe7432bbdd62e73f6c`

## Verified completed stages

FLEURS export, Common Voice export, pinned Whisper-small-Hindi teacher download/conversion, and train-only pseudo-label generation all completed.

The teacher processed 729 audio-only Common Voice clips (4,093.944 seconds). All 729 passed the configured confidence/script filters. This is filter acceptance, not a verified 100% transcription accuracy claim. Pseudo-labels remain fallible teacher predictions.

## Failure

The next inline workflow step attempted to index each JSONL line as a dictionary:

```python
labels = {x["sample_id"]: x for x in file.read_text().splitlines() if x.strip()}
```

Each `x` was still a Python string. The step raised:

```
TypeError: string indices must be integers, not 'str'
```

As a result, combined manifest construction, student training and held-out evaluations were skipped. No v0.25 student WER/CER exists from this run.

## Fix committed

Commit: `31d84361d447ff9b0fef780aa98cbc2a5d3e00e4`

The workflow now decodes each non-empty JSONL line with `json.loads` before indexing `sample_id`, and fails closed if duplicate sample IDs are present.

A local regression fixture for JSONL decoding and unique IDs passed. The supplied SOVEREIGN v0.25 package test suite also passed: **54/54 tests**.

## Other verified results

The larger v0.24 rerun [51899040297](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51899040297) completed successfully. Its report confirms:

- 200/200 FLEURS Hindi test predictions; no missing predictions.
- WER: 89.8542%.
- CER: 66.2136%.
- Checkpoint size: 2.399 MB.
- p50 latency: 15.03 ms; p95: 32.79 ms, under the recorded timing boundary.

This remains a weak recognizer despite being a successful training run.

Qwen3-ASR CPU runs [51899133769](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51899133769) and [51899470894](https://github.com/Prakash-codeMaker/Prakash-codeMaker/actions/runs/51899470894) were still in progress at inspection time. No Qwen score is available yet.

## Next gate

Run the corrected v0.25 workflow on the new commit. Verify combined manifest counts and the student training stage, then inspect student and teacher held-out reports. Do not claim a model-quality improvement from pseudo-label acceptance, training completion, or loss alone.
