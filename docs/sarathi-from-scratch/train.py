"""Train SarathiTinyGPT from random initialization on a UTF-8 text corpus."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
import torch.nn.functional as F

from model import SarathiTinyGPT, count_parameters
from tokenizer import build_vocabulary, encode


def build_vocabulary(text: str) -> tuple[list[str], dict[str, int]]:
    # ID 0 is reserved for characters not present in the training corpus.
    vocab = ["<unk>"] + sorted(set(text))
    return vocab, {character: index for index, character in enumerate(vocab)}


def encode(text: str, stoi: dict[str, int]) -> list[int]:
    return [stoi.get(character, 0) for character in text]


def get_batch(
    data: torch.Tensor, batch_size: int, seq_len: int, device: torch.device
) -> tuple[torch.Tensor, torch.Tensor]:
    if data.numel() <= seq_len:
        raise ValueError("Training corpus is too short for the selected sequence length.")
    starts = torch.randint(0, data.numel() - seq_len, (batch_size,))
    x = torch.stack([data[start : start + seq_len] for start in starts])
    y = torch.stack([data[start + 1 : start + seq_len + 1] for start in starts])
    return x.to(device), y.to(device)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data.txt")
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seq-len", type=int, default=128)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--checkpoint", default="sarathi_tiny.pt")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.steps < 1 or args.batch_size < 1 or args.seq_len < 2:
        parser.error("steps and batch-size must be positive; seq-len must be at least 2")

    torch.manual_seed(args.seed)
    text = Path(args.data).read_text(encoding="utf-8")
    if len(encode(text, {token: index for index, token in enumerate(build_vocabulary(text)[0])})) < args.seq_len + 1:
        raise SystemExit(
            f"Training text has too few tokens; need at least {args.seq_len + 1}. "
            "Add more text or reduce --seq-len."
        )

    vocab, stoi = build_vocabulary(text)
    encoded = torch.tensor(encode(text, stoi), dtype=torch.long)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    config = {
        "vocab_size": len(vocab),
        "d_model": 64,
        "n_heads": 4,
        "n_layers": 2,
        "max_seq_len": args.seq_len,
        "dropout": 0.1,
    }
    model = SarathiTinyGPT(**config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.learning_rate)

    print("Sarathi from-scratch training")
    print("Device:", device)
    print("Vocabulary size:", len(vocab))
    print("Trainable parameters:", count_parameters(model))

    model.train()
    for step in range(1, args.steps + 1):
        inputs, targets = get_batch(encoded, args.batch_size, args.seq_len, device)
        logits = model(inputs)
        loss = F.cross_entropy(logits.reshape(-1, len(vocab)), targets.reshape(-1))

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()

        if step == 1 or step % 100 == 0 or step == args.steps:
            print(f"step {step}/{args.steps} - loss: {loss.item():.4f}")

    checkpoint_path = Path(args.checkpoint)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    torch.save(
        {
            "model_state": model.cpu().state_dict(),
            "vocab": vocab,
            "config": config,
            "training": {
                "steps": args.steps,
                "seed": args.seed,
                "corpus_characters": len(text),\n                "corpus_tokens": len(encoded),\n                "tokenizer": "unicode_word_v1",
            },
        },
        checkpoint_path,
    )
    print("Saved checkpoint:", checkpoint_path.resolve())


if __name__ == "__main__":
    main()
