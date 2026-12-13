"""Fail-closed validation tests for local inference checkpoints."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "sarathi-from-scratch"))
from inference_chat import load_assets  # noqa: E402


class InferenceCheckpointValidationTests(unittest.TestCase):
    def load_mock_checkpoint(self, checkpoint):
        with patch("inference_chat.torch.load", return_value=checkpoint):
            return load_assets(Path("unused-checkpoint.pt"), torch.device("cpu"))

    def test_checkpoint_loading_uses_weights_only_mode(self):
        with patch("inference_chat.torch.load", return_value={}) as mocked_load:
            with self.assertRaisesRegex(ValueError, "Invalid checkpoint structure"):
                load_assets(Path("unused-checkpoint.pt"), torch.device("cpu"))
        self.assertIs(mocked_load.call_args.kwargs["weights_only"], True)

    def test_duplicate_vocabulary_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "vocabulary is invalid"):
            self.load_mock_checkpoint({
                "config": {}, "vocab": ["<unk>", "same", "same"],
                "tokenizer_type": "word",
            })

    def test_non_string_vocabulary_entry_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "vocabulary is invalid"):
            self.load_mock_checkpoint({
                "config": {}, "vocab": ["<unk>", 7],
                "tokenizer_type": "word",
            })

    def test_missing_bpe_metadata_fields_are_rejected_cleanly(self):
        with self.assertRaisesRegex(ValueError, "BPE tokenizer metadata"):
            self.load_mock_checkpoint({
                "config": {}, "vocab": ["<unk>", "x"],
                "tokenizer_type": "bpe", "tokenizer_data": {"vocab": ["<unk>", "x"]},
            })

    def test_malformed_bpe_merge_is_rejected_as_value_error(self):
        with self.assertRaisesRegex(ValueError, "Invalid BPE tokenizer metadata"):
            self.load_mock_checkpoint({
                "config": {}, "vocab": ["<unk>", "x"],
                "tokenizer_type": "bpe",
                "tokenizer_data": {"merges": [["x"]], "vocab": ["<unk>", "x"]},
            })

    def test_invalid_model_configuration_is_rejected_cleanly(self):
        with self.assertRaisesRegex(ValueError, "configuration or weights are invalid"):
            self.load_mock_checkpoint({
                "config": {}, "vocab": ["<unk>", "x"],
                "tokenizer_type": "word",
            })

    def test_invalid_model_weights_are_rejected_cleanly(self):
        config = {
            "vocab_size": 2, "max_seq_len": 4, "n_embd": 8,
            "n_head": 2, "n_layer": 1, "dropout": 0.0,
        }
        with self.assertRaisesRegex(ValueError, "configuration or weights are invalid"):
            self.load_mock_checkpoint({
                "config": config, "vocab": ["<unk>", "x"],
                "tokenizer_type": "word", "model_state": {},
            })

    def test_unknown_tokenizer_type_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Unsupported tokenizer type"):
            self.load_mock_checkpoint({
                "config": {}, "vocab": ["<unk>", "x"],
                "tokenizer_type": "unknown",
            })


if __name__ == "__main__":
    unittest.main(verbosity=2)
