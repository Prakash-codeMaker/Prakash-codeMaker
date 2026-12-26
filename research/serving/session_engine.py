from __future__ import annotations

"""Durable session orchestration for chunked Hindi ASR.

The journal persists transcript/session metadata only. Raw PCM is held in memory
and is deliberately never written to disk. After a worker restart, the client
replays chunks after the last committed utterance boundary.
"""

from dataclasses import dataclass, field
from pathlib import Path
from threading import BoundedSemaphore, RLock
from typing import Protocol
import sqlite3
import time
import uuid

import numpy as np


class SessionError(RuntimeError):
    pass


class SequenceError(SessionError):
    pass


class SessionLimitError(SessionError):
    pass


class InferenceBusyError(SessionError):
    """Raised when the bounded CPU inference queue is saturated."""


class UtteranceTooLongError(SessionError):
    pass


class RecognizerBackend(Protocol):
    """Offline backend API; each partial/final call re-decodes an utterance."""

    def transcribe(self, waveform: np.ndarray) -> str: ...


class StatefulRecognizerBackend(Protocol):
    """Online backend API; decoder state is carried across audio chunks."""

    def create_stream(self) -> object: ...
    def accept_chunk(self, stream: object, waveform: np.ndarray) -> str: ...
    def finalize(self, stream: object) -> str: ...


@dataclass(frozen=True)
class SessionConfig:
    sample_rate: int = 16_000
    max_chunk_seconds: float = 2.0
    max_utterance_seconds: float = 30.0
    max_session_seconds: float = 8 * 60 * 60
    partial_interval_seconds: float = 1.0
    max_active_sessions: int = 32
    max_audio_amplitude: float = 1.0
    worker_lease_seconds: float = 60.0
    max_parallel_inference: int = 1
    inference_queue_timeout_seconds: float = 0.5


@dataclass
class _RuntimeSession:
    session_id: str
    next_sequence: int
    last_accepted_sequence: int
    committed_sequence: int
    total_audio_seconds: float
    buffer: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=np.float32))
    samples_at_last_partial: int = 0
    previous_partial: str = ""
    status: str = "open"
    backend_state: object | None = None
    lock: RLock = field(default_factory=RLock)


