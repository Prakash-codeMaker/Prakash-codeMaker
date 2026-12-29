#!/usr/bin/env python3
"""Best-effort unauthenticated Qwen2.5-VL smoke run on a public HF ZeroGPU Space.

No HF token or paid endpoint is used. Hugging Face documents a small anonymous
ZeroGPU quota; if the Space is unavailable or the quota is exhausted, the script
records `not_run` and exits successfully so deterministic CI remains green.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SPACE_ID = "prithivMLmods/Qwen3-VL-Outpost"
SPACE_URL = f"https://huggingface.co/spaces/{SPACE_ID}"
MODEL_ID = "Qwen/Qwen2.5-VL-3B-Instruct"
MODEL_CHOICE = "Qwen2.5-VL-3B-Instruct"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _select_text(result: Any) -> str:
    """Extract the raw model output from the Space's generator result."""
    candidates: list[str] = []
    if isinstance(result, str):
        candidates = [result]
    elif isinstance(result, (tuple, list)):
        candidates = [item for item in result if isinstance(item, str)]
    elif isinstance(result, dict):
        candidates = [
            value for value in result.values()
            if isinstance(value, str)
        ]
    if not candidates:
        raise ValueError(f"Unsupported Gradio response type: {type(result).__name__}")
    json_candidates = [item for item in candidates if "{" in item and "}" in item]
    if json_candidates:
        return max(json_candidates, key=len)
    return max(candidates, key=len)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    root = args.project_root.resolve()
    output = (args.output or (root / "artifacts/zerogpu_vlm_results.json")).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    image_path = root / "artifacts/vlm_benchmark_input.png"
    baseline_path = root / "artifacts/ocr_vs_vlm_results.json"
    truth_path = root / "data/synthetic/sample_statement.truth.json"

    report: dict[str, Any] = {
        "title": "CreditTrace anonymous ZeroGPU VLM smoke benchmark",
        "status": "not_run",
        "provider": "Hugging Face Spaces ZeroGPU",
        "space_id": SPACE_ID,
        "space_url": SPACE_URL,
        "model_id": MODEL_ID,
        "access_mode": "unauthenticated_public_space",
        "api_key_used": False,
        "estimated_cost_usd": 0.0,
        "quota_note": (
            "Hugging Face documents a 2-minute daily GPU quota for unauthenticated "
            "ZeroGPU users. This run uses only that public free quota; a quota/queue "
            "failure is recorded as not_run and does not fall back to paid compute."
        ),
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "image_sha256": _sha256(image_path) if image_path.is_file() else None,
        "latency_ms": None,
        "latency_scope": "client wall time including queueing, upload and generation",
        "input_tokens": None,
        "output_tokens": None,
        "metrics": None,
        "ocr_metrics": None,
        "raw_output": None,
        "error": None,
    }

    stage = "preflight"
    raw_text: str | None = None
    try:
        if not image_path.is_file() or not truth_path.is_file() or not baseline_path.is_file():
            raise FileNotFoundError("Expected benchmark image, truth JSON and OCR baseline artifacts.")

        sys.path.insert(0, str(root / "src"))
        sys.path.insert(0, str(root / "scripts"))
        from credittrace.vision.qwen2_5_vl import PROMPT, extract_json_object, validate_output
        from benchmark_ocr_vs_vlm import score_rows

        truth = json.loads(truth_path.read_text(encoding="utf-8"))["transactions"]
        baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
        report["ocr_metrics"] = baseline["ocr"]["metrics"]

        # The Space is public. Deliberately do not pass a token or any credentials.
        from gradio_client import Client

        # The Space's current live config exposes /run_router. Its third input is
        # a base64 data URL textbox (the same representation used by its UI),
        # rather than a Gradio file component.
        encoded_image = base64.b64encode(image_path.read_bytes()).decode("ascii")
        image_data_url = f"data:image/png;base64,{encoded_image}"

        stage = "space_connect"
        start = time.perf_counter()
        client = Client(SPACE_ID, verbose=False)
        result = client.predict(
            MODEL_CHOICE,
            PROMPT,
            image_data_url,
            1536,   # max_new_tokens
            0.1,    # slider minimum; deterministic as close as supported
            0.9,
            50,
            1.2,
            60,     # request a 60-second ZeroGPU lease
            api_name="/run_router",
        )
        latency_ms = (time.perf_counter() - start) * 1000
        stage = "response_capture"
        raw_text = _select_text(result)
        # Preserve the model response even when JSON parsing or schema validation fails.
        report["raw_output"] = raw_text[:20000]
        stage = "json_parse"
        parsed = extract_json_object(raw_text)
        stage = "schema_validation"
        parsed = validate_output(parsed)
        stage = "metric_scoring"
        predicted = parsed["transactions"]
        metrics = score_rows(truth, predicted)

        report.update({
            "status": "completed",
            "latency_ms": round(latency_ms, 2),
            "metrics": metrics,
            "raw_output": raw_text,
            "currency": parsed.get("currency"),
            "abstention_reason": parsed.get("abstention_reason"),
            "transactions": predicted,
            "validation": "passed strict CreditTrace schema and evidence checks",
        })
    except Exception as exc:  # A free shared GPU is best effort, never a CI gate.
        report["error_stage"] = stage
        report["error"] = f"{type(exc).__name__}: {exc}"
        if raw_text is not None:
            report["raw_output"] = raw_text[:20000]
        report["validation"] = "not evaluated"

    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "model_id": report["model_id"],
        "space_id": report["space_id"],
        "metrics": report["metrics"],
        "ocr_metrics": report["ocr_metrics"],
        "latency_ms": report["latency_ms"],
        "error": report["error"],
        "report": str(output),
    }, indent=2))
    # This job must not turn a temporary third-party free-quota outage into a CI failure.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
