"""Evaluate a trained SarathiTinyGPT checkpoint on a separate UTF-8 text file."""
from __future__ import annotations

import argparse
from pathlib import Path

import torch
import torch.nn.functional as F

from model import SarathiTinyGPT
from tokenizer import encode


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--data", required=True, help="Separate evaluation text file")
    parser.add_argument("--seq-len", type=int, default=None)
    args = parser.parse_args()

    if args.seq_len is not None and args.seq_len < 2:
        parser.error("--seq-len must be at least 2")

    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    vocab = checkpoint["vocab"]
    stoi = {token: index for index, token in enumerate(vocab)}
    config = checkpoint["config"]
    seq_len = args.seq_len or config["max_seq_len"]
    if seq_len > config["max_seq_len"]:
        parser.error("--seq-len cannot exceed the checkpoint model's max_seq_len")

    text = Path(args.data).read_text(encoding="utf-8")
    tokens = text
    token_ids = encode(tokens, stoi)
    if len(token_ids) < seq_len + 1:
        raise SystemExit(
            f"Evaluation text has {len(token_ids)} tokens; need at least {seq_len + 1}."
        )

    unknown_count = sum(token_id == 0 for token_id in token_ids)
    encoded = torch.tensor(token_ids, dtype=torch.long)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = SarathiTinyGPT(**config).to(device)
    model.load_state_dict(checkpoint["model_state"])
    model.eval()

    # Non-overlapping windows make the reported score reproducible.
    losses = []
    with torch.inference_mode():
        for start in range(0, encoded.numel() - seq_len, seq_len):
            x = encoded[start : start + seq_len].unsqueeze(0).to(device)
            y = encoded[start + 1 : start + seq_len + 1].unsqueeze(0).to(device)
            logits = model(x)
            losses.append(
                F.cross_entropy(
                    logits.reshape(-1, len(vocab)), y.reshape(-1), reduction="mean"
                ).item()
            )

    mean_loss = sum(losses) / len(losses)
    print("Evaluation tokens:", len(token_ids))
    print("Evaluation windows:", len(losses))
    print(f"Unknown token rate: {unknown_count / len(token_ids):.2%}")
    print(f"Mean next-token loss: {mean_loss:.4f}")
    print("Note: a low loss on one small text file does not prove general language ability.")


if __name__ == "__main__":
    main()