class SessionJournal:
    """SQLite journal of transcript metadata with an exclusive worker lease.

    Raw PCM is never persisted. A worker must own the lease to accept chunks or
    commit a segment; after a crashed worker's lease expires, another worker can
    claim the session and the client replays chunks after the committed cursor.
    """

    def __init__(self, database: str | Path = ":memory:") -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._db = sqlite3.connect(
            self.database,
            check_same_thread=False,
            timeout=30.0,
        )
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at REAL NOT NULL,
                status TEXT NOT NULL,
                last_committed_sequence INTEGER NOT NULL,
                total_audio_seconds REAL NOT NULL DEFAULT 0.0,
                owner_id TEXT,
                lease_expires_at REAL
            );
            CREATE TABLE IF NOT EXISTS segments (
                session_id TEXT NOT NULL,
                segment_index INTEGER NOT NULL,
                text TEXT NOT NULL,
                duration_seconds REAL NOT NULL,
                PRIMARY KEY (session_id, segment_index),
                FOREIGN KEY (session_id) REFERENCES sessions(session_id)
            );
            """
        )
        # Migrate existing local SQLite journals created by v0.1 before leases.
        columns = {
            str(row[1])
            for row in self._db.execute("PRAGMA table_info(sessions)").fetchall()
        }
        if "owner_id" not in columns:
            self._db.execute("ALTER TABLE sessions ADD COLUMN owner_id TEXT")
        if "lease_expires_at" not in columns:
            self._db.execute("ALTER TABLE sessions ADD COLUMN lease_expires_at REAL")
        self._db.commit()

    def create(self, session_id: str, owner_id: str, lease_seconds: float) -> None:
        now = time.time()
        with self._lock:
            self._db.execute(
                """
                INSERT INTO sessions(
                    session_id, created_at, status, last_committed_sequence,
                    total_audio_seconds, owner_id, lease_expires_at
                )
                VALUES(?, ?, 'open', -1, 0.0, ?, ?)
                """,
                (session_id, now, owner_id, now + lease_seconds),
            )
            self._db.commit()

    def claim(self, session_id: str, owner_id: str, lease_seconds: float) -> bool:
        """Atomically claim an open session if its prior worker lease expired."""
        now = time.time()
        with self._lock:
            with self._db:
                cursor = self._db.execute(
                    """
                    UPDATE sessions
                    SET owner_id = ?, lease_expires_at = ?
                    WHERE session_id = ?
                      AND status = 'open'
                      AND (
                        owner_id IS NULL
                        OR owner_id = ?
                        OR lease_expires_at IS NULL
                        OR lease_expires_at <= ?
                      )
                    """,
                    (owner_id, now + lease_seconds, session_id, owner_id, now),
                )
                return cursor.rowcount == 1

    def renew(self, session_id: str, owner_id: str, lease_seconds: float) -> bool:
        now = time.time()
        with self._lock:
            with self._db:
                cursor = self._db.execute(
                    """
                    UPDATE sessions SET lease_expires_at = ?
                    WHERE session_id = ? AND status = 'open' AND owner_id = ?
                    """,
                    (now + lease_seconds, session_id, owner_id),
                )
                return cursor.rowcount == 1

    def release(self, session_id: str, owner_id: str) -> None:
        with self._lock:
            with self._db:
                self._db.execute(
                    """
                    UPDATE sessions
                    SET owner_id = NULL, lease_expires_at = NULL
                    WHERE session_id = ? AND status = 'open' AND owner_id = ?
                    """,
                    (session_id, owner_id),
                )

    def get(self, session_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                """
                SELECT session_id, created_at, status, last_committed_sequence,
                       total_audio_seconds
                FROM sessions WHERE session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if row is None:
                return None
            segments = self._db.execute(
                "SELECT text FROM segments WHERE session_id = ? ORDER BY segment_index",
                (session_id,),
            ).fetchall()
            return {
                "session_id": row[0],
                "created_at": float(row[1]),
                "status": row[2],
                "last_committed_sequence": int(row[3]),
                "total_audio_seconds": float(row[4]),
                "segments": [item[0] for item in segments],
            }

    def commit_segment(
        self,
        session_id: str,
        segment_index: int,
        text: str,
        duration_seconds: float,
        committed_sequence: int,
        total_audio_seconds: float,
        owner_id: str,
        lease_seconds: float,
    ) -> None:
        now = time.time()
        with self._lock:
            try:
                self._db.execute("BEGIN IMMEDIATE")
                owner = self._db.execute(
                    "SELECT owner_id, status FROM sessions WHERE session_id = ?",
                    (session_id,),
                ).fetchone()
                if owner is None or owner[0] != owner_id or owner[1] != "open":
                    raise SessionError("session ownership was lost before transcript commit")
                self._db.execute(
                    """
                    INSERT INTO segments(session_id, segment_index, text, duration_seconds)
                    VALUES(?, ?, ?, ?)
                    """,
                    (session_id, segment_index, text, duration_seconds),
                )
                self._db.execute(
                    """
                    UPDATE sessions
                    SET last_committed_sequence = ?, total_audio_seconds = ?,
                        lease_expires_at = ?
                    WHERE session_id = ? AND owner_id = ? AND status = 'open'
                    """,
                    (
                        committed_sequence,
                        total_audio_seconds,
                        now + lease_seconds,
                        session_id,
                        owner_id,
                    ),
                )
                self._db.commit()
            except Exception:
                self._db.rollback()
                raise

    def set_status(self, session_id: str, status: str, owner_id: str) -> None:
        with self._lock:
            with self._db:
                cursor = self._db.execute(
                    """
                    UPDATE sessions
                    SET status = ?, owner_id = NULL, lease_expires_at = NULL
                    WHERE session_id = ? AND owner_id = ? AND status = 'open'
                    """,
                    (status, session_id, owner_id),
                )
                if cursor.rowcount != 1:
                    raise SessionError("session ownership was lost before close")

    def close(self) -> None:
        with self._lock:
            self._db.close()


