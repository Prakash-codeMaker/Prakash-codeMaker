from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from research.data_audit.audit_hindi_training_manifest import audit_rows


def row(**overrides):
    data = {
        "sample_id": "sample-1",
        "source_dataset": "example/hindi",
        "source_component": "common_voice",
        "source_revision": "abc123",
        "source_split": "train",
        "source_license": "cc-by-4.0",
        "rights_review_status": "approved",
        "rights_review_reference": "rights-review-2026-12-26",
        "audio_sha256": "hash-1",
        "audio_path": "/tmp/audio.flac",
        "text": "नमस्ते दुनिया",
        "label_source": "human",
        "speaker_id": "speaker-1",
        "speaker_id_source": "dataset_row_speaker_id",
    }
    data.update(overrides)
    return data


class HindiManifestAuditTests(unittest.TestCase):
    def audit(self, rows, *, require_human_labels=True, **kwargs):
        return audit_rows(
            rows,
            allowed_sources={"example/hindi"},
            allowed_licenses={"cc-by-4.0"},
            require_human_labels=require_human_labels,
            **kwargs,
        )

    def test_approved_human_training_row_passes(self):
        result = self.audit([row()])
        self.assertEqual(result["accepted_records"], 1)
        self.assertEqual(result["failure_count"], 0)

    def test_unknown_license_fails_closed(self):
        result = self.audit([row(source_license="other")])
        self.assertGreater(result["failure_count"], 0)
        self.assertTrue(any("license not explicitly allow-listed" in x["reason"] for x in result["failures"]))

    def test_missing_rights_reference_fails(self):
        result = self.audit([row(rights_review_reference="")])
        self.assertTrue(any("rights_review_reference" in x["reason"] for x in result["failures"]))

    def test_public_test_source_is_blocked(self):
        result = self.audit([row(source_component="Lahaja")])
        self.assertTrue(any("evaluation-contaminated" in x["reason"] for x in result["failures"]))

    def test_non_training_split_is_blocked(self):
        result = self.audit([row(source_split="test")])
        self.assertTrue(any("non-training" in x["reason"] for x in result["failures"]))

    def test_duplicate_audio_hash_is_blocked(self):
        result = self.audit([row(), row(sample_id="sample-2")])
        self.assertTrue(any("duplicate audio hash" in x["reason"] for x in result["failures"]))

    def test_speaker_sentinel_is_not_real_identity(self):
        result = self.audit([row(speaker_id="split:train", speaker_id_source="official_split_sentinel")])
        self.assertFalse(result["speaker_identity_complete"])
        self.assertFalse(result["speaker_independence_claim_allowed"])

    def test_single_teacher_pseudo_label_is_not_admitted(self):
        result = self.audit([row(label_source="teacher_pseudo")], require_human_labels=False)
        self.assertTrue(any("single-teacher pseudo-label" in x["reason"] for x in result["failures"]))

    def test_consensus_below_threshold_is_rejected(self):
        result = self.audit([row(
            label_source="teacher_consensus",
            teacher_families=["whisper_seq2seq", "indicconformer_ctc", "sravaani_fastconformer_tdt"],
            teacher_agreement_score=0.84,
        )], require_human_labels=False)
        self.assertTrue(any("teacher_agreement_score is below" in x["reason"] for x in result["failures"]))

    def test_mixed_human_and_three_teacher_consensus_rows_pass(self):
        human = row(sample_id="human-1", audio_sha256="human-hash")
        consensus = row(
            sample_id="consensus-1",
            audio_sha256="consensus-hash",
            label_source="teacher_consensus",
            teacher_families=["whisper_seq2seq", "indicconformer_ctc", "sravaani_fastconformer_tdt"],
            teacher_agreement_score=0.93,
        )
        result = self.audit([human, consensus], require_human_labels=False)
        self.assertEqual(result["accepted_records"], 2)
        self.assertEqual(result["failure_count"], 0)

    def test_human_only_mode_rejects_three_teacher_consensus(self):
        consensus = row(
            label_source="teacher_consensus",
            teacher_families=["whisper_seq2seq", "indicconformer_ctc", "sravaani_fastconformer_tdt"],
            teacher_agreement_score=0.93,
        )
        result = self.audit([consensus])
        self.assertTrue(any("human-only mode" in x["reason"] for x in result["failures"]))

    def test_mixed_mode_rejects_blank_transcripts_and_unknown_label_sources(self):
        blank = row(sample_id="blank", audio_sha256="blank-hash", text="", label_source="human")
        unknown = row(sample_id="unknown", audio_sha256="unknown-hash", label_source="unlabelled")
        result = self.audit([blank, unknown], require_human_labels=False)
        self.assertTrue(any("empty transcript" in x["reason"] for x in result["failures"]))
        self.assertTrue(any("unknown label_source" in x["reason"] for x in result["failures"]))

    def test_source_leaf_public_test_corpus_is_blocked(self):
        result = self.audit([row(source_dataset="ai4bharat/Lahaja", source_component="mixed")])
        self.assertTrue(any("evaluation-contaminated" in x["reason"] for x in result["failures"]))

    def test_missing_source_component_is_rejected(self):
        result = self.audit([row(source_component="")])
        self.assertTrue(any("missing source_component" in x["reason"] for x in result["failures"]))


if __name__ == "__main__":
    unittest.main()
