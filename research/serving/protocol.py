from __future__ import annotations

import base64
import binascii

import numpy as np


def decode_pcm16le_base64(
    encoded: str,
    *,
    sample_rate: int = 16_000,
    max_seconds: float = 2.0,
) -> np.ndarray:
    """Decode one bounded mono PCM16LE WebSocket audio chunk into float32."""
    if sample_rate != 16_000:
        raise ValueError("Only 16 kHz mono PCM16LE is supported")
    if not isinstance(encoded, str) or not encoded:
        raise ValueError("pcm16le_b64 must be a non-empty base64 string")
    max_bytes = int(sample_rate * max_seconds * 2)
    # Reject oversized base64 before decoding to cap memory amplification.
    if len(encoded) > ((max_bytes + 2) // 3) * 4 + 8:
        raise ValueError(f"Audio chunk exceeds {max_seconds:.2f} seconds")
    try:
        payload = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("pcm16le_b64 is not valid base64") from exc
    if not payload or len(payload) % 2:
        raise ValueError("PCM16LE payload must contain a non-empty even number of bytes")
    if len(payload) > max_bytes:
        raise ValueError(f"Audio chunk exceeds {max_seconds:.2f} seconds")
    samples = np.frombuffer(payload, dtype="<i2").astype(np.float32)
    return samples / 32768.0
