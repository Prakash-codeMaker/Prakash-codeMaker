# SOVEREIGN Hindi FLEURS CPU pilot

This separate GitHub branch runs a bounded, real-speech Hindi experiment on a standard GitHub-hosted Linux runner. Standard runners are free in public repositories. No Google login, gated Hugging Face token, paid GPU, paid API, or metered inference provider is used.

## Dataset

Google FLEURS, Hindi India config `hi_in`, CC-BY-4.0. The official dataset card says the training speakers differ from validation/test speakers. The public Parquet schema does not expose per-row speaker IDs, so the exporter records an explicit split sentinel and omits speaker-cluster confidence intervals unless real IDs are supplied. Source: https://huggingface.co/datasets/google/fleurs

Attribution: Google Research / FLEURS contributors. License: https://creativecommons.org/licenses/by/4.0/

## Run

Pushing this branch triggers `.github/workflows/sovereign-fleurs-cpu.yml`. It downloads a bounded sample, runs the SOVEREIGN regression tests, trains the original random-initialized Dense CTC model for two small epochs, evaluates on an untouched test split, and uploads checkpoint/prediction/report artifacts.

The experiment is a CPU pilot, not a leaderboard result. It cannot establish superiority over Sarvam, Gemini, SraVaani or Qwen. It is designed to produce the first checkpoint trained on actual human speech without asking the user to log in or incur a charge.

No raw audio is committed to this repository or uploaded as an artifact.
