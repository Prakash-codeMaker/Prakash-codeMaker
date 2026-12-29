"""Provider-neutral adapter for OpenAI-compatible multimodal endpoints.

Supports local vLLM/SGLang servers and compatible hosted endpoints. It only returns
candidate field extraction; deterministic CreditTrace code performs any arithmetic.
"""
from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from credittrace.vision.qwen2_5_vl import PROMPT, extract_json_object, validate_output


@dataclass
class EndpointVLMResult:
    raw_text: str
    parsed: dict[str, Any]
    latency_ms: float
    input_tokens: int
    output_tokens: int
    model_name: str
    provider_response_id: str | None = None
    estimated_cost_usd: float | None = None


class OpenAICompatibleVLMExtractor:
    """Call a multimodal chat-completions endpoint with an image and extraction schema."""

    def __init__(self, base_url: str, model_name: str, api_key: str | None = None,
                 timeout_seconds: int = 180, max_tokens: int = 4096) -> None:
        base_url = base_url.strip().rstrip("/")
        if not base_url.startswith(("http://", "https://")):
            raise ValueError("VLM endpoint must be an http:// or https:// URL")
        self.endpoint_url = base_url if base_url.endswith("/chat/completions") else base_url + "/chat/completions"
        self.model_name = model_name
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.max_tokens = max_tokens

    @classmethod
    def from_environment(cls, base_url: str, model_name: str,
                         api_key_env: str = "CREDITTRACE_VLM_API_KEY", **kwargs):
        return cls(base_url=base_url, model_name=model_name, api_key=os.environ.get(api_key_env), **kwargs)

    @staticmethod
    def _message_text(content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            return "\n".join(item["text"] for item in content if isinstance(item, dict) and isinstance(item.get("text"), str))
        raise ValueError("VLM endpoint returned unsupported message content")

    def extract(self, image_path: str | Path) -> EndpointVLMResult:
        path = Path(image_path)
        if not path.is_file():
            raise FileNotFoundError(path)
        suffix = path.suffix.casefold()
        mime_by_suffix = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
        if suffix not in mime_by_suffix:
            raise ValueError("VLM image must be a PNG, JPEG or WebP file")
        encoded = base64.b64encode(path.read_bytes()).decode("ascii")
        data_url = f"data:{mime_by_suffix[suffix]};base64,{encoded}"
        payload = {
            "model": self.model_name,
            "temperature": 0,
            "max_tokens": self.max_tokens,
            "messages": [{
                "role": "user",
                "content": [
                    {"type": "text", "text": PROMPT},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            }],
        }
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            self.endpoint_url, data=json.dumps(payload).encode("utf-8"),
            headers=headers, method="POST",
        )
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                response_payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:2000]
            raise RuntimeError(f"VLM endpoint returned HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"Could not reach VLM endpoint: {exc.reason}") from exc
        latency_ms = (time.perf_counter() - start) * 1000
        try:
            choice = response_payload["choices"][0]
            raw_text = self._message_text(choice["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise ValueError("VLM endpoint response did not contain choices[0].message.content") from exc
        parsed = validate_output(extract_json_object(raw_text))
        usage = response_payload.get("usage") or {}
        return EndpointVLMResult(
            raw_text=raw_text, parsed=parsed, latency_ms=latency_ms,
            input_tokens=int(usage.get("prompt_tokens", 0) or 0),
            output_tokens=int(usage.get("completion_tokens", 0) or 0),
            model_name=str(response_payload.get("model") or self.model_name),
            provider_response_id=response_payload.get("id"),
            estimated_cost_usd=None,
        )
