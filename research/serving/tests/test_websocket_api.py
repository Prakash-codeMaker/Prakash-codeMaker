from __future__ import annotations

import unittest

from research.serving.websocket_api import _authorized


class FakeWebSocket:
    def __init__(self, headers):
        self.scope = {
            "headers": [
                (key.lower().encode("latin-1"), value.encode("latin-1"))
                for key, value in headers.items()
            ]
        }


class WebSocketAuthTests(unittest.TestCase):
    def test_accepts_exact_bearer_token(self):
        socket = FakeWebSocket({"Authorization": "Bearer " + "s" * 32})
        self.assertTrue(_authorized(socket, "s" * 32))

    def test_rejects_missing_and_wrong_tokens(self):
        self.assertFalse(_authorized(FakeWebSocket({}), "s" * 32))
        self.assertFalse(
            _authorized(FakeWebSocket({"Authorization": "Bearer " + "x" * 32}), "s" * 32)
        )

    def test_rejects_non_bearer_authorization(self):
        socket = FakeWebSocket({"Authorization": "Basic " + "s" * 32})
        self.assertFalse(_authorized(socket, "s" * 32))


if __name__ == "__main__":
    unittest.main()