class SherpaOfflineCTCBackend:
    """Adapter for the pinned Hindi IndicConformer sherpa-onnx CTC export.

    This is an offline model: partials require re-decoding the accumulated
    utterance and therefore do not provide native low-latency streaming.
    """

    mode = "offline_utterance_redecode"

    def __init__(self, model_path: str, tokens_path: str, threads: int = 2) -> None:
        if threads < 1:
            raise ValueError("threads must be positive")
        import sherpa_onnx

        self._recognizer = sherpa_onnx.OfflineRecognizer.from_nemo_ctc(
            model=model_path,
            tokens=tokens_path,
            num_threads=threads,
            sample_rate=16_000,
            feature_dim=80,
            decoding_method="greedy_search",
            provider="cpu",
            debug=False,
        )

    def transcribe(self, waveform: np.ndarray) -> str:
        audio = np.asarray(waveform, dtype=np.float32)
        if audio.ndim != 1 or audio.size == 0:
            raise ValueError("waveform must be a non-empty mono vector")
        stream = self._recognizer.create_stream()
        stream.accept_waveform(16_000, np.ascontiguousarray(audio))
        self._recognizer.decode_stream(stream)
        return str(stream.result.text or "").strip()


class SherpaOnlineTransducerBackend:
    """Stateful online sherpa-onnx RNN-T/Transducer adapter.

    Supply an actual online encoder/decoder/joiner checkpoint and its tokens.
    This adapter keeps one OnlineStream per user session and decodes only newly
    accepted frames; it does not reprocess the full utterance for each partial.
    """

    mode = "online_stateful_transducer"

    def __init__(
        self,
        *,
        encoder_path: str,
        decoder_path: str,
        joiner_path: str,
        tokens_path: str,
        threads: int = 2,
        sample_rate: int = 16_000,
        feature_dim: int = 80,
        provider: str = "cpu",
        tail_padding_seconds: float = 1.0,
    ) -> None:
        if threads < 1:
            raise ValueError("threads must be positive")
        if sample_rate != 16_000:
            raise ValueError("the current session protocol is fixed at 16 kHz")
        if tail_padding_seconds < 0 or tail_padding_seconds > 1:
            raise ValueError("tail_padding_seconds must be between 0 and 1")
        import sherpa_onnx

        self.sample_rate = sample_rate
        self.tail_padding_seconds = tail_padding_seconds
        self._recognizer = sherpa_onnx.OnlineRecognizer.from_transducer(
            tokens=tokens_path,
            encoder=encoder_path,
            decoder=decoder_path,
            joiner=joiner_path,
            num_threads=threads,
            sample_rate=sample_rate,
            feature_dim=feature_dim,
            decoding_method="greedy_search",
            enable_endpoint_detection=False,
            provider=provider,
        )

    def create_stream(self) -> object:
        return self._recognizer.create_stream()

    def _decode_ready(self, stream: object) -> str:
        while self._recognizer.is_ready(stream):
            self._recognizer.decode_stream(stream)
        result = self._recognizer.get_result(stream)
        # sherpa-onnx OnlineRecognizer.get_result() returns plain text.
        # Accept result objects too, since some wrappers expose a .text member.
        text = result if isinstance(result, str) else getattr(result, "text", result)
        import re
        return re.sub(r"<(?:hi|ta|te|ur)>", "", str(text or "")).strip()

    def accept_chunk(self, stream: object, waveform: np.ndarray) -> str:
        audio = np.asarray(waveform, dtype=np.float32)
        if audio.ndim != 1 or audio.size == 0:
            raise ValueError("waveform must be a non-empty mono vector")
        if not np.isfinite(audio).all():
            raise ValueError("waveform contains NaN or infinity")
        stream.accept_waveform(
            self.sample_rate,
            np.ascontiguousarray(audio, dtype=np.float32),
        )
        return self._decode_ready(stream)

    def finalize(self, stream: object) -> str:
        if self.tail_padding_seconds:
            tail = np.zeros(
                int(self.tail_padding_seconds * self.sample_rate),
                dtype=np.float32,
            )
            stream.accept_waveform(self.sample_rate, tail)
        stream.input_finished()
        return self._decode_ready(stream)


