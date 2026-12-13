"""Reproducible training engine for the SarathiTinyGPT research baseline.

Use only datasets you have permission to use. The validation file is never used
for vocabulary fitting or gradient updates. This is a small research model, not
a production assistant or a claim of frontier-model capability.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import platform
import random
import tempfile
import time
import unicodedata
from pathlib import Path
from typing import Any

import torch
import torch.nn.functional as F

from model import SarathiTinyGPT
from tokenizer import UNK_TOKEN, build_vocab, encode
from subword_tokenizer import BPETokenizer, train_bpe
from audit_dataset_provenance import audit_manifest, load_manifest as load_provenance_entries
from validate_test_contamination_review import (load_register, validate_register, load_candidate_inventory, validate_inventory_coverage)


def verify_training_inputs(manifest_path: Path, train_path: Path, validation_path: Path,
                           train_dataset_id: str, validation_dataset_id: str) -> dict[str, Any]:
    """Fail closed unless both exact files are approved in the provenance manifest."""
    report = audit_manifest(manifest_path)
    entries = load_provenance_entries(manifest_path)
    by_id = {entry["dataset_id"]: entry for entry in entries}
    for dataset_id, expected_path in (
        (train_dataset_id, train_path), (validation_dataset_id, validation_path)
    ):
        entry = by_id.get(dataset_id)
        if entry is None:
            raise ValueError(f"Dataset ID is absent from provenance manifest: {dataset_id}")
        manifest_file = (manifest_path.resolve().parent / entry["file"]).resolve()
        if manifest_file != expected_path.resolve():
            raise ValueError(f"Dataset ID {dataset_id} does not point to the supplied dataset file.")
        audited = next(item for item in report["datasets"] if item["dataset_id"] == dataset_id)
        if not audited["eligible_for_training"]:
            raise ValueError(f"Dataset ID {dataset_id} is blocked by provenance audit: {audited['reason']}")
    if train_dataset_id == validation_dataset_id:
        raise ValueError("Training and validation must use distinct approved dataset IDs.")
    expected_hashes = {
        train_dataset_id: by_id[train_dataset_id]["sha256"],
        validation_dataset_id: by_id[validation_dataset_id]["sha256"],
    }
    return {
        "manifest": manifest_path.name,
        "train_dataset_id": train_dataset_id,
        "validation_dataset_id": validation_dataset_id,
        "eligible_dataset_count": report["eligible_count"],
        "expected_sha256": expected_hashes,
    }



def validate_checkpoint_output_path(output_path: Path, protected_paths: list[Path]) -> Path:
    """Prevent checkpoints from replacing source datasets or provenance records."""
    destination = output_path.resolve()
    protected = {path.resolve() for path in protected_paths}
    if destination in protected:
        raise ValueError(
            "Checkpoint output must not overwrite the training file, validation file, "
            "provenance manifest, contamination review register, or candidate inventory."
        )
    return destination


def set_seed(seed: int, deterministic: bool = True) -> None:
    random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    if deterministic:
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
        if hasattr(torch, "use_deterministic_algorithms"):
            torch.use_deterministic_algorithms(True, warn_only=True)


def verify_train_validation_separation(train_text: str, validation_text: str) -> dict[str, int]:
    """Fail closed on exact or NFC/whitespace-normalized line leakage."""
    def normalized_lines(value: str) -> set[str]:
        return {
            " ".join(unicodedata.normalize("NFC", line).split())
            for line in value.splitlines() if line.strip()
        }

    train_lines = normalized_lines(train_text)
    validation_lines = normalized_lines(validation_text)
    overlap = train_lines & validation_lines
    if overlap:
        raise ValueError(
            "Training/validation split leakage detected: "
            f"{len(overlap)} exact or normalized lines overlap. Rebuild the splits."
        )
    return {
        "train_unique_normalized_lines": len(train_lines),
        "validation_unique_normalized_lines": len(validation_lines),
        "overlap_lines": 0,
    }


def read_text(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Cannot read UTF-8 dataset file {path}: {exc}") from exc
    if not text.strip():
        raise ValueError(f"Dataset file is empty: {path}")
    return text


def read_text_with_hash(path: Path) -> tuple[str, str]:
    """Read and hash the same byte snapshot used for training."""
    try:
        raw = path.read_bytes()
        text = raw.decode("utf-8")
    except (OSError, UnicodeError) as exc:
        raise ValueError(f"Cannot read UTF-8 dataset file {path}: {exc}") from exc
    if not text.strip():
        raise ValueError(f"Dataset file is empty: {path}")
    return text, hashlib.sha256(raw).hexdigest()


def make_tokenizer(train_text: str, tokenizer_type: str, min_frequency: int, bpe_merges: int):
    if tokenizer_type == "bpe":
        merges, vocab = train_bpe(train_text, num_merges=bpe_merges)
        tokenizer = BPETokenizer(merges, vocab)
        return tokenizer, vocab, {"merges": merges, "vocab": vocab}
    vocab = build_vocab(train_text, min_frequency=min_frequency)
    stoi = {token: index for index, token in enumerate(vocab)}
    return None, vocab, {"stoi": stoi}


def encode_text(text: str, tokenizer, tokenizer_data: dict[str, Any]) -> list[int]:
    if tokenizer is not None:
        return tokenizer.encode(text)
    return encode(text, tokenizer_data["stoi"])


def make_batch(data: torch.Tensor, batch_size: int, seq_len: int, device: torch.device):
    if data.numel() < seq_len + 1:
        raise ValueError(f"Encoded dataset needs at least {seq_len + 1} tokens; got {data.numel()}")
    starts = torch.randint(0, data.numel() - seq_len, (batch_size,))
    offsets = torch.arange(seq_len)
    x = data[starts[:, None] + offsets[None, :]]
    y = data[starts[:, None] + offsets[None, :] + 1]
    return x.to(device), y.to(device)


@torch.no_grad()
def estimate_loss(model, train_data, validation_data, batch_size, seq_len, eval_batches, device):
    model.eval()
    result = {}
    for name, data in (("train", train_data), ("validation", validation_data)):
        losses = []
        for _ in range(eval_batches):
            x, y = make_batch(data, batch_size, seq_len, device)
            logits = model(x)
            loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
            losses.append(float(loss.item()))
        result[name] = sum(losses) / len(losses)
    model.train()
    return result


def atomic_save(payload: dict[str, Any], destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        prefix=destination.name + ".", suffix=".tmp",
        dir=destination.parent, delete=False,
    )
    temporary = Path(handle.name)
    handle.close()
    try:
        torch.save(payload, temporary)
        os.replace(temporary, destination)
    finally:
        temporary.unlink(missing_ok=True)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", required=True, help="UTF-8 training text file")
    parser.add_argument("--validation", required=True, help="Separate UTF-8 validation text file")
    parser.add_argument("--provenance-manifest", required=True, help="Human-reviewed dataset provenance JSON")
    parser.add_argument("--contamination-review-register", required=True, help="Completed independent human semantic/translation contamination review JSON")
    parser.add_argument("--contamination-candidate-inventory", required=True, help="Complete declared candidate-pair inventory JSON")
    parser.add_argument("--train-dataset-id", required=True, help="Approved manifest ID for the training file")
    parser.add_argument("--validation-dataset-id", required=True, help="Approved manifest ID for the validation file")
    parser.add_argument("--output", default="sarathi-tiny-checkpoint.pt")
    parser.add_argument("--tokenizer", choices=("word", "bpe"), default="word")
    parser.add_argument("--min-frequency", type=int, default=1)
    parser.add_argument("--bpe-merges", type=int, default=500)
    parser.add_argument("--max-steps", type=int, default=1000)
    parser.add_argument("--eval-interval", type=int, default=100)
    parser.add_argument("--eval-batches", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--seq-len", type=int, default=128)
    parser.add_argument("--learning-rate", type=float, default=3e-4)
    parser.add_argument("--weight-decay", type=float, default=0.1)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--n-embd", type=int, default=128)
    parser.add_argument("--n-head", type=int, default=4)
    parser.add_argument("--n-layer", type=int, default=4)
    parser.add_argument("--dropout", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--resume", default=None, help="Resume from a trusted checkpoint created by this script")
    parser.add_argument("--log-interval", type=int, default=10)
    return parser


def validate_args(args, parser) -> None:
    for name in ("max_steps", "eval_interval", "eval_batches", "batch_size", "seq_len", "log_interval"):
        if getattr(args, name) < 1:
            parser.error(f"--{name.replace('_', '-')} must be at least 1")
    if args.min_frequency < 1 or args.bpe_merges < 0:
        parser.error("--min-frequency must be positive and --bpe-merges cannot be negative")
    if args.learning_rate <= 0 or args.grad_clip <= 0 or args.weight_decay < 0:
        parser.error("learning rate and grad clip must be positive; weight decay cannot be negative")
    if args.n_embd < 1 or args.n_head < 1 or args.n_layer < 1 or args.n_embd % args.n_head:
        parser.error("model dimensions must be positive and n-embd must be divisible by n-head")
    if not 0 <= args.dropout < 1:
        parser.error("--dropout must be in [0, 1)")


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    validate_args(args, parser)
    set_seed(args.seed)

    train_path, validation_path = Path(args.train).resolve(), Path(args.validation).resolve()
    try:
        inventory = load_candidate_inventory(Path(args.contamination_candidate_inventory))
        review_register = load_register(Path(args.contamination_review_register))
        expected_review_ids = {item["review_id"] for item in inventory["candidate_pairs"]}
        contamination_report = validate_register(review_register, expected_review_ids)
        inventory_coverage = validate_inventory_coverage(inventory, review_register)
    except (ValueError, OSError, UnicodeError, json.JSONDecodeError) as exc:
        parser.error(f"Semantic/translation review gate blocked training: {exc}")
    if (contamination_report["status"] != "review_complete_no_confirmed_overlap"
            or inventory_coverage["status"] != "coverage_matches_inventory"):
        parser.error("Semantic/translation review gate blocked training: candidate inventory coverage is incomplete or review records are unresolved.")
    provenance_path = Path(args.provenance_manifest).resolve()
    try:
        output_path = validate_checkpoint_output_path(
            Path(args.output), [train_path, validation_path, provenance_path,
                                Path(args.contamination_review_register),
                                Path(args.contamination_candidate_inventory)]
        )
    except ValueError as exc:
        parser.error(str(exc))
    try:
        provenance_summary = verify_training_inputs(
            provenance_path, train_path, validation_path,
            args.train_dataset_id, args.validation_dataset_id,
        )
    except ValueError as exc:
        parser.error(f"Provenance gate blocked training: {exc}")
    if train_path.resolve() == validation_path.resolve():
        parser.error("training and validation files must be different files")
    train_text, train_loaded_hash = read_text_with_hash(train_path)
    validation_text, validation_loaded_hash = read_text_with_hash(validation_path)
    expected_hashes = provenance_summary["expected_sha256"]
    if (train_loaded_hash != expected_hashes[args.train_dataset_id]
            or validation_loaded_hash != expected_hashes[args.validation_dataset_id]):
        parser.error(
            "Dataset file changed after provenance validation; the loaded training "
            "snapshot does not match the approved manifest hashes."
        )
    try:
        split_integrity = verify_train_validation_separation(train_text, validation_text)
    except ValueError as exc:
        parser.error(str(exc))
    data_hashes = {
        "train_sha256": train_loaded_hash,
        "validation_sha256": validation_loaded_hash,
    }

    device = torch.device(
        "cuda" if args.device == "auto" and torch.cuda.is_available()
        else "cpu" if args.device == "auto" else args.device
    )
    if device.type == "cuda" and not torch.cuda.is_available():
        parser.error("--device cuda was requested but CUDA is unavailable")
    runtime_environment = {
        "python_version": platform.python_version(),
        "torch_version": str(torch.__version__),
        "device": str(device),
        "cuda_version": torch.version.cuda,
        "device_name": torch.cuda.get_device_name(device) if device.type == "cuda" else platform.processor() or "CPU",
    }

    tokenizer, vocab, tokenizer_data = make_tokenizer(
        train_text, args.tokenizer, args.min_frequency, args.bpe_merges
    )
    train_ids = encode_text(train_text, tokenizer, tokenizer_data)
    validation_ids = encode_text(validation_text, tokenizer, tokenizer_data)
    if len(vocab) < 2:
        parser.error("training vocabulary must contain at least two tokens including <unk>")
    if max(train_ids + validation_ids, default=0) >= len(vocab):
        parser.error("encoded token ID exceeds vocabulary size")

    train_data = torch.tensor(train_ids, dtype=torch.long)
    validation_data = torch.tensor(validation_ids, dtype=torch.long)
    for name, data in (("training", train_data), ("validation", validation_data)):
        if data.numel() < args.seq_len + 1:
            parser.error(f"{name} data needs at least seq-len + 1 ({args.seq_len + 1}) encoded tokens")

    config = {
        "vocab_size": len(vocab),
        "max_seq_len": args.seq_len,
        "n_embd": args.n_embd,
        "n_head": args.n_head,
        "n_layer": args.n_layer,
        "dropout": args.dropout,
    }
    model = SarathiTinyGPT(**config).to(device)
    optimizer = torch.optim.AdamW(
        model.parameters(), lr=args.learning_rate, weight_decay=args.weight_decay
    )
    resume_settings = {
        "seed": args.seed,
        "learning_rate": args.learning_rate,
        "weight_decay": args.weight_decay,
        "grad_clip": args.grad_clip,
        "batch_size": args.batch_size,
        "seq_len": args.seq_len,
        # Evaluation samples consume the same RNG stream as training batches.
        # Lock their cadence/count so a resumed run preserves data-order behavior.
        "eval_interval": args.eval_interval,
        "eval_batches": args.eval_batches,
        "device": str(device),
        "tokenizer": args.tokenizer,
        "min_frequency": args.min_frequency,
        "bpe_merges": args.bpe_merges,
    }
    start_step = 0
    history = []

    if args.resume:
        # Restrict deserialization to tensors and primitive checkpoint data.
        checkpoint = torch.load(args.resume, map_location=device, weights_only=True)
        if checkpoint.get("config") != config:
            parser.error("resume checkpoint model config does not match current arguments")
        previous_hashes = checkpoint.get("training", {}).get("data_hashes")
        if previous_hashes != data_hashes:
            parser.error("resume checkpoint data hashes do not match the current train/validation files")
        if checkpoint.get("vocab") != vocab or checkpoint.get("tokenizer_type") != args.tokenizer:
            parser.error("resume checkpoint tokenizer/vocabulary does not match current training data")
        if checkpoint.get("tokenizer_data") != (
            {"merges": tokenizer_data["merges"], "vocab": tokenizer_data["vocab"]}
            if args.tokenizer == "bpe" else None
        ):
            parser.error("resume checkpoint tokenizer metadata does not match")
        if checkpoint.get("training", {}).get("resume_settings") != resume_settings:
            parser.error("resume checkpoint training settings do not match; keep optimizer, seed, batch, sequence, and tokenizer settings identical")
        model.load_state_dict(checkpoint["model_state"])
        optimizer.load_state_dict(checkpoint["optimizer_state"])
        start_step = int(checkpoint.get("step", 0))
        history = checkpoint.get("history", [])
        if "torch_rng_state" in checkpoint:
            torch.set_rng_state(checkpoint["torch_rng_state"].cpu())
        if torch.cuda.is_available() and checkpoint.get("cuda_rng_state"):
            torch.cuda.set_rng_state_all(checkpoint["cuda_rng_state"])

    if args.max_steps <= start_step:
        parser.error(f"--max-steps ({args.max_steps}) must exceed resume step ({start_step})")

    tokenizer_metadata = (
        {"merges": tokenizer_data["merges"], "vocab": tokenizer_data["vocab"]}
        if args.tokenizer == "bpe" else None
    )
    started = time.time()
    for step in range(start_step + 1, args.max_steps + 1):
        model.train()
        x, y = make_batch(train_data, args.batch_size, args.seq_len, device)
        logits = model(x)
        loss = F.cross_entropy(logits.reshape(-1, logits.size(-1)), y.reshape(-1))
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), args.grad_clip)
        optimizer.step()

        if step == 1 or step % args.eval_interval == 0 or step == args.max_steps:
            metrics = estimate_loss(
                model, train_data, validation_data, args.batch_size,
                args.seq_len, args.eval_batches, device,
            )
            record = {"step": step, **metrics, "elapsed_seconds": round(time.time() - started, 3)}
            history.append(record)
            print(json.dumps(record, ensure_ascii=False), flush=True)

        if step % args.log_interval == 0 or step == args.max_steps:
            payload = {
                "schema_version": 1,
                "model_name": "SarathiTinyGPT",
                "config": config,
                "vocab": vocab,
                "tokenizer_type": args.tokenizer,
                "tokenizer_data": tokenizer_metadata,
                "model_state": model.state_dict(),
                "optimizer_state": optimizer.state_dict(),
                "step": step,
                "history": history,
                "training": {
                    "seed": args.seed,
                    "resume_settings": resume_settings,
                    "train_file": train_path.name,
                    "validation_file": validation_path.name,
                    "train_tokens": len(train_ids),
                    "validation_tokens": len(validation_ids),
                    "data_hashes": data_hashes,
                    "provenance": provenance_summary,
                    "split_integrity": split_integrity,
                    "device": str(device),
                    "runtime_environment": runtime_environment,
                    "learning_rate": args.learning_rate,
                    "grad_clip": args.grad_clip,
                    "elapsed_seconds": round(time.time() - started, 3),
                },
                "torch_rng_state": torch.get_rng_state(),
                "cuda_rng_state": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else None,
            }
            atomic_save(payload, output_path)

    final = history[-1] if history else {}
    summary = {
        "status": "training_completed",
        "checkpoint": str(output_path),
        "step": args.max_steps,
        "device": str(device),
        "parameter_count": model.parameter_count(),
        "final_metrics": final,
        "limitations": [
            "Small research baseline only; not a production conversational assistant.",
            "Validation loss is not proof of factuality, reasoning, or safety.",
            "Use properly licensed data and keep a separate untouched test set.",
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
