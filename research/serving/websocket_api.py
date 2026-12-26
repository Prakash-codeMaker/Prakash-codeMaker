from __future__ import annotations

"""Authenticated FastAPI WebSocket transport for SOVEREIGN ASR sessions.

Protocol (JSON):
  {"action":"start"} 
  {"action":"resume","session_id":"..."}
  {"action":"audio","sequence":0,"sample_rate":16000,
   "pcm16le_b64":"...","end_of_utterance":false}
  {"action":"close"}

Each audio message is one mono 16 kHz PCM16LE chunk. The server stores only
transcript text/session cursors; raw audio is decoded into process memory only.
"""

import hmac
import json

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from starlette.concurrency import run_in_threadpool

from research.serving.protocol import decode_pcm16le_base64
from research.serving.session_engine import SessionError, StreamingSessionManager


def _authorized(websocket: WebSocket, expected_token: str) -> bool:
    header = ""
    for key, value in websocket.scope.get("headers", []):
        if key.decode("latin-1").lower() == "authorization":
            header = value.decode("latin-1")
            break
    supplied = header[7:].strip() if header.lower().startswith("bearer ") else ""
    return bool(supplied) and hmac.compare_digest(supplied, expected_token)


def create_app(manager: StreamingSessionManager, *, api_token: str) -> FastAPI:
    if not api_token or len(api_token) < 24:
        raise ValueError("api_token must contain at least 24 characters")
    app = FastAPI(
        title="SOVEREIGN Hindi ASR",
        version="0.1.0",
        description="Authenticated, resumable streaming ASR over WebSocket.",
    )

    @app.websocket("/ws/asr")
    async def asr_socket(websocket: WebSocket):
        if not _authorized(websocket, api_token):
            await websocket.close(code=1008, reason="unauthorized")
            return
        await websocket.accept()
        session_id: str | None = None
        try:
            while True:
                message = await websocket.receive_json()
                if not isinstance(message, dict):
                    await websocket.send_json({"type": "error", "error": "message must be a JSON object"})
                    continue

                action = str(message.get("action") or "")
                if action == "start":
                    if session_id is not None:
                        await websocket.send_json({"type": "error", "error": "session already attached"})
                        continue
                    state = await run_in_threadpool(manager.create_session)
                    session_id = state["session_id"]
                    await websocket.send_json({"type": "session_started", **state})
                    continue

                if action == "resume":
                    if session_id is not None:
                        await websocket.send_json({"type": "error", "error": "session already attached"})
                        continue
                    requested_id = str(message.get("session_id") or "").strip()
                    if not requested_id:
                        await websocket.send_json({"type": "error", "error": "session_id is required"})
                        continue
                    state = await run_in_threadpool(manager.resume_session, requested_id)
                    session_id = requested_id
                    await websocket.send_json({"type": "session_resumed", **state})
                    continue

                if action == "audio":
                    if session_id is None:
                        await websocket.send_json({"type": "error", "error": "start or resume a session first"})
                        continue
                    sequence = message.get("sequence")
                    if not isinstance(sequence, int) or isinstance(sequence, bool) or sequence < 0:
                        await websocket.send_json({"type": "error", "error": "sequence must be a non-negative integer"})
                        continue
                    sample_rate_value = message.get("sample_rate", 16_000)
                    if not isinstance(sample_rate_value, int) or isinstance(sample_rate_value, bool):
                        raise ValueError("sample_rate must be an integer")
                    sample_rate = sample_rate_value
                    end_flag = message.get("end_of_utterance", False)
                    if not isinstance(end_flag, bool):
                        raise ValueError("end_of_utterance must be a JSON boolean")
                    pcm = decode_pcm16le_base64(
                        message.get("pcm16le_b64"),
                        sample_rate=sample_rate,
                        max_seconds=manager.config.max_chunk_seconds,
                    )
                    # CPU inference must never run on the ASGI event loop:
                    # one slow utterance must not stall unrelated WebSocket sessions.
                    state = await run_in_threadpool(
                        manager.push_chunk,
                        session_id,
                        sequence,
                        pcm,
                        sample_rate=sample_rate,
                        end_of_utterance=end_flag,
                    )
                    event_type = "final" if state.get("final_text") is not None else "partial"
                    await websocket.send_json({"type": event_type, **state})
                    continue

                if action == "close":
                    if session_id is None:
                        await websocket.send_json({"type": "error", "error": "no attached session"})
                        continue
                    flush = message.get("flush", True)
                    if not isinstance(flush, bool):
                        raise ValueError("flush must be a JSON boolean")
                    state = await run_in_threadpool(
                        manager.close_session,
                        session_id,
                        flush=flush,
                    )
                    await websocket.send_json({"type": "session_closed", **state})
                    session_id = None
                    await websocket.close(code=1000)
                    return

                await websocket.send_json({"type": "error", "error": f"unsupported action: {action}"})

        except WebSocketDisconnect:
            # Leave an open session resumable. The client replays uncommitted
            # chunks after resume_from_sequence if the worker has restarted.
            return
        except (SessionError, ValueError, TypeError) as exc:
            try:
                await websocket.send_json({"type": "error", "error": str(exc)[:300]})
                await websocket.close(code=1008, reason="invalid session or audio message")
            except Exception:
                return

    return app
