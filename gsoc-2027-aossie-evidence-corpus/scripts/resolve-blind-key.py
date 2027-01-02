#!/usr/bin/env python3
"""Resolve a future CI blind-pair mapping locally using the private M1_BLIND_SEED."""
import argparse
import hashlib
import hmac
import os

VULNERABLE = "fb3816fa964b4f8f1ce86ad5393b088e06229834"
FIXED = "5e6f540d249afcaeaf76ab95517d0359fde883b0"

parser = argparse.ArgumentParser()
parser.add_argument("run_id", help="GitHub Actions run ID")
args = parser.parse_args()

seed = os.environ.get("M1_BLIND_SEED")
if not seed or len(seed) < 64:
    raise SystemExit("Set M1_BLIND_SEED to the private 256-bit hex value from your coordinator key file.")
digest = hmac.new(seed.encode(), ("aossie-m1-blind-v3:" + args.run_id).encode(), hashlib.sha256).digest()
if digest[0] & 1 == 0:
    a, b = ("VULNERABLE", VULNERABLE), ("FIXED", FIXED)
else:
    a, b = ("FIXED", FIXED), ("VULNERABLE", VULNERABLE)
print(f"Version-A: {a[0]} ({a[1]})")
print(f"Version-B: {b[0]} ({b[1]})")
