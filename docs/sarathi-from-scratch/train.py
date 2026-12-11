"""Train SarathiTinyGPT from random initialization on a UTF-8 text corpus."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch
import torch.nn.functional as F

from model import SarathiTinyGPT, count_parameters
from tokenizer import build_vocabulary, encode


def get_batch(
    data: torch.Tensor, batch_size: int, seq_len: int, device: torch.device
) -> tuple[torch.Tensor, torch.Tensor]:
    if data.numel() <= seq_len:
        raise ValueError("Text split is too short for the selected sequence length.")
    starts = torch.randint(0, data.numel() - seq_len, (batch_size,))
    x = torch.stack([data[start : start + seq_len] for start in starts])
    y = torch.stack([data[start + 1 : start + seq_len + 1] for start in starts])
    return x.to(device), y.to(device)


def validation_loss(
    model: SarathiTinyGPT,
    data: torch.Tensor,
    seq_len: int,
    vocab_size: int,
    device: torch.device,
) -> float:
    if data.numel() <= seq_len:
        raise ValueError("Validation text must contain more than seq_len tokens.")
    losses = []
    model.eval()
    with torch.inference_mode():
        for start in range(0, data.numel() - seq_len, seq_len):
            x = data[start : start + seq_len].unsqueeze(0).to(device)
            y = data[start + 1 : start + seq_len + 1].unsqueeze(0).to(device)
            logits = model(x)
            losses.append(
                F.cross_entropy(
                    logits.reshape(-1, vocab_size), y.reshape(-1), reduction="mean"
                ).item()
            )
    model.train()
    if not losses:
        raise ValueError("Validation text did not produce an evaluation window.")
    return sum(losses) / len(losses)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="data.txt")
    parser.add_argument(
        "--validation-data",
        default=None,
        help="Optional separate UTF-8 validation file; never reuse training text",
    )
    parser.add_argument("--eval-interval", type=int, default=100)
    parser.add_argument("--steps", type=int, default=1000)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seq-len", type=int, default=128)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--checkpoint", default="sarathi_tiny.pt")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.steps < 1 or args.batch_size < 1 or args.seq_len < 2:
        parser.error("steps and batch-size must be positive; seq-len must be at least 2")
    if args.eval_interval < 1:
        parser.error("--eval-interval must be positive")

    torch.manual_seed(args.seed)
    text = Path(args.data).read_text(encoding="utf-8")
    vocab, stoi = build_vocabulary(text)
    token_ids = encode(text, stoi)
    if len(token_ids) < args.seq_len + 1:
        raise SystemExit(
            f"Training text has too few tokens; need at least {args.seq_len + 1}. "
            "Add more text or reduce --seq-len."
        )

    encoded = torch.tensor(token_ids, dtype=torch.long)
    validation_encoded = None
    if args.validation_data:
        validation_text = Path(args.validation_data).read_text(encoding="utf-8")
        validation_ids = encode(validation_text, stoi)
        if len(validation_ids) <= args.seq_len:
            raise SystemExit(
                f"Validation text has {len(validation_ids)} tokens; need more than "
                f"{args.seq_len}. Add validation text or reduce --seq-len."
            )
        validation_encoded = torch.tensor(validation_ids, dtype=torch.long)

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
    print("Validation enabled:", validation_encoded is not None)

    model.train()
    for step in range(1, args.steps + 1):
        inputs, targets = get_batch(encoded, args.batch_size, args.seq_len, device)
        logits = model(inputs)
        loss = F.cross_entropy(logits.reshape(-1, len(vocab)), targets.reshape(-1))

        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()

        if step == 1 or step % args.eval_interval == 0 or step == args.steps:
            line = f"step {step}/{args.steps} - train_loss: {loss.item():.4f}"
            if validation_encoded is not None:
                val_loss = validation_loss(
                    model, validation_encoded, args.seq_len, len(vocab), device
                )
                line += f" - val_loss: {val_loss:.4f}"
            print(line)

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
                "corpus_characters": len(text),
                "corpus_tokens": len(encoded),
                "tokenizer": "unicode_word_v1",
                "validation_data": str(args.validation_data) if args.validation_data else None,
                "eval_interval": args.eval_interval,
            },
        },
        checkpoint_path,
    )
    print("Saved checkpoint:", checkpoint_path.resolve())


if __name__ == "__main__":
    main()
