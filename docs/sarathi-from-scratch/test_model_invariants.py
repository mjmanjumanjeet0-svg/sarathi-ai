"""Architecture invariants for Sarathi's causal Transformer prototype."""
from __future__ import annotations

import tempfile
from pathlib import Path

import torch

from model import SarathiTinyGPT, count_parameters


def main() -> None:
    torch.manual_seed(7)
    model = SarathiTinyGPT(
        vocab_size=19,
        d_model=16,
        n_heads=4,
        n_layers=2,
        max_seq_len=8,
        dropout=0.0,
    )
    model.eval()

    # Changing a future token must not change logits at earlier positions.
    original = torch.tensor([[1, 2, 3, 4, 5]], dtype=torch.long)
    changed_future = torch.tensor([[1, 2, 3, 9, 5]], dtype=torch.long)
    with torch.inference_mode():
        first_logits = model(original)
        second_logits = model(changed_future)
    torch.testing.assert_close(first_logits[:, :3, :], second_logits[:, :3, :])

    # The output must preserve batch and sequence dimensions.
    assert first_logits.shape == (1, 5, 19)

    # Invalid tensor rank and overlong context must fail clearly.
    try:
        model(torch.tensor([1, 2, 3]))
    except ValueError as exc:
        assert "shape [batch, sequence]" in str(exc)
    else:
        raise AssertionError("Model accepted a 1-D token tensor.")

    try:
        model(torch.ones((1, 9), dtype=torch.long))
    except ValueError as exc:
        assert "exceeds max_seq_len" in str(exc)
    else:
        raise AssertionError("Model accepted a sequence longer than its context.")

    assert count_parameters(model) > 0

    # A state-dict round trip must preserve deterministic evaluation logits.
    with tempfile.TemporaryDirectory(prefix="sarathi-invariants-") as temp:
        checkpoint = Path(temp) / "weights.pt"
        torch.save(model.state_dict(), checkpoint)
        restored = SarathiTinyGPT(
            vocab_size=19,
            d_model=16,
            n_heads=4,
            n_layers=2,
            max_seq_len=8,
            dropout=0.0,
        )
        restored.load_state_dict(torch.load(checkpoint, map_location="cpu", weights_only=True))
        restored.eval()
        with torch.inference_mode():
            restored_logits = restored(original)
        torch.testing.assert_close(first_logits, restored_logits)

    print("Sarathi model invariants passed: causal mask, shapes, limits, checkpoint round trip.")


if __name__ == "__main__":
    main()
