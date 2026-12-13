"""Focused tests for the local experiment history index."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from experiment_history import append_experiment, load_history


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def make_record() -> dict:
    return {
        "schema_version": 1,
        "checkpoint_file_label": "tiny.pt",
        "checkpoint_sha256": digest("checkpoint bytes"),
        "step": 12,
        "tokenizer_type": "word",
        "model_config": {"d_model": 64},
        "training": {"learning_rate": 0.001},
        "experiment_metadata": {
            "created_at_utc": "2026-12-13T00:00:00Z",
            "training_data_sha256": digest("training corpus"),
        },
        "training_metrics": {"final_loss": 1.23},
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-history-test-") as temp:
        root = Path(temp)
        record_path = root / "record.json"
        record_path.write_text(json.dumps(make_record()), encoding="utf-8")
        evaluation_path = root / "evaluation.json"
        evaluation_path.write_text(json.dumps({"overall": {"correctness_score": 1.5}}), encoding="utf-8")
        history_path = root / "history.json"

        experiment_id = append_experiment(history_path, record_path, evaluation_path)
        if not experiment_id.startswith("sarathi-exp-12-"):
            raise AssertionError("Unexpected experiment ID.")
        history = load_history(history_path)
        if len(history["entries"]) != 1:
            raise AssertionError("History did not append exactly one entry.")
        verified = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("experiment_history.py")),
             "verify", "--history", str(history_path)],
            text=True, capture_output=True,
        )
        if verified.returncode != 0 or "verified" not in verified.stdout:
            raise AssertionError("Valid experiment history did not verify.")
        entry = history["entries"][0]
        if entry["evaluation_report_sha256"] != digest(evaluation_path.read_text(encoding="utf-8")):
            raise AssertionError("Evaluation report fingerprint was not recorded.")
        if entry["training_data_sha256"] != digest("training corpus"):
            raise AssertionError("Training data fingerprint was not recorded.")
        try:
            append_experiment(history_path, record_path, evaluation_path)
        except ValueError as exc:
            if "already exists" not in str(exc):
                raise
        else:
            raise AssertionError("Duplicate experiment must be rejected.")

        evaluation_path.write_text(json.dumps({"overall": {"correctness_score": 2}}), encoding="utf-8")
        tampered = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("experiment_history.py")),
             "verify", "--history", str(history_path)],
            text=True, capture_output=True,
        )
        if tampered.returncode == 0 or "Evaluation report hash mismatch" not in tampered.stderr:
            raise AssertionError("History verification did not detect a changed evaluation report.")
        verify_entry = load_history(history_path)["entries"][0]
        if verify_entry["evaluation_report_sha256"] == digest(evaluation_path.read_text(encoding="utf-8")):
            raise AssertionError("Test fixture failed to change evaluation report bytes.")

        bad_record = make_record()
        bad_record["experiment_metadata"]["training_data_sha256"] = "not-a-hash"
        bad_path = root / "bad.json"
        bad_path.write_text(json.dumps(bad_record), encoding="utf-8")
        try:
            append_experiment(root / "bad_history.json", bad_path)
        except ValueError as exc:
            if "training_data_sha256" not in str(exc):
                raise
        else:
            raise AssertionError("Malformed training data fingerprint must be rejected.")

    print("Sarathi experiment-history tests passed.")


if __name__ == "__main__":
    main()
