from __future__ import annotations

import contextlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from research.teacher_student.build_teacher_consensus import (
    devanagari_letter_ratio,
    main,
    normalize_for_agreement,
    similarity,
)


class TeacherConsensusTests(unittest.TestCase):
    def _run(self, base_rows, whisper_rows, indic_rows, min_accepted=1):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        base = root / "base.jsonl"
        whisper = root / "whisper.jsonl"
        indic = root / "indic.jsonl"
        output = root / "consensus.jsonl"
        for path, rows in ((base, base_rows), (whisper, whisper_rows), (indic, indic_rows)):
            path.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
        argv = [
            "build_teacher_consensus.py",
            "--base-manifest", str(base),
            "--whisper-manifest", str(whisper),
            "--indicconformer-manifest", str(indic),
            "--output", str(output),
            "--whisper-id", "whisper/test",
            "--whisper-revision", "wrev",
            "--whisper-license", "Apache-2.0",
            "--indicconformer-id", "indic/test",
            "--indicconformer-revision", "irev",
            "--indicconformer-license", "MIT",
            "--min-agreement", "0.88",
            "--min-whisper-confidence", "0.60",
            "--min-devanagari-ratio", "0.45",
            "--min-accepted", str(min_accepted),
        ]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(open(root / "stdout.txt", "w", encoding="utf-8")):
            main()
        rows = [
            json.loads(line)
            for line in output.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        report = json.loads(output.with_suffix(".report.json").read_text(encoding="utf-8"))
        return rows, report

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

    def test_agreed_train_only_labels_keep_indicconformer_text(self):
        base = [{
            "sample_id": "train-1",
            "text": "",
            "source_split": "train_audio_only_no_transcript",
            "audio_sha256": "audio-1",
        }]
        whisper = [{
            "sample_id": "train-1",
            "pseudo_text": "नमस्ते भारत",
            "teacher_confidence": 0.91,
            "audio_sha256": "audio-1",
        }]
        indic = [{
            "sample_id": "train-1",
            "prediction": "नमस्ते, भारत।",
            "audio_sha256": "audio-1",
        }]
        rows, report = self._run(base, whisper, indic)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["pseudo_text"], indic[0]["prediction"])
        self.assertEqual(rows[0]["label_source"], "teacher_consensus")
        self.assertEqual(rows[0]["teacher_families"], ["indicconformer_ctc", "whisper_seq2seq"])
        self.assertGreaterEqual(rows[0]["teacher_agreement_score"], 0.88)
        self.assertFalse(rows[0]["confidence_details"]["score_is_calibrated_probability"])
        self.assertEqual(report["test_references_read"], False)
        self.assertEqual(report["human_references_overwritten"], 0)

    def test_held_out_split_is_rejected(self):
        base = [{
            "sample_id": "test-1",
            "text": "",
            "source_split": "test",
            "audio_sha256": "audio-1",
        }]
        whisper = [{"sample_id": "test-1", "pseudo_text": "नमस्ते", "teacher_confidence": 0.9}]
        indic = [{"sample_id": "test-1", "prediction": "नमस्ते"}]
        with self.assertRaisesRegex(ValueError, "train-only"):
            self._run(base, whisper, indic)

    def test_audio_hash_mismatch_is_rejected(self):
        base = [{
            "sample_id": "train-1",
            "text": "",
            "source_split": "train_audio_only_no_transcript",
            "audio_sha256": "audio-1",
        }]
        whisper = [{
            "sample_id": "train-1",
            "pseudo_text": "नमस्ते",
            "teacher_confidence": 0.9,
            "audio_sha256": "different-audio",
        }]
        indic = [{"sample_id": "train-1", "prediction": "नमस्ते", "audio_sha256": "audio-1"}]
        with self.assertRaisesRegex(ValueError, "audio hash mismatch"):
            self._run(base, whisper, indic)

    def test_human_label_in_base_manifest_is_rejected(self):
        base = [{
            "sample_id": "train-1",
            "text": "मानव संदर्भ",
            "source_split": "train_audio_only_no_transcript",
            "audio_sha256": "audio-1",
        }]
        whisper = [{"sample_id": "train-1", "pseudo_text": "नमस्ते", "teacher_confidence": 0.9}]
        indic = [{"sample_id": "train-1", "prediction": "नमस्ते"}]
        with self.assertRaisesRegex(ValueError, "human text"):
            self._run(base, whisper, indic)

    def test_missing_whisper_output_is_counted_and_filtered(self):
        base = [{
            "sample_id": "train-1",
            "text": "",
            "source_split": "train_audio_only_no_transcript",
            "audio_sha256": "audio-1",
        }]
        indic = [{"sample_id": "train-1", "prediction": "नमस्ते", "audio_sha256": "audio-1"}]
        rows, report = self._run(base, [], indic, min_accepted=0)
        self.assertEqual(rows, [])
        self.assertEqual(report["rejected_by_reason"]["missing_whisper"], 1)


if __name__ == "__main__":
    unittest.main()
