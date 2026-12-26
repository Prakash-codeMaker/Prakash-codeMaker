from __future__ import annotations

import tempfile
import unittest
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

from research.serving.session_engine import (
    SessionConfig,
    SessionError,
    InferenceBusyError,
    SessionJournal,
    SessionLimitError,
    SequenceError,
    SherpaOnlineTransducerBackend,
    StreamingSessionManager,
    UtteranceTooLongError,
)


class FakeBackend:
    def __init__(self):
        self.calls = []

    def transcribe(self, waveform: np.ndarray) -> str:
        self.calls.append(int(waveform.size))
        return f"audio-{len(self.calls)}"


class ConcurrencyTrackingBackend(FakeBackend):
    def __init__(self):
        super().__init__()
        self._counter_lock = threading.Lock()
        self.active = 0
        self.max_active = 0

    def transcribe(self, waveform: np.ndarray) -> str:
        with self._counter_lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
        try:
            time.sleep(0.03)
            return super().transcribe(waveform)
        finally:
            with self._counter_lock:
                self.active -= 1


class FakeOnlineBackend:
    mode = "online_stateful_transducer"

    def __init__(self):
        self.created_streams = []
        self.accepted_sample_counts = []

    def create_stream(self):
        stream = {"chunks": []}
        self.created_streams.append(stream)
        return stream

    def accept_chunk(self, stream, waveform: np.ndarray) -> str:
        samples = np.asarray(waveform, dtype=np.float32)
        stream["chunks"].append(samples.copy())
        self.accepted_sample_counts.append(int(samples.size))
        return f"partial-{len(stream['chunks'])}"

    def finalize(self, stream) -> str:
        return f"final-{len(stream['chunks'])}"


class FailingOnceOfflineBackend(FakeBackend):
    def __init__(self):
        super().__init__()
        self.fail_once = True

    def transcribe(self, waveform: np.ndarray) -> str:
        if self.fail_once:
            self.fail_once = False
            raise RuntimeError("simulated final decoder failure")
        return super().transcribe(waveform)


class FailingOnceOnlineBackend(FakeOnlineBackend):
    def __init__(self):
        super().__init__()
        self.fail_once = True

    def accept_chunk(self, stream, waveform: np.ndarray) -> str:
        result = super().accept_chunk(stream, waveform)
        if self.fail_once:
            self.fail_once = False
            raise RuntimeError("simulated decoder failure after partial state mutation")
        return result


class StreamingSessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        database = str(Path(self.tmp.name) / "sessions.sqlite")
        self.backend = FakeBackend()
        self.journal = SessionJournal(database)
        self.addCleanup(self.journal.close)
        self.manager = StreamingSessionManager(
            self.backend,
            self.journal,
            SessionConfig(
                max_chunk_seconds=1.0,
                max_utterance_seconds=3.0,
                partial_interval_seconds=0.5,
                max_active_sessions=2,
            ),
        )

    def chunk(self, seconds=0.25):
        return np.zeros(int(seconds * 16_000), dtype=np.float32)

    def test_inference_queue_saturation_fails_fast_and_preserves_replay_cursor(self):
        manager = StreamingSessionManager(
            FakeBackend(),
            self.journal,
            SessionConfig(
                max_chunk_seconds=1.0,
                max_utterance_seconds=3.0,
                max_active_sessions=2,
                max_parallel_inference=1,
                inference_queue_timeout_seconds=0.01,
            ),
        )
        sid = manager.create_session()["session_id"]
        manager._inference_slots.acquire()
        try:
            with self.assertRaisesRegex(InferenceBusyError, "temporarily busy"):
                manager.push_chunk(sid, 0, self.chunk(), end_of_utterance=True)
        finally:
            manager._inference_slots.release()

        resumed = manager.resume_session(sid)
        self.assertTrue(resumed["replay_required"])
        self.assertEqual(resumed["resume_from_sequence"], 0)
        result = manager.push_chunk(sid, 0, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["last_committed_sequence"], 0)
        self.assertEqual(result["final_transcript"], "audio-1")

    def test_cpu_inference_slots_bound_parallel_session_load(self):
        backend = ConcurrencyTrackingBackend()
        manager = StreamingSessionManager(
            backend,
            self.journal,
            SessionConfig(
                max_chunk_seconds=1.0,
                max_utterance_seconds=3.0,
                max_active_sessions=2,
                max_parallel_inference=1,
            ),
        )
        sessions = [
            manager.create_session("concurrent-one")["session_id"],
            manager.create_session("concurrent-two")["session_id"],
        ]

        def finalize(session_id):
            return manager.push_chunk(
                session_id,
                0,
                self.chunk(),
                end_of_utterance=True,
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(finalize, sessions))

        self.assertEqual(len(results), 2)
        self.assertTrue(all(result["final_text"] for result in results))
        self.assertEqual(backend.max_active, 1)

    def test_sherpa_online_plain_string_result_strips_language_token(self):
        class FakeRecognizer:
            def is_ready(self, stream):
                return False

            def get_result(self, stream):
                return "<hi>नमस्ते भारत"

        backend = SherpaOnlineTransducerBackend.__new__(SherpaOnlineTransducerBackend)
        backend._recognizer = FakeRecognizer()
        self.assertEqual(backend._decode_ready(object()), "नमस्ते भारत")

    def test_finalizes_utterance_and_persists_text_and_cursor(self):
        sid = self.manager.create_session()["session_id"]
        self.manager.push_chunk(sid, 0, self.chunk())
        result = self.manager.push_chunk(sid, 1, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["last_committed_sequence"], 1)
        self.assertEqual(result["pending_utterance_seconds"], 0.0)
        self.assertEqual(result["final_transcript"], "audio-1")
        self.assertFalse(result["raw_audio_persisted"])

    def test_stateful_backend_decodes_only_new_chunks_and_resets_per_utterance(self):
        online = FakeOnlineBackend()
        manager = StreamingSessionManager(
            online,
            self.journal,
            SessionConfig(
                max_chunk_seconds=1.0,
                max_utterance_seconds=3.0,
                partial_interval_seconds=0.5,
                max_active_sessions=2,
            ),
        )
        sid = manager.create_session()["session_id"]
        first = manager.push_chunk(sid, 0, self.chunk())
        self.assertEqual(first["backend_mode"], "online_stateful_transducer")
        self.assertEqual(first["partial_text"], "partial-1")
        result = manager.push_chunk(sid, 1, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["final_text"], "final-2")
        self.assertEqual(result["last_committed_sequence"], 1)
        self.assertEqual(online.accepted_sample_counts, [4_000, 4_000])
        self.assertEqual(len(online.created_streams), 2)
        self.assertEqual(len(online.created_streams[0]["chunks"]), 2)
        self.assertEqual(len(online.created_streams[1]["chunks"]), 0)

    def test_backend_failure_releases_runtime_and_replays_from_last_committed_cursor(self):
        online = FailingOnceOnlineBackend()
        manager = StreamingSessionManager(
            online,
            self.journal,
            SessionConfig(max_chunk_seconds=1.0, max_utterance_seconds=3.0),
        )
        sid = manager.create_session()["session_id"]

        with self.assertRaisesRegex(SessionError, "decoder was reset"):
            manager.push_chunk(sid, 0, self.chunk())

        # The failed backend already mutated its first stream. The runtime is
        # discarded; resume creates a clean stream and asks the client to replay.
        resumed = manager.resume_session(sid)
        self.assertTrue(resumed["replay_required"])
        self.assertEqual(resumed["resume_from_sequence"], 0)
        self.assertEqual(len(online.created_streams), 2)
        self.assertEqual(len(online.created_streams[0]["chunks"]), 1)
        self.assertEqual(len(online.created_streams[1]["chunks"]), 0)

        result = manager.push_chunk(sid, 0, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["last_committed_sequence"], 0)
        self.assertEqual(result["final_text"], "final-1")
        self.assertEqual(len(online.created_streams[1]["chunks"]), 1)

    def test_close_failure_releases_session_for_replay(self):
        backend = FailingOnceOfflineBackend()
        manager = StreamingSessionManager(
            backend,
            self.journal,
            SessionConfig(max_chunk_seconds=1.0, max_utterance_seconds=3.0),
        )
        sid = manager.create_session()["session_id"]
        manager.push_chunk(sid, 0, self.chunk())

        with self.assertRaisesRegex(SessionError, "close/finalization failed"):
            manager.close_session(sid, flush=True)

        resumed = manager.resume_session(sid)
        self.assertTrue(resumed["replay_required"])
        self.assertEqual(resumed["resume_from_sequence"], 0)
        retried = manager.push_chunk(sid, 0, self.chunk())
        self.assertEqual(retried["last_accepted_sequence"], 0)
        closed = manager.close_session(sid, flush=True)
        self.assertEqual(closed["status"], "closed")
        self.assertEqual(closed["final_transcript"], "audio-1")

    def test_online_partials_are_refined_by_offline_final_backend_at_endpoint(self):
        online = FakeOnlineBackend()
        offline = FakeBackend()
        manager = StreamingSessionManager(
            online,
            self.journal,
            SessionConfig(max_chunk_seconds=1.0, max_utterance_seconds=3.0),
            final_backend=offline,
        )
        sid = manager.create_session()["session_id"]
        manager.push_chunk(sid, 0, self.chunk())
        result = manager.push_chunk(sid, 1, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["partial_text"], "partial-2")
        self.assertEqual(result["online_final_text"], "final-2")
        self.assertEqual(result["final_text"], "audio-1")
        self.assertIsNotNone(result["online_finalize_latency_ms"])
        self.assertIsNotNone(result["final_refine_latency_ms"])
        self.assertEqual(result["final_backend_mode"], "offline_refinement")
        self.assertEqual(result["final_transcript"], "audio-1")
        self.assertEqual(offline.calls, [8_000])

    def test_close_flush_uses_final_backend_and_returns_both_results(self):
        online = FakeOnlineBackend()
        offline = FakeBackend()
        manager = StreamingSessionManager(
            online,
            self.journal,
            final_backend=offline,
        )
        sid = manager.create_session()["session_id"]
        manager.push_chunk(sid, 0, self.chunk())
        result = manager.close_session(sid, flush=True)
        self.assertEqual(result["online_final_text"], "final-1")
        self.assertEqual(result["final_text"], "audio-1")
        self.assertEqual(result["final_transcript"], "audio-1")
        self.assertEqual(offline.calls, [4_000])

    def test_stateful_backend_resumes_with_fresh_stream_and_replayed_chunks(self):
        online = FakeOnlineBackend()
        manager = StreamingSessionManager(online, self.journal)
        sid = manager.create_session()["session_id"]
        manager.push_chunk(sid, 0, self.chunk(), end_of_utterance=True)
        # Model a crashed worker; a healthy active lease must not be stolen.
        self.journal._db.execute(
            "UPDATE sessions SET lease_expires_at = 0 WHERE session_id = ?", (sid,)
        )
        self.journal._db.commit()
        restarted = StreamingSessionManager(online, self.journal)
        resume = restarted.resume_session(sid)
        self.assertTrue(resume["replay_required"])
        self.assertEqual(resume["resume_from_sequence"], 1)
        result = restarted.push_chunk(sid, 1, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["final_text"], "final-1")
        self.assertEqual(result["backend_mode"], "online_stateful_transducer")

    def test_duplicate_chunk_is_idempotent(self):
        sid = self.manager.create_session()["session_id"]
        first = self.manager.push_chunk(sid, 0, self.chunk())
        again = self.manager.push_chunk(sid, 0, self.chunk())
        self.assertTrue(again["duplicate"])
        self.assertEqual(again["expected_sequence"], first["expected_sequence"])

    def test_out_of_order_chunk_is_rejected(self):
        sid = self.manager.create_session()["session_id"]
        with self.assertRaises(SequenceError):
            self.manager.push_chunk(sid, 1, self.chunk())

    def test_invalid_audio_and_rate_are_rejected(self):
        sid = self.manager.create_session()["session_id"]
        with self.assertRaises(ValueError):
            self.manager.push_chunk(sid, 0, np.zeros((10, 2), dtype=np.float32))
        with self.assertRaises(ValueError):
            self.manager.push_chunk(sid, 0, self.chunk(), sample_rate=48_000)
        bad = self.chunk()
        bad[0] = np.nan
        with self.assertRaises(ValueError):
            self.manager.push_chunk(sid, 0, bad)

    def test_chunk_and_utterance_limits(self):
        sid = self.manager.create_session()["session_id"]
        with self.assertRaises(ValueError):
            self.manager.push_chunk(sid, 0, self.chunk(1.1))
        self.manager.push_chunk(sid, 0, self.chunk(1.0))
        self.manager.push_chunk(sid, 1, self.chunk(1.0))
        self.manager.push_chunk(sid, 2, self.chunk(1.0))
        with self.assertRaises(UtteranceTooLongError):
            self.manager.push_chunk(sid, 3, self.chunk(0.25))

    def test_worker_restart_resumes_from_last_committed_sequence(self):
        sid = self.manager.create_session()["session_id"]
        self.manager.push_chunk(sid, 0, self.chunk())
        self.manager.push_chunk(sid, 1, self.chunk(), end_of_utterance=True)
        self.manager.push_chunk(sid, 2, self.chunk())
        # A restarted worker may claim only after the prior worker lease expires.
        self.journal._db.execute(
            "UPDATE sessions SET lease_expires_at = 0 WHERE session_id = ?", (sid,)
        )
        self.journal._db.commit()

        second_journal = SessionJournal(self.journal.database)
        self.addCleanup(second_journal.close)
        restarted = StreamingSessionManager(self.backend, second_journal)
        resume = restarted.resume_session(sid)
        self.assertEqual(resume["resume_from_sequence"], 2)
        self.assertTrue(resume["replay_required"])
        self.assertEqual(resume["final_transcript"], "audio-1")
        result = restarted.push_chunk(sid, 2, self.chunk(), end_of_utterance=True)
        self.assertEqual(result["last_committed_sequence"], 2)
        self.assertIn("audio-2", result["final_transcript"])

    def test_session_limit(self):
        self.manager.create_session("one")
        self.manager.create_session("two")
        with self.assertRaises(SessionLimitError):
            self.manager.create_session("three")

    def test_worker_lease_prevents_two_workers_and_fences_stale_owner(self):
        sid = self.manager.create_session("shared-session")["session_id"]
        second_journal = SessionJournal(self.journal.database)
        self.addCleanup(second_journal.close)
        second_manager = StreamingSessionManager(
            FakeBackend(),
            second_journal,
            SessionConfig(max_chunk_seconds=1.0, max_utterance_seconds=3.0),
        )

        with self.assertRaisesRegex(SessionError, "another worker"):
            second_manager.resume_session(sid)

        # Simulate a crashed worker whose renewable lease has expired.
        self.journal._db.execute(
            "UPDATE sessions SET lease_expires_at = 0 WHERE session_id = ?",
            (sid,),
        )
        self.journal._db.commit()

        resumed = second_manager.resume_session(sid)
        self.assertEqual(resumed["resume_from_sequence"], 0)
        self.assertTrue(resumed["replay_required"])

        # The old worker is fenced and cannot mutate audio or commit a segment.
        with self.assertRaisesRegex(SessionError, "ownership was lost"):
            self.manager.push_chunk(sid, 0, self.chunk())

        result = second_manager.push_chunk(
            sid, 0, self.chunk(), end_of_utterance=True
        )
        self.assertEqual(result["last_committed_sequence"], 0)
        self.assertEqual(result["final_transcript"], "audio-1")

    def test_cannot_close_with_uncommitted_audio_without_flush(self):
        sid = self.manager.create_session()["session_id"]
        self.manager.push_chunk(sid, 0, self.chunk())
        with self.assertRaises(SessionError):
            self.manager.close_session(sid, flush=False)
        result = self.manager.close_session(sid, flush=True)
        self.assertEqual(result["status"], "closed")
        with self.assertRaises(SessionError):
            self.manager.push_chunk(sid, 1, self.chunk())
        again = self.manager.close_session(sid)
        self.assertEqual(again["status"], "closed")


if __name__ == "__main__":
    unittest.main()
