from __future__ import annotations

import unittest
import asyncio
import base64
import threading
from types import SimpleNamespace

from research.serving.websocket_api import _authorized, create_app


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


class FakeSessionManager:
    def __init__(self):
        self.config = SimpleNamespace(max_chunk_seconds=2.0)
        self.thread_ids = []

    def create_session(self):
        self.thread_ids.append(threading.get_ident())
        return {"session_id": "session-1", "status": "open"}

    def push_chunk(self, session_id, sequence, pcm, *, sample_rate, end_of_utterance):
        self.thread_ids.append(threading.get_ident())
        return {"session_id": session_id, "final_text": "नमस्ते", "last_committed_sequence": sequence}

    def close_session(self, session_id, *, flush=True):
        self.thread_ids.append(threading.get_ident())
        return {"session_id": session_id, "status": "closed"}


class FakeAsyncWebSocket:
    def __init__(self, messages):
        self.scope = {
            "headers": [(b"authorization", b"Bearer " + b"s" * 32)]
        }
        self.messages = list(messages)
        self.sent = []
        self.accepted = False
        self.closed = False

    async def accept(self):
        self.accepted = True

    async def receive_json(self):
        return self.messages.pop(0)

    async def send_json(self, value):
        self.sent.append(value)

    async def close(self, code=1000, reason=None):
        self.closed = True


class WebSocketThreadingTests(unittest.IsolatedAsyncioTestCase):
    async def test_cpu_session_methods_run_outside_the_asgi_event_loop_thread(self):
        manager = FakeSessionManager()
        app = create_app(manager, api_token="s" * 32)
        route = next(route for route in app.routes if getattr(route, "path", None) == "/ws/asr")
        payload = base64.b64encode(b"\x00\x00" * 1600).decode("ascii")
        websocket = FakeAsyncWebSocket([
            {"action": "start"},
            {
                "action": "audio",
                "sequence": 0,
                "sample_rate": 16000,
                "pcm16le_b64": payload,
                "end_of_utterance": True,
            },
            {"action": "close", "flush": True},
        ])
        event_loop_thread = threading.get_ident()

        await route.endpoint(websocket)

        self.assertTrue(websocket.accepted)
        self.assertTrue(websocket.closed)
        self.assertEqual(len(manager.thread_ids), 3)
        self.assertTrue(all(thread_id != event_loop_thread for thread_id in manager.thread_ids))
        self.assertEqual([item["type"] for item in websocket.sent], [
            "session_started", "final", "session_closed"
        ])


if __name__ == "__main__":
    unittest.main()
