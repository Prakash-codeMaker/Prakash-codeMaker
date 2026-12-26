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

from research.teacher_student.combine_training import main


class CombineTrainingConsensusTests(unittest.TestCase):
    def run_merge(self, human_rows, pseudo_rows):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        human = root / "human.jsonl"
        pseudo = root / "pseudo.jsonl"
        output = root / "combined.jsonl"
        for path, rows in ((human, human_rows), (pseudo, pseudo_rows)):
            path.write_text(
                "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows),
                encoding="utf-8",
            )
        argv = [
            "combine_training.py",
            "--human-manifest", str(human),
            "--pseudo-manifest", str(pseudo),
            "--output", str(output),
        ]
        with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()):
            main()
        rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines() if line.strip()]
        report = json.loads(output.with_suffix(".report.json").read_text(encoding="utf-8"))
        return rows, report

    def test_valid_consensus_with_three_independent_teacher_families_merges(self):
        human = [{"sample_id": "human-1", "text": "मानव", "audio_sha256": "hash-human", "source_dataset": "fleurs"}]
        pseudo = [{
            "sample_id": "pseudo-1",
            "text": "सहमति",
            "label_source": "teacher_consensus",
            "teacher_families": ["indicconformer_ctc", "whisper_seq2seq", "sravaani_fastconformer_tdt"],
            "audio_sha256": "hash-pseudo",
            "source_dataset": "common_voice",
        }]
        rows, report = self.run_merge(human, pseudo)
        self.assertEqual(len(rows), 2)
        self.assertEqual(report["human_records"], 1)
        self.assertEqual(report["teacher_consensus_records"], 1)
        self.assertEqual(report["teacher_pseudo_records"], 1)
        self.assertFalse(report["validation_test_manifests_read"])

    def test_consensus_missing_one_teacher_family_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "missing independent teacher provenance"):
            self.run_merge(
                [],
                [{
                    "sample_id": "pseudo-1",
                    "text": "सहमति",
                    "label_source": "teacher_consensus",
                    "teacher_families": ["whisper_seq2seq"],
                }],
            )

    def test_legacy_single_teacher_label_still_merges(self):
        rows, report = self.run_merge(
            [],
            [{
                "sample_id": "pseudo-1",
                "text": "पुराना",
                "label_source": "teacher_pseudo",
                "teacher_families": ["whisper_seq2seq"],
            }],
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(report["teacher_consensus_records"], 0)
        self.assertEqual(report["teacher_pseudo_records"], 1)

    def test_duplicate_audio_hash_is_deduplicated(self):
        rows, report = self.run_merge(
            [{"sample_id": "human-1", "text": "मानव", "audio_sha256": "same-hash"}],
            [{
                "sample_id": "pseudo-1",
                "text": "सहमति",
                "label_source": "teacher_consensus",
                "teacher_families": ["indicconformer_ctc", "whisper_seq2seq", "sravaani_fastconformer_tdt"],
                "audio_sha256": "same-hash",
            }],
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(report["teacher_consensus_records"], 0)


if __name__ == "__main__":
    unittest.main()
