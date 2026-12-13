"""End-to-end tests for benchmarking trusted local Sarathi checkpoints."""
from pathlib import Path
import sys
import tempfile
import unittest

import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "docs" / "sarathi-from-scratch"))

from benchmark_checkpoints import benchmark, validate_report_output_path
from model import SarathiTinyGPT
from subword_tokenizer import train_bpe


class CheckpointBenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)
        self.config = {
            "vocab_size": 8,
            "max_seq_len": 4,
            "n_embd": 8,
            "n_head": 2,
            "n_layer": 1,
            "dropout": 0.0,
            "bias": True,
        }
        self.device = torch.device("cpu")

    def save_checkpoint(self, name, vocab, tokenizer_type="word", tokenizer_data=None):
        config = dict(self.config, vocab_size=len(vocab))
        torch.manual_seed(7)
        model = SarathiTinyGPT(**config)
        path = self.root / name
        torch.save({
            "config": config,
            "vocab": vocab,
            "tokenizer_type": tokenizer_type,
            "tokenizer_data": tokenizer_data,
            "model_state": model.state_dict(),
            "step": 3,
        }, path)
        return path

    def assert_valid_report(self, report):
        self.assertEqual(report["step"], 3)
        self.assertEqual(len(report["checkpoint_sha256"]), 64)
        self.assertEqual(len(report["evaluation_text_sha256"]), 64)
        self.assertGreater(report["parameter_count"], 0)
        self.assertGreater(report["evaluation_windows_per_pass"], 0)
        self.assertGreater(report["held_out_tokens"], 0)
        self.assertGreater(report["scored_target_tokens_per_pass"], 0)
        self.assertEqual(report["total_scored_target_tokens"], report["scored_target_tokens_per_pass"] * report["benchmark_repeats"])
        self.assertGreaterEqual(report["unknown_token_rate"], 0.0)
        self.assertGreater(report["perplexity"], 0.0)
        self.assertGreaterEqual(report["mean_next_token_loss"], 0.0)
        self.assertGreater(report["elapsed_seconds"], 0.0)
        self.assertGreater(report["evaluated_tokens_per_second"], 0.0)

    def test_word_checkpoint_benchmark_runs_end_to_end(self):
        vocab = ["<unk>", "नमस्ते", "भारत", "है", "।", "सारथी"]
        checkpoint = self.save_checkpoint("word.pt", vocab)
        report = benchmark(checkpoint, "नमस्ते भारत है। नमस्ते भारत है।", self.device, 1)
        self.assertEqual(report["tokenizer"], "word")
        self.assertEqual(report["vocabulary_size"], len(vocab))
        self.assert_valid_report(report)

    def test_repeats_scale_scored_tokens_and_keep_loss_finite(self):
        vocab = ["<unk>", "नमस्ते", "भारत", "है", "।", "सारथी"]
        checkpoint = self.save_checkpoint("repeat.pt", vocab)
        text = "नमस्ते भारत है। सारथी नमस्ते भारत है।"
        once = benchmark(checkpoint, text, self.device, 1)
        twice = benchmark(checkpoint, text, self.device, 2)
        self.assertEqual(twice["total_scored_target_tokens"], 2 * once["total_scored_target_tokens"])
        self.assertAlmostEqual(twice["mean_next_token_loss"], once["mean_next_token_loss"], places=5)

    def test_bpe_checkpoint_benchmark_runs_end_to_end(self):
        training_text = "नमस्ते भारत सारथी नमस्ते भारत सारथी"
        merges, vocab = train_bpe(training_text, num_merges=8)
        tokenizer_data = {"merges": merges, "vocab": vocab}
        checkpoint = self.save_checkpoint("bpe.pt", vocab, "bpe", tokenizer_data)
        report = benchmark(checkpoint, training_text * 3, self.device, 1)
        self.assertEqual(report["tokenizer"], "bpe")
        self.assertEqual(report["vocabulary_size"], len(vocab))
        self.assert_valid_report(report)


    def test_report_output_rejects_checkpoint_and_data_inputs(self):
        data = self.root / "heldout.txt"
        checkpoint = self.root / "model.pt"
        data.write_text("protected data", encoding="utf-8")
        checkpoint.write_text("protected checkpoint", encoding="utf-8")
        for source in (data, checkpoint):
            with self.subTest(source=source.name):
                with self.assertRaisesRegex(ValueError, "must differ from all input"):
                    validate_report_output_path(source, data, [checkpoint])
        self.assertEqual(data.read_text(encoding="utf-8"), "protected data")
        self.assertEqual(checkpoint.read_text(encoding="utf-8"), "protected checkpoint")

    def test_report_output_rejects_hardlink_to_input(self):
        data = self.root / "heldout.txt"
        alias = self.root / "heldout-alias.txt"
        checkpoint = self.root / "model.pt"
        data.write_text("protected data", encoding="utf-8")
        checkpoint.write_text("checkpoint", encoding="utf-8")
        alias.hardlink_to(data)
        with self.assertRaisesRegex(ValueError, "must differ from all input"):
            validate_report_output_path(alias, data, [checkpoint])
        self.assertEqual(data.read_text(encoding="utf-8"), "protected data")

if __name__ == "__main__":
    unittest.main()
