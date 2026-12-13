"""Append and verify a local, tamper-evident index of Sarathi experiments.

This stores metadata and hashes only; it does not archive model weights or prove
that data permissions, evaluation labels, or reported metrics are truthful.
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


def read_object(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON file {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"JSON root in {path} must be an object.")
    return value


def validate_record(record: dict[str, Any]) -> None:
    if record.get("schema_version") != 1:
        raise ValueError("Experiment record schema_version must be 1.")
    for field in ("checkpoint_sha256",):
        value = record.get(field)
        if not isinstance(value, str) or not HEX64.fullmatch(value.lower()):
            raise ValueError(f"{field} must be a 64-character SHA-256 digest.")
    step = record.get("step")
    if isinstance(step, bool) or not isinstance(step, int) or step < 1:
        raise ValueError("step must be a positive integer.")
    if record.get("tokenizer_type") not in ("word", "bpe"):
        raise ValueError("tokenizer_type must be word or bpe.")
    for field in ("model_config", "training", "experiment_metadata", "training_metrics"):
        if not isinstance(record.get(field), dict):
            raise ValueError(f"{field} must be an object.")
    data_hash = record["experiment_metadata"].get("training_data_sha256")
    if not isinstance(data_hash, str) or not HEX64.fullmatch(data_hash.lower()):
        raise ValueError("training_data_sha256 must be a 64-character SHA-256 digest.")


def load_history(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema_version": 1, "entries": []}
    history = read_object(path)
    if history.get("schema_version") != 1 or not isinstance(history.get("entries"), list):
        raise ValueError("History must have schema_version 1 and an entries array.")
    seen: set[str] = set()
    for entry in history["entries"]:
        if not isinstance(entry, dict):
            raise ValueError("History contains a malformed entry.")
        experiment_id = entry.get("experiment_id")
        if not isinstance(experiment_id, str) or not re.fullmatch(r"sarathi-exp-[1-9][0-9]*-[0-9a-f]{12}", experiment_id):
            raise ValueError("History contains an invalid experiment ID.")
        if experiment_id in seen:
            raise ValueError("History contains duplicate experiment IDs.")
        seen.add(experiment_id)
        for field in ("checkpoint_sha256", "experiment_record_sha256", "training_data_sha256"):
            digest = entry.get(field)
            if not isinstance(digest, str) or not HEX64.fullmatch(digest):
                raise ValueError(f"History entry has an invalid {field}.")
        evaluation_hash = entry.get("evaluation_report_sha256")
        if evaluation_hash is not None and (
            not isinstance(evaluation_hash, str) or not HEX64.fullmatch(evaluation_hash)
        ):
            raise ValueError("History entry has an invalid evaluation_report_sha256.")
        if entry.get("status") != "experimental":
            raise ValueError("History entries must remain experimental.")
        step = entry.get("step")
        if isinstance(step, bool) or not isinstance(step, int) or step < 1:
            raise ValueError("History entry step must be a positive integer.")
        if experiment_id != f"sarathi-exp-{step}-{entry['checkpoint_sha256'][:12]}":
            raise ValueError("Experiment ID does not match step and checkpoint hash.")
    return history


def write_atomically(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    fd, temp_name = tempfile.mkstemp(prefix=path.name + ".", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_name, path)
    except Exception:
        try:
            os.unlink(temp_name)
        except FileNotFoundError:
            pass
        raise


def append_experiment(history_path: Path, record_path: Path, evaluation_path: Path | None = None) -> str:
    record = read_object(record_path)
    validate_record(record)
    evaluation_hash = None
    evaluation_label = None
    if evaluation_path is not None:
        if not evaluation_path.is_file():
            raise ValueError(f"Evaluation report not found: {evaluation_path}")
        evaluation = read_object(evaluation_path)
        if not isinstance(evaluation.get("overall"), dict) and not isinstance(evaluation.get("metrics"), dict):
            raise ValueError("Evaluation report must contain an overall or metrics object.")
        evaluation_hash = sha256_file(evaluation_path)
        evaluation_label = evaluation_path.name

    history = load_history(history_path)
    checkpoint_hash = record["checkpoint_sha256"].lower()
    step = record["step"]
    experiment_id = f"sarathi-exp-{step}-{checkpoint_hash[:12]}"
    if any(item["experiment_id"] == experiment_id for item in history["entries"]):
        raise ValueError(f"Experiment already exists in history: {experiment_id}")

    metadata = record["experiment_metadata"]
    entry = {
        "experiment_id": experiment_id,
        "status": "experimental",
        "recorded_at_utc": metadata.get("created_at_utc"),
        "step": step,
        "tokenizer_type": record["tokenizer_type"],
        "checkpoint_file_label": record.get("checkpoint_file_label"),
        "checkpoint_sha256": checkpoint_hash,
        "experiment_record_file": record_path.name,
        "experiment_record_sha256": sha256_file(record_path),
        "training_data_sha256": metadata["training_data_sha256"].lower(),
        "model_config": record["model_config"],
        "training": record["training"],
        "training_metrics": record["training_metrics"],
        "evaluation_report_file": evaluation_label,
        "evaluation_report_sha256": evaluation_hash,
        "limitations": [
            "This is an index of supplied experiment metadata, not an archive of checkpoint weights.",
            "Hashes detect byte changes; they do not prove source rights, data quality, or metric truth.",
            "All entries remain experimental and are not approved for production use.",
        ],
    }
    history["entries"].append(entry)
    write_atomically(history_path, history)
    return experiment_id


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    add = sub.add_parser("append", help="Append an exported experiment record.")
    add.add_argument("--history", default="experiment_history.json")
    add.add_argument("--record", required=True)
    add.add_argument("--evaluation-report")
    listing = sub.add_parser("list", help="List indexed experiments.")
    listing.add_argument("--history", default="experiment_history.json")
    verify = sub.add_parser("verify", help="Validate history structure and stored hashes.")
    verify.add_argument("--history", default="experiment_history.json")
    args = parser.parse_args()
    try:
        history_path = Path(args.history)
        if args.command == "append":
            experiment_id = append_experiment(
                history_path, Path(args.record),
                Path(args.evaluation_report) if args.evaluation_report else None,
            )
            print("Experiment recorded:", experiment_id)
        else:
            history = load_history(history_path)
            if args.command == "verify":
                for entry in history["entries"]:
                    record_path = history_path.parent / entry["experiment_record_file"]
                    if not record_path.is_file():
                        raise ValueError("Experiment record file is missing: " + entry["experiment_id"])
                    if sha256_file(record_path) != entry["experiment_record_sha256"]:
                        raise ValueError("Experiment record hash mismatch: " + entry["experiment_id"])
                    eval_label = entry.get("evaluation_report_file")
                    expected_eval_hash = entry.get("evaluation_report_sha256")
                    if eval_label and expected_eval_hash:
                        eval_path = history_path.parent / eval_label
                        if not eval_path.is_file():
                            raise ValueError("Evaluation report file is missing: " + entry["experiment_id"])
                        if sha256_file(eval_path) != expected_eval_hash:
                            raise ValueError("Evaluation report hash mismatch: " + entry["experiment_id"])
                print("Experiment history structure and available file hashes verified.")
            print(json.dumps(history, ensure_ascii=False, indent=2))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        raise SystemExit(f"Experiment history error: {exc}") from exc


if __name__ == "__main__":
    main()
