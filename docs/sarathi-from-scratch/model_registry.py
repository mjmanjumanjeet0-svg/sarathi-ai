"""Maintain a local, append-only index of Sarathi experiment records.

This is an experiment catalogue, not a model-serving registry. Entries remain
experimental until separate human evaluation and release review are completed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

HEX64 = re.compile(r"^[0-9a-f]{64}$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON root in {path} must be an object.")
    return value


def validate_experiment(record: dict[str, Any], checkpoint: Path) -> None:
    if record.get("schema_version") != 1:
        raise ValueError("Unsupported experiment record schema_version.")
    digest = record.get("checkpoint_sha256")
    if not isinstance(digest, str) or not HEX64.fullmatch(digest.lower()):
        raise ValueError("checkpoint_sha256 must be a 64-character SHA-256 hex digest.")
    if not checkpoint.is_file():
        raise ValueError(f"Checkpoint not found: {checkpoint}")
    actual = sha256_file(checkpoint)
    if actual != digest.lower():
        raise ValueError("Checkpoint SHA-256 does not match the experiment record.")
    step = record.get("step")
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("step must be a positive integer.")
    if record.get("tokenizer_type") not in ("word", "bpe"):
        raise ValueError("tokenizer_type must be word or bpe.")
    for key in ("model_config", "training", "experiment_metadata", "training_metrics"):
        if not isinstance(record.get(key), dict):
            raise ValueError(f"{key} must be an object.")


def load_registry(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema_version": 1, "entries": []}
    registry = read_json(path)
    if registry.get("schema_version") != 1 or not isinstance(registry.get("entries"), list):
        raise ValueError("Registry must have schema_version 1 and an entries array.")
    seen: set[str] = set()
    for entry in registry["entries"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("model_id"), str):
            raise ValueError("Registry contains a malformed entry.")
        model_id = entry["model_id"]
        if not re.fullmatch(r"sarathi-step-[1-9][0-9]*-[0-9a-f]{12}", model_id):
            raise ValueError("Registry contains an invalid model ID.")
        if model_id in seen:
            raise ValueError("Registry contains duplicate model IDs.")
        seen.add(model_id)
        if entry.get("status") != "experimental":
            raise ValueError("Registry entries must remain experimental until a separate release review.")
        step = entry.get("step")
        if isinstance(step, bool) or not isinstance(step, int) or step < 1:
            raise ValueError("Registry entry step must be a positive integer.")
        if entry.get("model_id") != f"sarathi-step-{step}-{str(entry.get('checkpoint_sha256', ''))[:12]}":
            raise ValueError("Registry model ID does not match its step and checkpoint fingerprint.")
        digest = entry.get("checkpoint_sha256")
        if not isinstance(digest, str) or not HEX64.fullmatch(digest):
            raise ValueError("Registry entry has an invalid checkpoint SHA-256.")
        if entry.get("tokenizer_type") not in ("word", "bpe"):
            raise ValueError("Registry entry has an invalid tokenizer type.")
    return registry


def write_atomically(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, temporary_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, path)
    except Exception:
        try:
            os.unlink(temporary_name)
        except FileNotFoundError:
            pass
        raise


def register(registry_path: Path, record_path: Path, checkpoint_path: Path) -> str:
    record = read_json(record_path)
    validate_experiment(record, checkpoint_path)
    registry = load_registry(registry_path)
    model_id = f"sarathi-step-{record['step']}-{record['checkpoint_sha256'][:12]}"
    if any(item["model_id"] == model_id for item in registry["entries"]):
        raise ValueError(f"Model ID is already registered: {model_id}")
    try:
        checkpoint_label = checkpoint_path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        checkpoint_label = checkpoint_path.name
    entry = {
        "model_id": model_id,
        "status": "experimental",
        "registered_at_utc": record.get("experiment_metadata", {}).get("created_at_utc"),
        "step": record["step"],
        "tokenizer_type": record["tokenizer_type"],
        "checkpoint_file": checkpoint_label,
        "checkpoint_sha256": record["checkpoint_sha256"],
        "experiment_record_file": record_path.name,
        "model_config": record["model_config"],
        "training_metrics": record["training_metrics"],
        "limitations": [
            "Experimental local checkpoint; not approved for production serving.",
            "Registry metadata does not establish factuality, safety, or general capability.",
            "Human evaluation and release review are required before promotion.",
        ],
    }
    registry["entries"].append(entry)
    write_atomically(registry_path, registry)
    return model_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("register", help="Register a validated experiment record.")
    add.add_argument("--registry", default="model_registry.json")
    add.add_argument("--record", required=True, help="JSON exported by export_experiment_record.py")
    add.add_argument("--checkpoint", required=True, help="Matching local checkpoint file")
    listing = sub.add_parser("list", help="List locally registered experiments.")
    listing.add_argument("--registry", default="model_registry.json")
    args = parser.parse_args()
    try:
        registry_path = Path(args.registry)
        if args.command == "register":
            model_id = register(registry_path, Path(args.record), Path(args.checkpoint))
            print("Registered experimental model:", model_id)
        else:
            registry = load_registry(registry_path)
            print(json.dumps(registry, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f"Model registry error: {exc}") from exc


if __name__ == "__main__":
    main()
