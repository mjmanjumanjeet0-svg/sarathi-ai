"""Compare two trusted local Sarathi checkpoints on the same held-out text.

Metrics are diagnostic only. Losses from different tokenizers/vocabularies are not
directly comparable, and this benchmark does not measure factuality or reasoning.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import torch
import torch.nn.functional as F

from model import SarathiTinyGPT
from tokenizer import encode
from subword_tokenizer import BPETokenizer


def load_checkpoint(path: Path):
    # Restrict deserialization to tensors and primitive checkpoint data.
    # Only benchmark checkpoints produced by this project or another trusted source.
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    if not isinstance(checkpoint, dict) or not isinstance(checkpoint.get("config"), dict):
        raise ValueError(f"Invalid trusted checkpoint structure: {path}")
    vocab = checkpoint.get("vocab")
    if (
        not isinstance(vocab, list)
        or not vocab
        or vocab[0] != "<unk>"
        or any(not isinstance(token, str) or not token for token in vocab)
        or len(set(vocab)) != len(vocab)
    ):
        raise ValueError(f"Checkpoint vocabulary must contain unique non-empty strings with <unk> at ID 0: {path}")
    if not isinstance(checkpoint.get("model_state"), dict):
        raise ValueError(f"Checkpoint model_state must be a state dictionary: {path}")
    tokenizer = None
    if checkpoint.get("tokenizer_type", "word") == "bpe":
        data = checkpoint.get("tokenizer_data")
        if not isinstance(data, dict):
            raise ValueError(f"BPE tokenizer data missing: {path}")
        tokenizer = BPETokenizer(data["merges"], data["vocab"])
        if tokenizer.vocab != vocab:
            raise ValueError(f"BPE vocabulary mismatch: {path}")
    elif checkpoint.get("tokenizer_type", "word") != "word":
        raise ValueError(f"Unknown tokenizer type: {path}")
    stoi = None if tokenizer else {token: i for i, token in enumerate(vocab)}
    return checkpoint, tokenizer, stoi


def benchmark(path: Path, text: str, device: torch.device, repeats: int):
    checkpoint, tokenizer, stoi = load_checkpoint(path)
    ids = tokenizer.encode(text) if tokenizer else encode(text, stoi)
    config = checkpoint["config"]
    seq_len = int(config["max_seq_len"])
    if len(ids) < seq_len + 1:
        raise ValueError(f"{path}: held-out text needs at least {seq_len + 1} tokens; got {len(ids)}")
    vocab_size = len(checkpoint["vocab"])
    model = SarathiTinyGPT(**config).to(device)
    model.load_state_dict(checkpoint["model_state"])
    model.eval()
    encoded = torch.tensor(ids, dtype=torch.long)
    windows = []
    with torch.inference_mode():
        for start in range(0, encoded.numel() - seq_len, seq_len):
            x = encoded[start:start + seq_len].unsqueeze(0).to(device)
            y = encoded[start + 1:start + seq_len + 1].unsqueeze(0).to(device)
            windows.append((x, y))
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)
        loss_sum = 0.0
        start_time = time.perf_counter()
        token_total = 0
        for _ in range(repeats):
            for x, y in windows:
                logits = model(x)
                loss_sum += F.cross_entropy(
                    logits.reshape(-1, vocab_size), y.reshape(-1), reduction="sum"
                ).item()
                token_total += y.numel()
        if device.type == "cuda":
            torch.cuda.synchronize(device)
        elapsed = time.perf_counter() - start_time
        peak_memory = torch.cuda.max_memory_allocated(device) if device.type == "cuda" else None
    params = sum(parameter.numel() for parameter in model.parameters())
    mean_loss = loss_sum / token_total
    unknown_count = sum(token_id == 0 for token_id in ids)
    return {
        "checkpoint": path.name,
        "checkpoint_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "evaluation_text_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "step": checkpoint.get("step"),
        "tokenizer": checkpoint.get("tokenizer_type", "word"),
        "parameter_count": params,
        "vocabulary_size": vocab_size,
        "held_out_tokens": len(ids),
        "unknown_token_count": unknown_count,
        "unknown_token_rate": unknown_count / len(ids),
        "evaluation_windows_per_pass": len(windows),
        "scored_target_tokens_per_pass": sum(y.numel() for _, y in windows),
        "total_scored_target_tokens": token_total,
        "mean_next_token_loss": mean_loss,
        "perplexity": math.exp(mean_loss) if mean_loss < 709 else None,
        "benchmark_repeats": repeats,
        "elapsed_seconds": elapsed,
        "evaluated_tokens_per_second": token_total / elapsed if elapsed else None,
        "peak_cuda_allocated_bytes": peak_memory,
    }


def validate_report_output_path(output_path: Path, data_path: Path,
                                checkpoint_paths: list[Path]) -> Path:
    """Prevent a benchmark report from overwriting its inputs, including hardlinks."""
    destination = output_path.resolve()
    protected = [data_path.resolve(), *(path.resolve() for path in checkpoint_paths)]
    for source in protected:
        same_file = destination == source
        if not same_file and destination.exists() and source.exists():
            try:
                same_file = destination.samefile(source)
            except OSError:
                same_file = False
        if same_file:
            raise ValueError("Benchmark report output must differ from all input files.")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint-a", required=True)
    parser.add_argument("--checkpoint-b", required=True)
    parser.add_argument("--data", required=True, help="Same held-out UTF-8 text for both models")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--output", default=None, help="Optional JSON report path")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    data_path = Path(args.data)
    checkpoint_paths = [Path(args.checkpoint_a), Path(args.checkpoint_b)]
    if args.output:
        try:
            output_path = validate_report_output_path(Path(args.output), data_path, checkpoint_paths)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    text = data_path.read_text(encoding="utf-8")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    results = [
        benchmark(checkpoint_paths[0], text, device, args.repeats),
        benchmark(checkpoint_paths[1], text, device, args.repeats),
    ]
    report = {
        "schema_version": 1,
        "device": str(device),
        "same_held_out_file": Path(args.data).name,
        "tokenizer_warning": "Loss and token throughput are not directly comparable across different tokenizers or vocabularies.",
        "limitations": [
            "A single held-out text file is not a measure of general language ability.",
            "Next-token loss does not establish factuality, reasoning, safety, or instruction following.",
            "Timing depends on hardware, software versions, and system load.",
        ],
        "models": results,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
