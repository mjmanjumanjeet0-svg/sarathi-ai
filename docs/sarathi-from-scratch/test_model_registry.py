"""Focused tests for the local experimental model registry."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from model_registry import register, load_registry, sha256_file


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        checkpoint = root / "checkpoint.bin"
        checkpoint.write_bytes(b"trusted local test checkpoint")
        record = {
            "schema_version": 1,
            "checkpoint_sha256": sha256_file(checkpoint),
            "step": 7,
            "tokenizer_type": "word",
            "model_config": {"d_model": 64},
            "training": {"batch_size": 2},
            "experiment_metadata": {"created_at_utc": "2026-12-13T00:00:00Z"},
            "training_metrics": {"train_loss": 1.23},
        }
        record_path = root / "experiment.json"
        record_path.write_text(json.dumps(record), encoding="utf-8")
        registry_path = root / "registry.json"

        model_id = register(registry_path, record_path, checkpoint)
        registry = load_registry(registry_path)
        if len(registry["entries"]) != 1:
            raise AssertionError("Registry did not persist the new entry.")
        entry = registry["entries"][0]
        if entry["model_id"] != model_id or entry["status"] != "experimental":
            raise AssertionError("Registry entry identity or default status is incorrect.")
        if entry["checkpoint_sha256"] != sha256_file(checkpoint):
            raise AssertionError("Registry did not preserve the checkpoint fingerprint.")

        try:
            register(registry_path, record_path, checkpoint)
        except ValueError as exc:
            if "already registered" not in str(exc):
                raise
        else:
            raise AssertionError("Registry accepted a duplicate model ID.")

        altered = root / "altered.bin"
        altered.write_bytes(b"not the checkpoint described by the record")
        try:
            register(root / "other-registry.json", record_path, altered)
        except ValueError as exc:
            if "does not match" not in str(exc):
                raise
        else:
            raise AssertionError("Registry accepted a checkpoint with a mismatched hash.")

        malformed = dict(record)
        malformed["step"] = True
        malformed_path = root / "malformed.json"
        malformed_path.write_text(json.dumps(malformed), encoding="utf-8")
        try:
            register(root / "malformed-registry.json", malformed_path, checkpoint)
        except ValueError as exc:
            if "positive integer" not in str(exc):
                raise
        else:
            raise AssertionError("Registry accepted a Boolean step value.")

        corrupted = json.loads(registry_path.read_text(encoding="utf-8"))
        corrupted["entries"][0]["status"] = "production"
        corrupted_path = root / "corrupted-registry.json"
        corrupted_path.write_text(json.dumps(corrupted), encoding="utf-8")
        try:
            load_registry(corrupted_path)
        except ValueError as exc:
            if "must remain experimental" not in str(exc):
                raise
        else:
            raise AssertionError("Registry accepted a manually promoted production entry.")

    print("Model registry tests passed.")


if __name__ == "__main__":
    main()
