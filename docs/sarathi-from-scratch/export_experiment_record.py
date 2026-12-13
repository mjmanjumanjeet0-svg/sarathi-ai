"""Export a locally created Sarathi checkpoint as a portable JSON experiment record.

Only load checkpoints created by this project's train.py. PyTorch checkpoints use
pickle-backed serialization and must never be loaded from untrusted sources.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Any

import torch


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_record(checkpoint_path: Path) -> dict[str, Any]:
    # weights_only=False is required for the project's optimizer/RNG checkpoint.
    # This is safe only for a checkpoint produced locally by train.py.
    saved = torch.load(checkpoint_path, map_location="cpu", weights_only=False)
    if not isinstance(saved, dict):
        raise ValueError("Checkpoint root must be an object.")
    metadata = saved.get("experiment_metadata")
    training = saved.get("training")
    metrics = saved.get("training_metrics")
    config = saved.get("config")
    if not all(isinstance(value, dict) for value in (metadata, training, metrics, config)):
        raise ValueError("Checkpoint is missing experiment metadata, training, metrics, or config.")
    required_metadata = (
        "created_at_utc", "python_version", "pytorch_version", "device",
        "parameter_count", "training_data_sha256",
    )
    missing = [key for key in required_metadata if metadata.get(key) in (None, "")]
    if missing:
        raise ValueError("Checkpoint metadata is incomplete: " + ", ".join(missing))
    step = saved.get("step")
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("Checkpoint step must be a positive integer.")
    parameter_count = metadata.get("parameter_count")
    if isinstance(parameter_count, bool) or not isinstance(parameter_count, int) or parameter_count < 1:
        raise ValueError("Checkpoint parameter_count must be a positive integer.")
    data_hash = metadata.get("training_data_sha256")
    if (not isinstance(data_hash, str) or len(data_hash) != 64
            or any(char not in "0123456789abcdef" for char in data_hash.lower())):
        raise ValueError("Checkpoint training_data_sha256 must be a 64-character SHA-256 hex digest.")
    for key in ("created_at_utc", "python_version", "pytorch_version", "device"):
        if not isinstance(metadata.get(key), str) or not metadata[key].strip():
            raise ValueError(f"Checkpoint metadata field {key} must be a non-empty string.")
    return {
        "schema_version": 1,
        "checkpoint_file_label": checkpoint_path.name,
        "checkpoint_sha256": sha256_file(checkpoint_path),
        "step": saved["step"],
        "tokenizer_type": saved.get("tokenizer_type", "word"),
        "model_config": config,
        "training": training,
        "experiment_metadata": metadata,
        "training_metrics": metrics,
        "limitations": [
            "This record describes one local experiment; it does not prove model quality.",
            "Training loss may be a final sampled mini-batch, not a full-corpus average.",
            "A successful run does not establish factual accuracy, language fluency, or safety.",
        ],
    }


def write_json_atomically(record: dict[str, Any], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(record, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, temporary_name = tempfile.mkstemp(prefix=output_path.name + ".", dir=output_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, output_path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint", required=True, help="Local checkpoint created by train.py")
    parser.add_argument("--output", required=True, help="JSON file to create or replace")
    args = parser.parse_args()
    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.is_file():
        parser.error(f"Checkpoint not found: {checkpoint_path}")
    try:
        record = build_record(checkpoint_path)
        write_json_atomically(record, Path(args.output))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Cannot export experiment record: {exc}") from exc
    print("Experiment record exported:", Path(args.output).resolve())
    print("Checkpoint SHA-256:", record["checkpoint_sha256"])


if __name__ == "__main__":
    main()
