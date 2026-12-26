# Stateful Hindi ASR sessions

This module provides a resumable session contract around a pluggable recognizer. It is designed for long-lived voice-agent sessions, live captions and telephony gateways.

## Guarantees

- Strict monotonic chunk sequence numbers; out-of-order data is rejected.
- Duplicate chunks are idempotently acknowledged.
- Finalized transcript segments and committed sequence cursors survive a worker restart through a SQLite journal.
- Only final text and session metadata are stored. Raw audio buffers remain in process memory and are not written to disk.
- After a worker restart, the client resumes from resume_from_sequence; uncommitted chunks must be replayed.
- Explicit end-of-utterance markers avoid making a fragile energy-only endpointing decision.
- Chunk, utterance, session-duration and concurrent-session limits bound memory and resource usage.
- The ASR backend is injected through a small protocol; the supplied adapter uses the pinned Hindi IndicConformer sherpa-onnx CTC export.

## Important streaming limitation

The currently benchmarked IndicConformer export is an offline CTC recognizer. This session wrapper can emit periodic partial hypotheses by re-decoding the current utterance, but that is not equivalent to a native stateful transducer stream. It may reprocess earlier audio on each partial. No 150 ms first-token or native-streaming claim is made.

To reach production streaming, replace SherpaOfflineCTCBackend with an online Conformer/RNN-T/TDT backend that carries encoder/predictor state across chunks. The session protocol and persistence contract can remain unchanged.

## Quick API

~~~python
manager = StreamingSessionManager(
    SherpaOfflineCTCBackend("model.int8.onnx", "tokens.txt", threads=2),
    SessionJournal("state/sessions.sqlite"),
)
session = manager.create_session()
sid = session["session_id"]

manager.push_chunk(sid, 0, pcm_16k_float32)
manager.push_chunk(sid, 1, pcm_16k_float32, end_of_utterance=True)
manager.close_session(sid)
~~~

The client should retain every uncommitted chunk until it receives a final response with an updated last_committed_sequence. On reconnect, it calls resume_session and replays from resume_from_sequence.
