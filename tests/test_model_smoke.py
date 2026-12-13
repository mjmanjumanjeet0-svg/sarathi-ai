"""CPU smoke tests for the actual SarathiTinyGPT PyTorch implementation."""
from __future__ import annotations
import sys
import unittest
from pathlib import Path
import torch
MODULE_DIR = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE_DIR))
from model import SarathiTinyGPT  # noqa: E402

class SarathiModelSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        torch.manual_seed(7)
        self.config = {"vocab_size": 32, "max_seq_len": 8, "n_embd": 16,
                       "n_head": 4, "n_layer": 2, "dropout": 0.0}
        self.model = SarathiTinyGPT(**self.config)

    def test_forward_shape_and_finite_logits(self) -> None:
        tokens = torch.randint(0, self.config["vocab_size"], (2, 6))
        logits = self.model(tokens)
        self.assertEqual(tuple(logits.shape), (2, 6, self.config["vocab_size"]))
        self.assertTrue(torch.isfinite(logits).all().item())

    def test_causal_attention_does_not_leak_future_tokens(self) -> None:
        self.model.eval()
        first = torch.tensor([[1, 2, 3, 4, 5]])
        changed_future = torch.tensor([[1, 2, 3, 9, 8]])
        with torch.inference_mode():
            original_logits = self.model(first)
            changed_logits = self.model(changed_future)
        torch.testing.assert_close(original_logits[:, :3, :], changed_logits[:, :3, :],
                                   rtol=1e-5, atol=1e-6)

    def test_loss_backpropagates_finite_gradients(self) -> None:
        tokens = torch.randint(0, self.config["vocab_size"], (2, 6))
        targets = torch.randint(0, self.config["vocab_size"], (2, 6))
        logits = self.model(tokens)
        loss = torch.nn.functional.cross_entropy(logits.reshape(-1, logits.size(-1)),
                                                 targets.reshape(-1))
        self.assertTrue(torch.isfinite(loss).item())
        loss.backward()
        gradients = [p.grad for p in self.model.parameters() if p.grad is not None]
        self.assertTrue(gradients)
        self.assertTrue(all(torch.isfinite(grad).all().item() for grad in gradients))

    def test_input_and_output_embeddings_are_tied(self) -> None:
        self.assertIs(self.model.token_embedding.weight, self.model.lm_head.weight)

    def test_state_dict_round_trip_preserves_logits(self) -> None:
        self.model.eval()
        tokens = torch.tensor([[1, 2, 3, 4]])
        with torch.inference_mode():
            expected = self.model(tokens)
        restored = SarathiTinyGPT(**self.config)
        restored.load_state_dict(self.model.state_dict())
        restored.eval()
        with torch.inference_mode():
            actual = restored(tokens)
        torch.testing.assert_close(expected, actual)

    def test_invalid_input_shapes_and_token_ids_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "shape"):
            self.model(torch.tensor([1, 2, 3]))
        with self.assertRaisesRegex(ValueError, "outside"):
            self.model(torch.tensor([[self.config["vocab_size"]]]))
        with self.assertRaisesRegex(ValueError, "context window"):
            self.model(torch.ones((1, self.config["max_seq_len"] + 1), dtype=torch.long))

if __name__ == "__main__":
    unittest.main(verbosity=2)
