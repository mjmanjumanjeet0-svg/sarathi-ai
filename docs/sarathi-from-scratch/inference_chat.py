"""Terminal text-generation demo for a trusted, locally trained Sarathi checkpoint.

This is raw next-token continuation, not an instruction-tuned assistant or web service.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import torch
from model import SarathiTinyGPT
from tokenizer import encode, decode
from subword_tokenizer import BPETokenizer


def load_assets(path: Path, device: torch.device):
    checkpoint = torch.load(path, map_location="cpu", weights_only=False)
    if not isinstance(checkpoint, dict) or not isinstance(checkpoint.get("config"), dict):
        raise ValueError("Invalid checkpoint structure.")
    vocab = checkpoint.get("vocab")
    if (not isinstance(vocab, list) or not vocab or vocab[0] != "<unk>"
            or not all(isinstance(token, str) and token for token in vocab)
            or len(set(vocab)) != len(vocab)):
        raise ValueError("Checkpoint vocabulary is invalid.")
    kind = checkpoint.get("tokenizer_type", "word")
    if kind == "bpe":
        metadata = checkpoint.get("tokenizer_data")
        if (not isinstance(metadata, dict)
                or not isinstance(metadata.get("merges"), list)
                or not isinstance(metadata.get("vocab"), list)):
            raise ValueError("BPE tokenizer metadata is missing or invalid.")
        try:
            tokenizer = BPETokenizer(metadata["merges"], metadata["vocab"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid BPE tokenizer metadata: {exc}") from exc
        if tokenizer.vocab != vocab:
            raise ValueError("BPE tokenizer vocabulary mismatch.")
        stoi = None
    elif kind == "word":
        tokenizer = None
        stoi = {token: index for index, token in enumerate(vocab)}
    else:
        raise ValueError("Unsupported tokenizer type.")
    try:
        model = SarathiTinyGPT(**checkpoint["config"]).to(device)
        model.load_state_dict(checkpoint["model_state"])
    except (TypeError, KeyError, RuntimeError, ValueError) as exc:
        raise ValueError(f"Checkpoint model configuration or weights are invalid: {exc}") from exc
    model.eval()
    return checkpoint, model, tokenizer, stoi, vocab


def sample_next(logits: torch.Tensor, temperature: float, top_k: int) -> int:
    if temperature <= 0:
        raise ValueError("Temperature must be greater than zero.")
    logits = logits / temperature
    if top_k > 0:
        values, _ = torch.topk(logits, min(top_k, logits.numel()))
        logits[logits < values[-1]] = float("-inf")
    probabilities = torch.softmax(logits, dim=-1)
    return int(torch.multinomial(probabilities, num_samples=1).item())


@torch.inference_mode()
def generate(model, prompt_ids: list[int], config: dict, max_new_tokens: int,
             temperature: float, top_k: int, device: torch.device) -> list[int]:
    generated = []
    context_limit = int(config["max_seq_len"])
    tokens = list(prompt_ids)
    if not tokens:
        raise ValueError("Prompt produced no tokens; enter some text first.")
    for _ in range(max_new_tokens):
        context = torch.tensor(tokens[-context_limit:], dtype=torch.long, device=device).unsqueeze(0)
        logits = model(context)[0, -1, :]
        next_id = sample_next(logits, temperature, top_k)
        tokens.append(next_id)
        generated.append(next_id)
    return generated


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--prompt", help="Generate once from this prompt; otherwise start interactive mode.")
    parser.add_argument("--max-new-tokens", type=int, default=80)
    parser.add_argument("--temperature", type=float, default=0.9)
    parser.add_argument("--top-k", type=int, default=40)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    args = parser.parse_args()
    if args.max_new_tokens < 1 or args.top_k < 0 or args.temperature <= 0:
        parser.error("max-new-tokens and temperature must be positive; top-k cannot be negative.")
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("CUDA was requested but is unavailable.")
    device = torch.device("cuda" if args.device == "cuda" or (args.device == "auto" and torch.cuda.is_available()) else "cpu")
    try:
        checkpoint, model, tokenizer, stoi, vocab = load_assets(Path(args.checkpoint), device)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        parser.error(str(exc))

    def encode_prompt(text: str):
        return tokenizer.encode(text) if tokenizer else encode(text, stoi)

    def decode_output(ids: list[int]):
        return tokenizer.decode(ids) if tokenizer else decode(ids, vocab)

    print("Sarathi local text-generation demo")
    print("Checkpoint step:", checkpoint.get("step", "unknown"))
    print("Note: raw text continuation only; this checkpoint may be untrained or incoherent.")
    if args.prompt is not None:
        prompt_ids = encode_prompt(args.prompt)
        print(decode_output(generate(model, prompt_ids, checkpoint["config"], args.max_new_tokens,
                                     args.temperature, args.top_k, device)))
        return
    while True:
        try:
            prompt = input("\nPrompt (or /exit): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
        if prompt.lower() in {"/exit", "/quit"}:
            break
        if not prompt:
            continue
        try:
            prompt_ids = encode_prompt(prompt)
            generated = generate(model, prompt_ids, checkpoint["config"], args.max_new_tokens,
                                 args.temperature, args.top_k, device)
            print(decode_output(generated))
        except (ValueError, RuntimeError) as exc:
            print("Generation error:", exc)


if __name__ == "__main__":
    main()
