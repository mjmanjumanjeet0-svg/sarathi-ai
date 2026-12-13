"""Regression tests for safe checkpoint loading in the benchmark tool."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "sarathi-from-scratch"))

import benchmark_checkpoints


class BenchmarkCheckpointSecurityTests(unittest.TestCase):
    def test_checkpoint_load_restricts_deserialization(self):
        checkpoint = {
            "config": {"vocab_size": 2, "max_seq_len": 4, "n_embd": 4, "n_head": 1, "n_layer": 1, "dropout": 0.0},
            "vocab": ["<unk>", "नमस्ते"],
            "tokenizer_type": "word",
            "model_state": {},
        }
        with patch.object(benchmark_checkpoints.torch, "load", return_value=checkpoint) as mocked_load:
            loaded, tokenizer, stoi = benchmark_checkpoints.load_checkpoint(Path("trusted.pt"))
        mocked_load.assert_called_once_with(Path("trusted.pt"), map_location="cpu", weights_only=True)
        self.assertEqual(loaded, checkpoint)
        self.assertIsNone(tokenizer)
        self.assertEqual(stoi, {"<unk>": 0, "नमस्ते": 1})

    def test_invalid_checkpoint_structure_is_rejected(self):
        with patch.object(benchmark_checkpoints.torch, "load", return_value={"vocab": []}):
            with self.assertRaisesRegex(ValueError, "Invalid trusted checkpoint structure"):
                benchmark_checkpoints.load_checkpoint(Path("invalid.pt"))

    def test_invalid_word_vocabulary_is_rejected(self):
        checkpoint = {
            "config": {"vocab_size": 2},
            "vocab": ["नमस्ते", "<unk>"],
            "model_state": {},
        }
        with patch.object(benchmark_checkpoints.torch, "load", return_value=checkpoint):
            with self.assertRaisesRegex(ValueError, "vocabulary"):
                benchmark_checkpoints.load_checkpoint(Path("invalid-vocab.pt"))

    def test_missing_model_state_is_rejected(self):
        checkpoint = {
            "config": {"vocab_size": 2},
            "vocab": ["<unk>", "नमस्ते"],
        }
        with patch.object(benchmark_checkpoints.torch, "load", return_value=checkpoint):
            with self.assertRaisesRegex(ValueError, "model_state"):
                benchmark_checkpoints.load_checkpoint(Path("missing-state.pt"))


if __name__ == "__main__":
    unittest.main()
