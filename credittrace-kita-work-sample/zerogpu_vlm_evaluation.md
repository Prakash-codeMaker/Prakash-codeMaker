# Optional no-cost VLM smoke evaluation

The live Space config declares `/run_router` with nine inputs: model name, prompt text, base64 image data URL, token limit, temperature, top-p, top-k, repetition penalty and GPU timeout. The runner sends only the generated synthetic statement image and selects the Qwen2.5-VL-3B-Instruct option.

The deterministic CI suite remains the release gate. A separate, best-effort smoke step optionally calls the public Hugging Face Space `prithivMLmods/Qwen3-VL-Outpost` and selects its **Qwen2.5-VL-3B-Instruct** model option. The request contains only CreditTrace's synthetic statement fixture.

- Space: https://huggingface.co/spaces/prithivMLmods/Qwen3-VL-Outpost
- Model: https://huggingface.co/Qwen/Qwen2.5-VL-3B-Instruct
- Client: Gradio Python client, using the public Space's `/run_router` endpoint (confirmed from its live Gradio config)
- Authentication: none; no HF token or user secret is passed
- Billing: the runner uses only Hugging Face's documented unauthenticated ZeroGPU quota (2 GPU minutes per day). It does not configure an Inference Endpoint, HF Job, paid API, or payment method. A quota/queue error is captured as `not_run`; there is no paid fallback.
- Output: `artifacts/zerogpu_vlm_results.json`, uploaded as a GitHub Actions artifact

The CI step is best-effort and does not gate deterministic tests. If the Space is paused, queues too long, exceeds the free anonymous quota, or returns an invalid response, the report records the failure and the rest of CI remains green.

## Interpretation

This is a one-page, seven-transaction synthetic smoke test, not a representative OCR benchmark. The Tesseract comparison is valid only for the exact same raster. The VLM schema validator requires each extracted value to include visible text and a normalized bounding box; ungrounded field values are rejected. Wall time includes Space connection, file upload, queueing and generation, so it is not GPU-only inference latency. The Space does not expose token usage or reliable cost metadata to this client; token counts are recorded as unavailable.

A successful run can show whether this model/Space can pass the current strict evidence contract on this one fixture. It cannot establish superiority, generalization to real bank statements, fraud-detection performance, or lending fitness. Additional held-out layouts, institutions, scanned/noisy pages and failure cases are required before any comparative claim.
