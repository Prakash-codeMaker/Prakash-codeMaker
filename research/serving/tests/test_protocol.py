from __future__ import annotations

import base64
import unittest

import numpy as np

from research.serving.protocol import decode_pcm16le_base64


class AudioProtocolTests(unittest.TestCase):
    def test_pcm16le_decodes_to_float32(self):
        samples = np.asarray([-32768, -16384, 0, 16384, 32767], dtype="<i2")
        encoded = base64.b64encode(samples.tobytes()).decode("ascii")
        result = decode_pcm16le_base64(encoded)
        self.assertEqual(result.dtype, np.float32)
        self.assertEqual(result.shape, (5,))
        self.assertAlmostEqual(float(result[0]), -1.0)
        self.assertAlmostEqual(float(result[2]), 0.0)
        self.assertGreater(float(result[-1]), 0.99)

    def test_rejects_wrong_rate(self):
        payload = base64.b64encode(np.zeros(10, dtype="<i2").tobytes()).decode("ascii")
        with self.assertRaisesRegex(ValueError, "16 kHz"):
            decode_pcm16le_base64(payload, sample_rate=48_000)

    def test_rejects_invalid_base64(self):
        with self.assertRaisesRegex(ValueError, "base64"):
            decode_pcm16le_base64("not base64!")

    def test_rejects_empty_and_odd_byte_payloads(self):
        with self.assertRaisesRegex(ValueError, "non-empty"):
            decode_pcm16le_base64("")
        odd = base64.b64encode(b"x").decode("ascii")
        with self.assertRaisesRegex(ValueError, "even number"):
            decode_pcm16le_base64(odd)

    def test_rejects_oversized_chunks_before_decode(self):
        samples = np.zeros(16_000 * 3, dtype="<i2")
        encoded = base64.b64encode(samples.tobytes()).decode("ascii")
        with self.assertRaisesRegex(ValueError, "exceeds"):
            decode_pcm16le_base64(encoded, max_seconds=2.0)


if __name__ == "__main__":
    unittest.main()
