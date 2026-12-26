from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import soundfile as sf
import torch
from torch import nn

from research.teacher_student.train_xlsr_ctc_student import (
    GraphemeVocabulary,
    collate,
    decode_greedy,
    graphemes,
    normalize_text,
    run_batch,
    score_rows,
    teacher_weight,
    validate_training_manifest,
)


class DummyFeatureExtractor:
    def __call__(self, waveforms, sampling_rate, padding, return_attention_mask, return_tensors):
        self.assertions = (sampling_rate, padding, return_attention_mask, return_tensors)
        width = max(len(waveform) for waveform in waveforms)
        values = np.zeros((len(waveforms), width), dtype=np.float32)
        mask = np.zeros((len(waveforms), width), dtype=np.int64)
        for index, waveform in enumerate(waveforms):
            values[index, :len(waveform)] = waveform
            mask[index, :len(waveform)] = 1
        return {
            "input_values": torch.from_numpy(values),
            "attention_mask": torch.from_numpy(mask),
        }


class DummyEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.scale = nn.Parameter(torch.tensor(1.0))

    def forward(self, input_values, attention_mask):
        hidden = input_values.unsqueeze(-1).repeat(1, 1, 4) * self.scale
        return SimpleNamespace(last_hidden_state=hidden)

    def _get_feat_extract_output_lengths(self, lengths):
        return lengths


