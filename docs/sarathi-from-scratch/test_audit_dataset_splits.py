"""Tests for source-separated dataset manifest auditing."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def record(source_id: str, split: str, digest: str) -> dict[str, str]:
    return {
        "source_id": source_id,
        "source_name": f"Reviewed source {source_id}",
        "source_url_or_location": f"project fixture {source_id}",
        "license_or_permission": "Original project-authored fixture; approved for testing",
        "review_status": "approved",
        "reviewer": "Sarathi test reviewer",
        "split": split,
        "content_sha256": digest,
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-split-audit-") as temp:
        root = Path(temp)
        paths = {name: root / f"{name}.jsonl" for name in ("training", "validation", "evaluation")}
        rows = {
            "training": [record("train-1", "training", "a" * 64)],
            "validation": [record("valid-1", "validation", "b" * 64)],
            "evaluation": [record("eval-1", "evaluation", "c" * 64)],
        }
        for split, path in paths.items():
            path.write_text(
                "".join(json.dumps(row) + "\n" for row in rows[split]),
                encoding="utf-8",
            )
        command = [
            sys.executable, str(ROOT / "audit_dataset_splits.py"),
            "--training", str(paths["training"]),
            "--validation", str(paths["validation"]),
            "--evaluation", str(paths["evaluation"]),
        ]
        passed = subprocess.run(command, text=True, capture_output=True, check=True)
        if '"status": "passed"' not in passed.stdout:
            raise AssertionError("Valid source-separated manifests did not pass.")

        # Same source ID in two splits must be rejected.
        rows["validation"][0]["source_id"] = "train-1"
        paths["validation"].write_text(
            json.dumps(rows["validation"][0]) + "\n", encoding="utf-8"
        )
        overlap = subprocess.run(command, text=True, capture_output=True)
        if overlap.returncode == 0 or "appears in both" not in overlap.stderr:
            raise AssertionError("Cross-split source overlap was not rejected.")

        # The same original source location must not cross dataset splits.
        rows["validation"][0]["source_id"] = "valid-1"
        rows["validation"][0]["source_url_or_location"] = rows["training"][0]["source_url_or_location"]
        rows["validation"][0]["content_sha256"] = "d" * 64
        paths["validation"].write_text(
            json.dumps(rows["validation"][0]) + "\\n", encoding="utf-8"
        )
        same_location = subprocess.run(command, text=True, capture_output=True)
        if same_location.returncode == 0 or "source location" not in same_location.stderr:
            raise AssertionError("Cross-split source-location overlap was not rejected.")

        rows["validation"][0]["source_url_or_location"] = "project fixture valid-1"

        # Restore ID, then test exact content hash duplication.
        rows["validation"][0]["source_id"] = "valid-1"
        rows["validation"][0]["content_sha256"] = "a" * 64
        paths["validation"].write_text(
            json.dumps(rows["validation"][0]) + "\n", encoding="utf-8"
        )
        duplicate = subprocess.run(command, text=True, capture_output=True)
        if duplicate.returncode == 0 or "identical content hash" not in duplicate.stderr:
            raise AssertionError("Cross-split exact duplicate content was not rejected.")

        # Unreviewed sources must be rejected.
        rows["validation"][0]["content_sha256"] = "b" * 64
        rows["validation"][0]["review_status"] = "pending"
        paths["validation"].write_text(
            json.dumps(rows["validation"][0]) + "\n", encoding="utf-8"
        )
        unreviewed = subprocess.run(command, text=True, capture_output=True)
        if unreviewed.returncode == 0 or "review_status='approved'" not in unreviewed.stderr:
            raise AssertionError("Unreviewed source was not rejected.")

    print("Sarathi dataset split audit tests passed.")


if __name__ == "__main__":
    main()
