# Stateful Hindi ASR sessions

This module provides a resumable session contract around a pluggable recognizer. It is designed for long-lived voice-agent sessions, live captions and telephony gateways.

## Session guarantees

- A SQLite worker lease gives one worker exclusive ownership of each open session. The default lease is 60 seconds and is renewed as chunks arrive.
- CPU decoding is bounded by a worker-wide inference semaphore. The default is one simultaneous decode across all sessions, independent of WebSocket thread-pool concurrency; configure `SessionConfig(max_parallel_inference=N)` only after measuring CPU saturation, p95 latency and memory on the target host.
- A second worker cannot resume an actively leased session. After a crashed worker's lease expires, another worker can claim it and replay from the last committed sequence. The previous worker is fenced from further writes.
- Transcript-segment insertion and committed-cursor advancement occur in one SQLite transaction and verify the current owner.
- WebSocket session creation, chunk inference, and finalization run through Starlette's worker thread pool. CPU decoding therefore does not block the ASGI event loop for unrelated connections.
- Strict monotonic chunk sequence numbers; out-of-order data is rejected.
- Duplicate chunks are idempotently acknowledged.
- Finalized transcript segments and committed sequence cursors survive a worker restart through a SQLite journal.
- Only transcript segments and session metadata are stored. Raw PCM is held in process memory and is not written to disk.
- After a worker restart, the client resumes from \`resume_from_sequence\`; uncommitted chunks must be replayed.
- Explicit end-of-utterance markers avoid fragile energy-only endpointing.
- Chunk, utterance, session-duration and concurrent-session limits bound resource use.
- A recognizer backend is injected through an offline or stateful-online interface.

## Two execution modes

### Offline CTC (currently benchmarked Hindi backend)

\`SherpaOfflineCTCBackend\` adapts the pinned Hindi IndicConformer INT8 ONNX model. It re-decodes the accumulated utterance for partial hypotheses. This is convenient for a functional prototype but it is **not native low-latency streaming**; later partials reprocess earlier audio.

### Stateful online RNN-T / Transducer (adapter implemented; Hindi checkpoint not yet validated)

\`SherpaOnlineTransducerBackend\` wraps sherpa-onnx's online transducer API. It creates one online stream per session, accepts only newly received chunk samples, decodes ready frames while keeping encoder/predictor state, and finalizes at explicit utterance boundaries.

Example construction:

~~~python
backend = SherpaOnlineTransducerBackend(
    encoder_path="online-encoder.onnx",
    decoder_path="online-decoder.onnx",
    joiner_path="online-joiner.onnx",
    tokens_path="tokens.txt",
    threads=2,
)
manager = StreamingSessionManager(backend, SessionJournal("state/sessions.sqlite"))
~~~

The adapter is architecture-ready, but this repository does not yet contain a validated Hindi online encoder/decoder/joiner checkpoint. Do not claim a production Hindi streaming latency until a permitted checkpoint is integrated and measured for partial latency, stable-token latency, endpoint delay, RTF, memory, long-session drift and reconnect behavior.

## Quick API

The same session contract works with either backend:

~~~python
session = manager.create_session()
sid = session["session_id"]

manager.push_chunk(sid, 0, pcm_16k_float32)
manager.push_chunk(sid, 1, pcm_16k_float32, end_of_utterance=True)
manager.close_session(sid)
~~~

The client should retain every uncommitted chunk until it receives a final response with an updated \`last_committed_sequence\`. On reconnect, it calls \`resume_session\` and replays from \`resume_from_sequence\`. Encoder state is intentionally rebuilt after a worker restart, so replay is required for the uncommitted portion.



## Authenticated WebSocket API

Install the optional serving dependencies:

~~~bash
python -m pip install -r research/serving/requirements.txt
~~~

Create the manager with a real online Hindi transducer checkpoint and expose it through FastAPI:

~~~python
import os
import uvicorn
from research.serving.session_engine import (
    SessionJournal,
    SessionConfig,
    StreamingSessionManager,
    SherpaOnlineTransducerBackend,
)
from research.serving.websocket_api import create_app

backend = SherpaOnlineTransducerBackend(
    encoder_path="320ms/encoder.int8.onnx",
    decoder_path="320ms/decoder.int8.onnx",
    joiner_path="320ms/joiner-hi.int8.onnx",
    tokens_path="320ms/tokens.txt",
    threads=2,
)
manager = StreamingSessionManager(
    backend,
    SessionJournal("state/sessions.sqlite"),
    SessionConfig(max_chunk_seconds=2.0, max_utterance_seconds=30.0),
)
app = create_app(manager, api_token=os.environ["SOVEREIGN_API_TOKEN"])
uvicorn.run(app, host="127.0.0.1", port=8080)
~~~

Connect to \`ws://127.0.0.1:8080/ws/asr\` with the header \`Authorization: Bearer <token>\`. Send \`{"action":"start"}\`, then monotonically increasing \`audio\` messages with base64-encoded mono 16 kHz PCM16LE chunks. Set \`end_of_utterance=true\` on the final chunk. On reconnect, send \`{"action":"resume","session_id":"..." }\`; the server returns \`resume_from_sequence\`. Keep and replay uncommitted audio chunks from that sequence. The WebSocket disconnect does not automatically close a session.

Each chunk is bounded by \`max_chunk_seconds\`. Invalid base64, wrong sample rate, out-of-order sequence numbers, and oversized audio are rejected. Authentication uses a bearer token of at least 24 characters. Use TLS/WSS at the deployment edge; do not place API tokens in URLs.


## Two-stage accuracy refinement

The session manager supports an optional \`final_backend\`. This enables the product pattern:

1. Use a stateful online transducer for low-latency partial hypotheses while the user is speaking.
2. At end-of-utterance, emit the online model's final hypothesis.
3. Run a second, offline accuracy backend on the complete in-memory utterance and commit the refined text as the durable final transcript.
4. Return both \`online_final_text\` and refined \`final_text\`, plus separate online-finalization and refinement latency measurements.

For the current Hindi candidate stack, the intended combination is Indic-Lekhan Zipformer 320/640 ms for streaming partials and IndicConformer INT8 ONNX for endpoint refinement. The IndicConformer score is a separately measured reference result; the end-to-end cascade still requires its own benchmark. This approach trades a short endpoint refinement delay and additional memory for much stronger final accuracy than the small streaming transducer alone.

~~~python
online = SherpaOnlineTransducerBackend(
    encoder_path="640ms/encoder.int8.onnx",
    decoder_path="640ms/decoder.int8.onnx",
    joiner_path="640ms/joiner-hi.int8.onnx",
    tokens_path="640ms/tokens.txt",
    threads=1,
)
accurate_final = SherpaOfflineCTCBackend(
    model_path="model.int8.onnx",
    tokens_path="indicconformer-tokens.txt",
    threads=1,
)
manager = StreamingSessionManager(
    online,
    SessionJournal("state/sessions.sqlite"),
    final_backend=accurate_final,
)
~~~

This is a product design, not yet a reported end-to-end measurement. The online Zipformer is CC-BY-4.0 and requires attribution; the IndicConformer community conversion declares MIT, with AI4Bharat attribution and upstream data terms to review.

## Deployment notes for stable, low-latency sessions

- Use a shared, durable SQLite database only when all workers can access the same filesystem with reliable SQLite locking; otherwise replace `SessionJournal` with a transactional shared database and preserve its claim/renew/fenced-commit contract.
- Keep the worker lease longer than the maximum expected finalization time. If a client reconnects while the prior worker lease is still active, retry resume after the lease expires rather than opening a second owner.
- The WebSocket transport offloads inference to a worker thread, but the model backend still needs capacity planning. Bound concurrent sessions to available CPU/RAM and avoid starting duplicate model instances per connection.
- Send 320–640 ms audio chunks for the current Indic-Lekhan checkpoint family; test both profiles on the target hardware. The 320 ms profile lowers buffering delay; 640 ms was more accurate on the small fixed FLEURS sample but waits longer before the first partial.
- A final offline refinement is a separate latency budget. Expose its duration independently from first partial and online finalization; never call an offline-refined final "instant".
- Apply TLS/WSS, secret rotation, origin checks and authenticated session ownership at the deployment edge. Do not put bearer tokens in URLs or logs.