class XlsrStudentUnitTests(unittest.TestCase):
    def test_normalization_and_grapheme_units_preserve_devanagari_clusters(self):
        self.assertEqual(normalize_text("नमस्ते, भारत!"), "नमस्ते भारत")
        self.assertEqual(graphemes("कि"), ["कि"])
        self.assertEqual(graphemes("नमस्ते"), ["न", "म", "स्", "ते"])

    def test_vocabulary_encodes_and_decodes_unknowns_without_silent_deletion(self):
        vocab = GraphemeVocabulary.from_training_rows([
            {"text": "नमस्ते भारत"},
            {"text": "हिंदी भाषण"},
        ])
        encoded = vocab.encode("नमस्ते भारत")
        self.assertTrue(encoded)
        self.assertEqual(vocab.decode(encoded), "नमस्ते भारत")
        unknown = vocab.decode([0, 1, 2])
        self.assertIn("�", unknown)

    def test_human_and_consensus_loss_weights_are_capped(self):
        human = {"label_source": "human"}
        consensus = {
            "label_source": "teacher_consensus",
            "teacher_agreement_score": 0.93,
            "teacher_families": ["whisper_seq2seq", "indicconformer_ctc", "sravaani_fastconformer_tdt"],
        }
        self.assertEqual(teacher_weight(human, 0.25), 1.0)
        self.assertAlmostEqual(teacher_weight(consensus, 0.25), 0.2325)
        self.assertLessEqual(teacher_weight(consensus, 0.25), 0.25)

    def test_training_manifest_requires_audio_hash_and_only_training_splits(self):
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "audio.wav"
            sf.write(audio, np.zeros(1600, dtype=np.float32), 16000)
            good = [{
                "sample_id": "human-1",
                "audio_path": str(audio),
                "text": "नमस्ते भारत",
                "audio_sha256": "a" * 64,
                "source_split": "train",
                "label_source": "human",
            }]
            self.assertEqual(
                validate_training_manifest(good),
                {"training_records": 1, "human_records": 1, "teacher_consensus_records": 0},
            )
            bad_hash = [dict(good[0], audio_sha256="")]
            with self.assertRaisesRegex(ValueError, "audio_sha256"):
                validate_training_manifest(bad_hash)
            bad_split = [dict(good[0], source_split="test")]
            with self.assertRaisesRegex(ValueError, "held-out"):
                validate_training_manifest(bad_split)

    def test_single_teacher_pseudo_labels_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "audio.wav"
            sf.write(audio, np.zeros(1600, dtype=np.float32), 16000)
            row = {
                "sample_id": "pseudo-1",
                "audio_path": str(audio),
                "text": "नमस्ते",
                "audio_sha256": "b" * 64,
                "source_split": "train_audio_only_no_transcript",
                "label_source": "teacher_pseudo",
            }
            with self.assertRaisesRegex(ValueError, "Single-teacher"):
                validate_training_manifest([row])

    def test_consensus_requires_two_families_and_high_agreement(self):
        with tempfile.TemporaryDirectory() as tmp:
            audio = Path(tmp) / "audio.wav"
            sf.write(audio, np.zeros(1600, dtype=np.float32), 16000)
            base = {
                "sample_id": "pseudo-1",
                "audio_path": str(audio),
                "text": "नमस्ते",
                "audio_sha256": "c" * 64,
                "source_split": "train_audio_only_no_transcript",
                "label_source": "teacher_consensus",
                "teacher_families": ["whisper_seq2seq", "indicconformer_ctc"],
                "teacher_agreement_score": 0.90,
            }
            self.assertEqual(validate_training_manifest([base])["teacher_consensus_records"], 1)
            with self.assertRaisesRegex(ValueError, "two independent"):
                validate_training_manifest([dict(base, teacher_families=["whisper_seq2seq"])])
            with self.assertRaisesRegex(ValueError, r"\[0.88, 1.0\]"):
                validate_training_manifest([dict(base, teacher_agreement_score=0.85)])

    def test_collate_builds_padded_audio_and_grapheme_targets(self):
        with tempfile.TemporaryDirectory() as tmp:
            audio_a = Path(tmp) / "a.wav"
            audio_b = Path(tmp) / "b.wav"
            sf.write(audio_a, np.zeros(1600, dtype=np.float32), 16000)
            sf.write(audio_b, np.zeros(2400, dtype=np.float32), 16000)
            rows = [
                {"sample_id": "a", "audio_path": str(audio_a), "text": "नमस्ते", "label_source": "human"},
                {"sample_id": "b", "audio_path": str(audio_b), "text": "भारत", "label_source": "human"},
            ]
            vocab = GraphemeVocabulary.from_training_rows(rows)
            batch = collate(rows, DummyFeatureExtractor(), vocab)
            self.assertEqual(tuple(batch["input_values"].shape), (2, 2400))
            self.assertEqual(tuple(batch["attention_mask"].shape), (2, 2400))
            self.assertEqual(tuple(batch["targets"].shape), (2, 6))
            self.assertEqual(batch["weights"].tolist(), [1.0, 1.0])

    def test_ctc_batch_forward_returns_finite_loss_and_expected_shapes(self):
        encoder = DummyEncoder()
        head = nn.Linear(4, 5)
        batch = {
            "input_values": torch.randn(2, 8),
            "attention_mask": torch.ones(2, 8, dtype=torch.long),
            "targets": torch.tensor([[2, 3], [2, -100]]),
            "target_lengths": torch.tensor([2, 1]),
            "weights": torch.tensor([1.0, 0.25]),
        }
        loss, logits, lengths = run_batch(
            encoder,
            head,
            batch,
            torch.device("cpu"),
            nn.CTCLoss(blank=0, reduction="none", zero_infinity=True),
            train=True,
        )
        self.assertTrue(torch.isfinite(loss))
        self.assertEqual(tuple(logits.shape), (2, 8, 5))
        self.assertEqual(lengths.tolist(), [8, 8])

    def test_scoring_uses_word_and_grapheme_error_rates(self):
        result = score_rows(["नमस्ते भारत"], ["नमस्ते भारत"])
        self.assertEqual(result["wer"], 0.0)
        self.assertEqual(result["cer"], 0.0)
        result = score_rows(["नमस्ते भारत"], ["नमस्ते देश"])
        self.assertGreater(result["wer"], 0.0)
        self.assertGreater(result["cer"], 0.0)

    def test_ctc_greedy_decode_collapses_repeats_and_removes_blank(self):
        vocab = GraphemeVocabulary(["<blank>", "<unk>", "अ", "ब"])
        logits = torch.tensor([[
            [0.0, 0.0, 8.0, 0.0],
            [0.0, 0.0, 7.0, 0.0],
            [8.0, 0.0, 0.0, 0.0],
            [0.0, 0.0, 0.0, 8.0],
            [8.0, 0.0, 0.0, 0.0],
        ]])
        self.assertEqual(decode_greedy(logits, torch.tensor([5]), vocab), ["अब"])


if __name__ == "__main__":
    unittest.main()
