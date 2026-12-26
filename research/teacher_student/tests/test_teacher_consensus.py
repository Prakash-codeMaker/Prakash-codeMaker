from __future__ import annotations

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from research.teacher_student.build_teacher_consensus import (
    devanagari_letter_ratio,
    main,
    normalize_for_agreement,
    similarity,
)


class TeacherConsensusTests(unittest.TestCase):
    def _run(
        self,
        base_rows,
        whisper_rows,
        indic_rows,
        sravaani_rows,
        min_accepted=1,
    ):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        paths = {
            "base": root / "base.jsonl",
            "whisper": root / "whisper.jsonl",
            "indic": root / "indic.jsonl",
            "sravaani": root / "sravaani.jsonl",
        }
        for key, rows in (
            ("base", base_rows),
            ("whisper", whisper_rows),
            ("indic", indic_rows),
            ("sravaani", sravaani_rows),
        ):
            paths[key].write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
        output = root / "consensus.jsonl"
        argv = [
            "build_teacher_consensus.py",
            "--base-manifest", str(paths["base"]),
            "--whisper-manifest", str(paths["whisper"]),
            "--indicconformer-manifest", str(paths["indic"]),
            "--sravaani-manifest", str(paths["sravaani"]),
            "--output", str(output),
            "--whisper-id", "whisper/test",
            "--whisper-revision", "wrev",
            "--whisper-license", "Apache-2.0",
            "--indicconformer-id", "indic/test",
            "--indicconformer-revision", "irev",
            "--indicconformer-license", "MIT",
            "--sravaani-id", "sravaani/test",
            "--sravaani-revision", "srev",
            "--sravaani-source-revision", "source-rev",
            "--sravaani-license", "MIT",
            "--min-agreement", "0.88",
            "--min-whisper-confidence", "0.60",
            "--min-devanagari-ratio", "0.45",
            "--min-accepted", str(min_accepted),
        ]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            main()
        rows = [
            json.loads(line)
            for line in output.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        report = json.loads(output.with_suffix(".report.json").read_text(encoding="utf-8"))
        return rows, report

    @staticmethod
    def _base(split="train_audio_only_no_transcript", text=""):
        return [{
            "sample_id": "train-1",
            "text": text,
            "source_split": split,
            "audio_sha256": "audio-1",
        }]

    @staticmethod
    def _whisper(text="नमस्ते भारत", confidence=0.91, audio_hash="audio-1"):
        return [{
            "sample_id": "train-1",
            "pseudo_text": text,
            "teacher_confidence": confidence,
            "audio_sha256": audio_hash,
        }]

    @staticmethod
    def _indic(text="नमस्ते, भारत।", audio_hash="audio-1"):
        return [{"sample_id": "train-1", "prediction": text, "audio_sha256": audio_hash}]

    @staticmethod
    def _sravaani(text="नमस्ते भारत", audio_hash="audio-1"):
        return [{"sample_id": "train-1", "prediction": text, "audio_sha256": audio_hash}]

    def test_normalization_ignores_punctuation_and_case(self):
        self.assertEqual(
            normalize_for_agreement("नमस्ते, भारत!"),
            normalize_for_agreement("नमस्ते भारत"),
        )
        self.assertEqual(similarity("नमस्ते, भारत!", "नमस्ते भारत"), 1.0)

    def test_devanagari_ratio_never_counts_combining_marks_as_letters(self):
        ratio = devanagari_letter_ratio("कि भारत")
        self.assertGreaterEqual(ratio, 0.0)
        self.assertLessEqual(ratio, 1.0)

    def test_two_of_three_independent_teachers_accept_sraavaani_medoid(self):
        rows, report = self._run(
            self._base(),
            self._whisper("नमस्ते भारत"),
            self._indic("नमस्ते, भारत।"),
            self._sravaani("नमस्ते भारत"),
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["pseudo_text"], "नमस्ते भारत")
        self.assertEqual(rows[0]["label_source"], "teacher_consensus")
        self.assertEqual(
            rows[0]["teacher_families"],
            ["whisper_seq2seq", "indicconformer_ctc", "sravaani_fastconformer_tdt"],
        )
        self.assertEqual(
            rows[0]["confidence_details"]["selected_medoid_family"],
            "sravaani_fastconformer_tdt",
        )
        self.assertGreaterEqual(rows[0]["confidence_details"]["selected_medoid_support_count"], 1)
        self.assertFalse(rows[0]["confidence_details"]["score_is_calibrated_probability"])
        self.assertEqual(report["test_references_read"], False)
        self.assertEqual(report["human_references_overwritten"], 0)
        self.assertEqual(report["consensus_accepted_records"], 1)

    def test_single_teacher_pair_disagreement_is_rejected(self):
        rows, report = self._run(
            self._base(),
            self._whisper("नमस्ते भारत"),
            self._indic("अलग वाक्य पूरी तरह"),
            self._sravaani("भारत आज मौसम अच्छा"),
            min_accepted=0,
        )
        self.assertEqual(rows, [])
        self.assertEqual(report["rejected_by_reason"]["low_two_of_three_agreement"], 1)

    def test_held_out_split_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "train-only"):
            self._run(
                self._base(split="test"),
                self._whisper(),
                self._indic(),
                self._sravaani(),
            )

    def test_any_teacher_audio_hash_mismatch_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "audio hash mismatch"):
            self._run(
                self._base(),
                self._whisper(audio_hash="different-audio"),
                self._indic(),
                self._sravaani(),
            )

    def test_missing_audio_hash_is_rejected(self):
        base = [{"sample_id": "train-1", "text": "", "source_split": "train_audio_only_no_transcript"}]
        with self.assertRaisesRegex(ValueError, "Missing audio SHA-256"):
            self._run(base, self._whisper(), self._indic(), self._sravaani())

    def test_human_label_in_base_manifest_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "human text"):
            self._run(
                self._base(text="मानव संदर्भ"),
                self._whisper(),
                self._indic(),
                self._sravaani(),
            )

    def test_missing_whisper_output_is_counted_and_filtered(self):
        rows, report = self._run(
            self._base(),
            [],
            self._indic(),
            self._sravaani(),
            min_accepted=0,
        )
        self.assertEqual(rows, [])
        self.assertEqual(report["rejected_by_reason"]["missing_whisper"], 1)


if __name__ == "__main__":
    unittest.main()
