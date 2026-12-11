"""Generate text from a SarathiTinyGPT checkpoint."""
from __future__ import annotations

import argparse

import torch

from model import SarathiTinyGPT


@torch.no_grad()
def generate(
    model: SarathiTinyGPT,
    token_ids: torch.Tensor,
    max_new_tokens: int,
    temperature: float = 0.8,
) -> torch.Tensor:
    if temperature <= 0:
        raise ValueError("temperature must be greater than zero")

    model.eval()
    for _ in range(max_new_tokens):
        context = token_ids[:, -model.max_seq_len :]
        logits = model(context)[:, -1, :] / temperature
        probabilities = torch.softmax(logits, dim=-1)
        next_token = torch.multinomial(probabilities, num_samples=1)
        token_ids = torch.cat((token_ids, next_token), dim=1)
    return token_ids


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", default="sarathi_tiny.pt")
    parser.add_argument("--prompt", default="नमस्ते")
    parser.add_argument("--tokens", type=int, default=100)
    parser.add_argument("--temperature", type=float, default=0.8)
    args = parser.parse_args()

    if args.tokens < 0:
        parser.error("--tokens cannot be negative")

    # Checkpoints are locally created by train.py; do not load untrusted files.
    checkpoint = torch.load(args.checkpoint, map_location="cpu", weights_only=False)
    vocab = checkpoint["vocab"]
    stoi = {character: index for index, character in enumerate(vocab)}
    model = SarathiTinyGPT(**checkpoint["config"])
    model.load_state_dict(checkpoint["model_state"])

    prompt_ids = [stoi.get(character, 0) for character in args.prompt]
    if not prompt_ids:
        prompt_ids = [0]
    tokens = torch.tensor([prompt_ids], dtype=torch.long)
    result = generate(model, tokens, args.tokens, args.temperature)[0].tolist()
    print("".join(vocab[index] for index in result if index != 0))


if __name__ == "__main__":
    main()
