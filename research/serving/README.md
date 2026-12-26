# Stateful Hindi ASR sessions

This module provides a resumable session contract around a pluggable recognizer. It is designed for long-lived voice-agent sessions, live captions and telephony gateways.

## Session guarantees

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