class StreamingSessionManager:
    """Sequence-safe, resumable sessions with offline or stateful online models.

    With a SherpaOnlineTransducerBackend, encoder/predictor state is maintained
    across chunks and only new audio is ingested. With SherpaOfflineCTCBackend,
    the active utterance is re-decoded for partial hypotheses. Explicit
    end_of_utterance markers define finalization and reset the model stream.
    """

    def __init__(
        self,
        backend: RecognizerBackend | StatefulRecognizerBackend,
        journal: SessionJournal,
        config: SessionConfig | None = None,
        final_backend: RecognizerBackend | None = None,
    ) -> None:
        self.backend = backend
        self.final_backend = final_backend
        self.journal = journal
        self.config = config or SessionConfig()
        if self.config.worker_lease_seconds <= 0:
            raise ValueError("worker_lease_seconds must be positive")
        if self.config.max_parallel_inference < 1:
            raise ValueError("max_parallel_inference must be positive")
        if self.config.inference_queue_timeout_seconds < 0:
            raise ValueError("inference_queue_timeout_seconds cannot be negative")
        # Bound CPU inference independently of the ASGI thread-pool size.
        # The model's own intra-op threads are configured separately.
        self._inference_slots = BoundedSemaphore(self.config.max_parallel_inference)
        self._owner_id = uuid.uuid4().hex
        self._sessions: dict[str, _RuntimeSession] = {}
        self._lock = RLock()

    @property
    def _is_stateful(self) -> bool:
        return callable(getattr(self.backend, "create_stream", None)) and callable(
            getattr(self.backend, "accept_chunk", None)
        ) and callable(getattr(self.backend, "finalize", None))

    def _new_runtime(
        self,
        session_id: str,
        next_sequence: int,
        last_accepted_sequence: int,
        committed_sequence: int,
        total_audio_seconds: float,
    ) -> _RuntimeSession:
        runtime = _RuntimeSession(
            session_id=session_id,
            next_sequence=next_sequence,
            last_accepted_sequence=last_accepted_sequence,
            committed_sequence=committed_sequence,
            total_audio_seconds=total_audio_seconds,
        )
        if self._is_stateful:
            runtime.backend_state = self.backend.create_stream()
        return runtime

    def create_session(self, session_id: str | None = None) -> dict:
        sid = session_id or str(uuid.uuid4())
        with self._lock:
            if sid in self._sessions:
                raise SessionError(f"session already active: {sid}")
            if len(self._sessions) >= self.config.max_active_sessions:
                raise SessionLimitError("maximum active session limit reached")
            if self.journal.get(sid) is not None:
                raise SessionError(f"session ID already exists: {sid}")
            self.journal.create(sid, self._owner_id, self.config.worker_lease_seconds)
            try:
                self._sessions[sid] = self._new_runtime(sid, 0, -1, -1, 0.0)
            except Exception:
                self.journal.release(sid, self._owner_id)
                raise
        return self.snapshot(sid)

    def resume_session(self, session_id: str) -> dict:
        with self._lock:
            if session_id in self._sessions:
                return self.snapshot(session_id)
            if len(self._sessions) >= self.config.max_active_sessions:
                raise SessionLimitError("maximum active session limit reached")
            record = self.journal.get(session_id)
            if record is None:
                raise SessionError(f"unknown session: {session_id}")
            if record["status"] != "open":
                raise SessionError(f"cannot resume a {record['status']} session")
            if not self.journal.claim(
                session_id,
                self._owner_id,
                self.config.worker_lease_seconds,
            ):
                raise SessionError(
                    "session is owned by another worker; retry after its lease expires"
                )
            # Re-read after claiming: the previous owner may have committed an
            # utterance between our initial read and the atomic lease claim.
            record = self.journal.get(session_id)
            if record is None or record["status"] != "open":
                self.journal.release(session_id, self._owner_id)
                raise SessionError("session is no longer open")
            committed = record["last_committed_sequence"]
            try:
                self._sessions[session_id] = self._new_runtime(
                    session_id,
                    committed + 1,
                    committed,
                    committed,
                    record["total_audio_seconds"],
                )
            except Exception:
                self.journal.release(session_id, self._owner_id)
                raise
        result = self.snapshot(session_id)
        result["resume_from_sequence"] = committed + 1
        result["replay_required"] = True
        return result

    def _get(self, session_id: str) -> _RuntimeSession:
        with self._lock:
            runtime = self._sessions.get(session_id)
        if runtime is None:
            raise SessionError(f"session is not active in this worker: {session_id}")
        return runtime

    def _run_with_slot(self, function, *args):
        acquired = self._inference_slots.acquire(
            timeout=self.config.inference_queue_timeout_seconds
        )
        if not acquired:
            raise InferenceBusyError(
                "ASR CPU capacity is temporarily busy. The decoder was reset; "
                "resume the session and replay from its committed sequence."
            )
        try:
            return function(*args)
        finally:
            self._inference_slots.release()

    def _transcribe_with_slot(self, backend: RecognizerBackend, waveform: np.ndarray) -> str:
        return self._run_with_slot(backend.transcribe, waveform)

    def _accept_chunk_with_slot(self, stream: object, waveform: np.ndarray) -> str:
        return self._run_with_slot(self.backend.accept_chunk, stream, waveform)

    def _finalize_with_slot(self, stream: object) -> str:
        return self._run_with_slot(self.backend.finalize, stream)

    @staticmethod
    def _stable_prefix(previous: str, current: str) -> str:
        left, right = previous.split(), current.split()
        common: list[str] = []
        for a, b in zip(left, right):
            if a != b:
                break
            common.append(a)
        return " ".join(common)

    def push_chunk(
        self,
        session_id: str,
        sequence: int,
        pcm: np.ndarray,
        *,
        sample_rate: int = 16_000,
        end_of_utterance: bool = False,
    ) -> dict:
        runtime = self._get(session_id)
        with runtime.lock:
            if not self.journal.renew(
                session_id,
                self._owner_id,
                self.config.worker_lease_seconds,
            ):
                raise SessionError("session ownership was lost; reconnect and resume from the committed cursor")
            if runtime.status != "open":
                raise SessionError("session is closed")
            if sample_rate != self.config.sample_rate:
                raise ValueError(f"expected {self.config.sample_rate} Hz audio, got {sample_rate}")
            chunk = np.asarray(pcm, dtype=np.float32)
            if chunk.ndim != 1 or chunk.size == 0:
                raise ValueError("each audio chunk must be a non-empty mono vector")
            if not np.isfinite(chunk).all():
                raise ValueError("audio chunk contains NaN or infinity")
            if float(np.max(np.abs(chunk))) > self.config.max_audio_amplitude:
                raise ValueError("audio chunk amplitude exceeds the configured range")
            max_chunk_samples = int(self.config.max_chunk_seconds * self.config.sample_rate)
            if chunk.size > max_chunk_samples:
                raise ValueError(f"chunk exceeds {self.config.max_chunk_seconds:.2f} seconds")

            if sequence <= runtime.last_accepted_sequence:
                return self.snapshot(session_id, duplicate=True)
            if sequence != runtime.next_sequence:
                raise SequenceError(f"expected sequence {runtime.next_sequence}, received {sequence}")

            current_samples = runtime.buffer.size + chunk.size
            if current_samples > int(self.config.max_utterance_seconds * self.config.sample_rate):
                raise UtteranceTooLongError("utterance exceeds configured limit; end it and start the next")
            pending_total = runtime.total_audio_seconds + current_samples / self.config.sample_rate
            if pending_total > self.config.max_session_seconds:
                raise SessionLimitError("maximum session audio duration reached")

            try:
                runtime.buffer = np.concatenate((runtime.buffer, chunk))
                runtime.last_accepted_sequence = sequence
                runtime.next_sequence = sequence + 1

                partial = runtime.previous_partial
                stable = ""
                partial_latency_ms = None
                should_decode_offline = (
                    not end_of_utterance
                    and runtime.buffer.size - runtime.samples_at_last_partial
                    >= int(self.config.partial_interval_seconds * self.config.sample_rate)
                )

                if self._is_stateful:
                    if runtime.backend_state is None:
                        raise SessionError("online recognizer stream is missing")
                    started = time.perf_counter()
                    partial = self._accept_chunk_with_slot(runtime.backend_state, chunk)
                    partial_latency_ms = (time.perf_counter() - started) * 1000.0
                    stable = self._stable_prefix(runtime.previous_partial, partial)
                    runtime.previous_partial = partial
                    runtime.samples_at_last_partial = runtime.buffer.size
                elif should_decode_offline:
                    started = time.perf_counter()
                    partial = self._transcribe_with_slot(self.backend, runtime.buffer)
                    partial_latency_ms = (time.perf_counter() - started) * 1000.0
                    stable = self._stable_prefix(runtime.previous_partial, partial)
                    runtime.previous_partial = partial
                    runtime.samples_at_last_partial = runtime.buffer.size

                final_text = None
                final_latency_ms = None
                duration_seconds = 0.0
                if end_of_utterance:
                    started = time.perf_counter()
                    online_final_text = None
                    online_finalize_latency_ms = None
                    final_refine_latency_ms = None
                    if self._is_stateful:
                        if runtime.backend_state is None:
                            raise SessionError("online recognizer stream is missing")
                        if self.final_backend is not None:
                            online_started = time.perf_counter()
                            online_final_text = self._finalize_with_slot(runtime.backend_state)
                            online_finalize_latency_ms = (time.perf_counter() - online_started) * 1000.0
                            refine_started = time.perf_counter()
                            final_text = self._transcribe_with_slot(self.final_backend, runtime.buffer)
                            final_refine_latency_ms = (time.perf_counter() - refine_started) * 1000.0
                        else:
                            final_text = self._finalize_with_slot(runtime.backend_state)
                            online_final_text = final_text
                            online_finalize_latency_ms = (time.perf_counter() - started) * 1000.0
                    else:
                        if self.final_backend is not None:
                            online_final_text = self._transcribe_with_slot(self.backend, runtime.buffer)
                            online_finalize_latency_ms = (time.perf_counter() - started) * 1000.0
                            refine_started = time.perf_counter()
                            final_text = self._transcribe_with_slot(self.final_backend, runtime.buffer)
                            final_refine_latency_ms = (time.perf_counter() - refine_started) * 1000.0
                        else:
                            final_text = self._transcribe_with_slot(self.backend, runtime.buffer)
                            online_final_text = final_text
                            online_finalize_latency_ms = (time.perf_counter() - started) * 1000.0
                    final_latency_ms = (time.perf_counter() - started) * 1000.0
                    duration_seconds = runtime.buffer.size / self.config.sample_rate
                    record = self.journal.get(session_id)
                    index = len(record["segments"]) if record else 0
                    total = runtime.total_audio_seconds + duration_seconds
                    self.journal.commit_segment(
                        session_id,
                        index,
                        final_text,
                        duration_seconds,
                        sequence,
                        total,
                        self._owner_id,
                        self.config.worker_lease_seconds,
                    )
                    runtime.committed_sequence = sequence
                    runtime.total_audio_seconds = total
                    runtime.buffer = np.zeros(0, dtype=np.float32)
                    runtime.samples_at_last_partial = 0
                    runtime.previous_partial = ""
                    if self._is_stateful:
                        runtime.backend_state = self.backend.create_stream()


                return self.snapshot(
                    session_id,
                    partial_text=partial,
                    stable_prefix=stable,
                    final_text=final_text,
                    online_final_text=online_final_text if end_of_utterance else None,
                    partial_latency_ms=partial_latency_ms,
                    online_finalize_latency_ms=online_finalize_latency_ms if end_of_utterance else None,
                    final_refine_latency_ms=final_refine_latency_ms if end_of_utterance else None,
                    final_latency_ms=final_latency_ms,
                    finalized_duration_seconds=duration_seconds,
                )

            except Exception as exc:
                # Model state may be partially advanced after a backend error.
                # Drop the in-memory runtime and release the lease so the same
                # worker can resume from the last durable utterance boundary.
                with self._lock:
                    if self._sessions.get(session_id) is runtime:
                        self._sessions.pop(session_id, None)
                self.journal.release(session_id, self._owner_id)
                replay_sequence = runtime.committed_sequence + 1
                if isinstance(exc, InferenceBusyError):
                    raise InferenceBusyError(
                        "ASR CPU capacity is temporarily busy; the in-memory decoder was reset. "
                        f"Reconnect and resume, then replay audio from sequence {replay_sequence}."
                    ) from exc
                raise SessionError(
                    "ASR processing failed; the in-memory decoder was reset. "
                    f"Reconnect and resume, then replay audio from sequence {replay_sequence}."
                ) from exc

    def close_session(self, session_id: str, *, flush: bool = True) -> dict:
        try:
            runtime = self._get(session_id)
        except SessionError:
            record = self.journal.get(session_id)
            if record and record["status"] == "closed":
                return {
                    "session_id": session_id,
                    "status": "closed",
                    "final_transcript": " ".join(x for x in record["segments"] if x).strip(),
                    "last_committed_sequence": record["last_committed_sequence"],
                }
            raise

        with runtime.lock:
            if not self.journal.renew(
                session_id,
                self._owner_id,
                self.config.worker_lease_seconds,
            ):
                raise SessionError("session ownership was lost before close")
            if runtime.buffer.size and not flush:
                raise SessionError("cannot close with uncommitted audio when flush=False")
            try:
                online_final_text = None
                online_finalize_latency_ms = None
                final_refine_latency_ms = None
                if runtime.buffer.size:
                    started = time.perf_counter()
                    if self._is_stateful:
                        if runtime.backend_state is None:
                            raise SessionError("online recognizer stream is missing")
                        if self.final_backend is not None:
                            online_started = time.perf_counter()
                            online_final_text = self._finalize_with_slot(runtime.backend_state)
                            online_finalize_latency_ms = (time.perf_counter() - online_started) * 1000.0
                            refine_started = time.perf_counter()
                            final_text = self._transcribe_with_slot(self.final_backend, runtime.buffer)
                            final_refine_latency_ms = (time.perf_counter() - refine_started) * 1000.0
                        else:
                            final_text = self._finalize_with_slot(runtime.backend_state)
                            online_final_text = final_text
                            online_finalize_latency_ms = (time.perf_counter() - started) * 1000.0
                    else:
                        if self.final_backend is not None:
                            online_final_text = self._transcribe_with_slot(self.backend, runtime.buffer)
                            online_finalize_latency_ms = (time.perf_counter() - started) * 1000.0
                            refine_started = time.perf_counter()
                            final_text = self._transcribe_with_slot(self.final_backend, runtime.buffer)
                            final_refine_latency_ms = (time.perf_counter() - refine_started) * 1000.0
                        else:
                            final_text = self._transcribe_with_slot(self.backend, runtime.buffer)
                            online_final_text = final_text
                            online_finalize_latency_ms = (time.perf_counter() - started) * 1000.0
                    latency_ms = (time.perf_counter() - started) * 1000.0
                    duration = runtime.buffer.size / self.config.sample_rate
                    record = self.journal.get(session_id)
                    index = len(record["segments"]) if record else 0
                    total = runtime.total_audio_seconds + duration
                    self.journal.commit_segment(
                        session_id,
                        index,
                        final_text,
                        duration,
                        runtime.last_accepted_sequence,
                        total,
                        self._owner_id,
                        self.config.worker_lease_seconds,
                    )
                    runtime.committed_sequence = runtime.last_accepted_sequence
                    runtime.total_audio_seconds = total
                    runtime.buffer = np.zeros(0, dtype=np.float32)
                else:
                    final_text = ""
                    latency_ms = None

                runtime.status = "closed"
                self.journal.set_status(session_id, "closed", self._owner_id)

            except Exception as exc:
                record = self.journal.get(session_id)
                if record is None or record["status"] != "closed":
                    with self._lock:
                        if self._sessions.get(session_id) is runtime:
                            self._sessions.pop(session_id, None)
                    self.journal.release(session_id, self._owner_id)
                    replay_sequence = runtime.committed_sequence + 1
                    if isinstance(exc, InferenceBusyError):
                        raise InferenceBusyError(
                            "ASR CPU capacity is temporarily busy; the in-memory decoder was reset. "
                            f"Reconnect and resume, then replay audio from sequence {replay_sequence}."
                        ) from exc
                    raise SessionError(
                        "ASR close/finalization failed; the in-memory decoder was reset. "
                        f"Reconnect and resume, then replay audio from sequence {replay_sequence}."
                    ) from exc
                raise
            result = self.snapshot(
                session_id,
                final_text=final_text,
                online_final_text=online_final_text,
                online_finalize_latency_ms=online_finalize_latency_ms,
                final_refine_latency_ms=final_refine_latency_ms,
                final_latency_ms=latency_ms,
            )
        with self._lock:
            self._sessions.pop(session_id, None)
        return result

    def snapshot(self, session_id: str, **extra) -> dict:
        runtime = self._get(session_id)
        record = self.journal.get(session_id)
        segments = record["segments"] if record else []
        transcript = " ".join(x for x in segments if x).strip()
        result = {
            "session_id": session_id,
            "status": runtime.status,
            "expected_sequence": runtime.next_sequence,
            "last_accepted_sequence": runtime.last_accepted_sequence,
            "last_committed_sequence": runtime.committed_sequence,
            "resume_from_sequence": runtime.committed_sequence + 1,
            "total_audio_seconds": round(runtime.total_audio_seconds, 3),
            "pending_utterance_seconds": round(runtime.buffer.size / self.config.sample_rate, 3),
            "final_transcript": transcript,
            "raw_audio_persisted": False,
            "backend_mode": getattr(
                self.backend, "mode",
                "online_stateful_transducer" if self._is_stateful else "offline_utterance_redecode",
            ),
            "final_backend_mode": (
                getattr(self.final_backend, "mode", "offline_refinement")
                if self.final_backend is not None else None
            ),
        }
        result.update(extra)
        return result
