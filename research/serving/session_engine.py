from __future__ import annotations

"""Durable session orchestration for chunked Hindi ASR.

The journal persists transcript/session metadata only. Raw PCM is held in memory
and is deliberately never written to disk. After a worker restart, the client
replays any chunks after the last committed utterance boundary.
"""

from dataclasses import dataclass, field
from pathlib import Path
from threading import RLock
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


class UtteranceTooLongError(SessionError):
    pass


class RecognizerBackend(Protocol):
    def transcribe(self, waveform: np.ndarray) -> str: ...


@dataclass(frozen=True)
class SessionConfig:
    sample_rate: int = 16_000
    max_chunk_seconds: float = 2.0
    max_utterance_seconds: float = 30.0
    max_session_seconds: float = 8 * 60 * 60
    partial_interval_seconds: float = 1.0
    max_active_sessions: int = 32
    max_audio_amplitude: float = 1.0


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
    lock: RLock = field(default_factory=RLock)


class SessionJournal:
    """SQLite journal containing transcript and cursor metadata, never raw audio."""

    def __init__(self, database: str | Path = ":memory:") -> None:
        self.database = str(database)
        if self.database != ":memory:":
            Path(self.database).parent.mkdir(parents=True, exist_ok=True)
        self._lock = RLock()
        self._db = sqlite3.connect(self.database, check_same_thread=False)
        self._db.execute("PRAGMA journal_mode=WAL")
        self._db.execute("PRAGMA synchronous=NORMAL")
        self._db.executescript(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                created_at REAL NOT NULL,
                status TEXT NOT NULL,
                last_committed_sequence INTEGER NOT NULL,
                total_audio_seconds REAL NOT NULL DEFAULT 0.0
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
        self._db.commit()

    def create(self, session_id: str) -> None:
        with self._lock:
            self._db.execute(
                "INSERT INTO sessions(session_id, created_at, status, last_committed_sequence, total_audio_seconds) "
                "VALUES(?, ?, 'open', -1, 0.0)",
                (session_id, time.time()),
            )
            self._db.commit()

    def get(self, session_id: str) -> dict | None:
        with self._lock:
            row = self._db.execute(
                "SELECT session_id, created_at, status, last_committed_sequence, total_audio_seconds "
                "FROM sessions WHERE session_id = ?",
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
    ) -> None:
        with self._lock:
            with self._db:
                self._db.execute(
                    "INSERT INTO segments(session_id, segment_index, text, duration_seconds) VALUES(?, ?, ?, ?)",
                    (session_id, segment_index, text, duration_seconds),
                )
                self._db.execute(
                    "UPDATE sessions SET last_committed_sequence=?, total_audio_seconds=? WHERE session_id=?",
                    (committed_sequence, total_audio_seconds, session_id),
                )

    def set_status(self, session_id: str, status: str) -> None:
        with self._lock:
            with self._db:
                self._db.execute(
                    "UPDATE sessions SET status=? WHERE session_id=?",
                    (status, session_id),
                )

    def close(self) -> None:
        with self._lock:
            self._db.close()


class SherpaOfflineCTCBackend:
    """Adapter for the pinned Hindi IndicConformer sherpa-onnx CTC export."""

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


class StreamingSessionManager:
    """Sequence-safe, resumable utterance sessions over a pluggable ASR backend.

    end_of_utterance=True is the explicit endpointing signal. Partials are
    generated by re-decoding the current utterance at configured intervals.
    Replace the supplied offline adapter with an online RNN-T/TDT backend for
    true encoder-state streaming without changing this session protocol.
    """

    def __init__(
        self,
        backend: RecognizerBackend,
        journal: SessionJournal,
        config: SessionConfig | None = None,
    ) -> None:
        self.backend = backend
        self.journal = journal
        self.config = config or SessionConfig()
        self._sessions: dict[str, _RuntimeSession] = {}
        self._lock = RLock()

    def create_session(self, session_id: str | None = None) -> dict:
        sid = session_id or str(uuid.uuid4())
        with self._lock:
            if sid in self._sessions:
                raise SessionError(f"session already active: {sid}")
            if len(self._sessions) >= self.config.max_active_sessions:
                raise SessionLimitError("maximum active session limit reached")
            if self.journal.get(sid) is not None:
                raise SessionError(f"session ID already exists: {sid}")
            self.journal.create(sid)
            self._sessions[sid] = _RuntimeSession(
                session_id=sid,
                next_sequence=0,
                last_accepted_sequence=-1,
                committed_sequence=-1,
                total_audio_seconds=0.0,
            )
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
            committed = record["last_committed_sequence"]
            self._sessions[session_id] = _RuntimeSession(
                session_id=session_id,
                next_sequence=committed + 1,
                last_accepted_sequence=committed,
                committed_sequence=committed,
                total_audio_seconds=record["total_audio_seconds"],
            )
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

            runtime.buffer = np.concatenate((runtime.buffer, chunk))
            runtime.last_accepted_sequence = sequence
            runtime.next_sequence = sequence + 1

            partial = runtime.previous_partial
            stable = ""
            partial_latency_ms = None
            interval = int(self.config.partial_interval_seconds * self.config.sample_rate)
            should_decode = (
                not end_of_utterance
                and runtime.buffer.size - runtime.samples_at_last_partial >= interval
            )
            if should_decode:
                started = time.perf_counter()
                partial = self.backend.transcribe(runtime.buffer)
                partial_latency_ms = (time.perf_counter() - started) * 1000.0
                stable = self._stable_prefix(runtime.previous_partial, partial)
                runtime.previous_partial = partial
                runtime.samples_at_last_partial = runtime.buffer.size

            final_text = None
            final_latency_ms = None
            duration_seconds = 0.0
            if end_of_utterance:
                started = time.perf_counter()
                final_text = self.backend.transcribe(runtime.buffer)
                final_latency_ms = (time.perf_counter() - started) * 1000.0
                duration_seconds = runtime.buffer.size / self.config.sample_rate
                record = self.journal.get(session_id)
                index = len(record["segments"]) if record else 0
                total = runtime.total_audio_seconds + duration_seconds
                self.journal.commit_segment(
                    session_id, index, final_text, duration_seconds, sequence, total
                )
                runtime.committed_sequence = sequence
                runtime.total_audio_seconds = total
                runtime.buffer = np.zeros(0, dtype=np.float32)
                runtime.samples_at_last_partial = 0
                runtime.previous_partial = ""

            return self.snapshot(
                session_id,
                partial_text=partial,
                stable_prefix=stable,
                final_text=final_text,
                partial_latency_ms=partial_latency_ms,
                final_latency_ms=final_latency_ms,
                finalized_duration_seconds=duration_seconds,
            )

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
            if runtime.buffer.size and not flush:
                raise SessionError("cannot close with uncommitted audio when flush=False")
            if runtime.buffer.size:
                started = time.perf_counter()
                final_text = self.backend.transcribe(runtime.buffer)
                latency_ms = (time.perf_counter() - started) * 1000.0
                duration = runtime.buffer.size / self.config.sample_rate
                record = self.journal.get(session_id)
                index = len(record["segments"]) if record else 0
                total = runtime.total_audio_seconds + duration
                self.journal.commit_segment(
                    session_id, index, final_text, duration,
                    runtime.last_accepted_sequence, total,
                )
                runtime.committed_sequence = runtime.last_accepted_sequence
                runtime.total_audio_seconds = total
                runtime.buffer = np.zeros(0, dtype=np.float32)
            else:
                final_text = ""
                latency_ms = None

            runtime.status = "closed"
            self.journal.set_status(session_id, "closed")
            result = self.snapshot(session_id, final_text=final_text, final_latency_ms=latency_ms)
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
        }
        result.update(extra)
        return result
