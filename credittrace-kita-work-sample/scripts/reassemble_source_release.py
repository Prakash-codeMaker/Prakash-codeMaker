#!/usr/bin/env python3
"""Reassemble and verify the standalone CreditTrace source archive from text parts."""
from __future__ import annotations

import argparse
import base64
import hashlib
from pathlib import Path

EXPECTED_SHA256 = "152bed654a0cfc5f140db98bb30924dcc32f49c717bff2163038f15c3b19a8a4"
PARTS_DIR = Path(__file__).resolve().parents[1] / ".release_payload"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("CreditTrace_v0.3.1_GitHub_Standalone.tar.gz"),
        help="Destination path for the reconstructed tar.gz archive",
    )
    args = parser.parse_args()

    parts = sorted(PARTS_DIR.glob("part*.b64"))
    if len(parts) != 16:
        raise SystemExit(f"Expected exactly 16 archive parts in {PARTS_DIR}; found {len(parts)}.")

    encoded = "".join(part.read_text(encoding="ascii").strip() for part in parts)
    try:
        payload = base64.b64decode(encoded, validate=True)
    except ValueError as exc:
        raise SystemExit(f"Archive payload is not valid base64: {exc}") from exc

    digest = hashlib.sha256(payload).hexdigest()
    if digest != EXPECTED_SHA256:
        raise SystemExit(f"SHA-256 mismatch: expected {EXPECTED_SHA256}, got {digest}.")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(payload)
    print(f"Verified {args.output} ({len(payload)} bytes), SHA-256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
