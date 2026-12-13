"""Tests for the per-language dataset split audit."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from audit_multilingual_splits import audit_language, load_manifest


def main() -> None:
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "train.txt").write_text("पहला वाक्य\nदूसरा वाक्य\n", encoding="utf-8")
        (root / "validation.txt").write_text("तीसरा वाक्य\n", encoding="utf-8")
        (root / "test.txt").write_text("चौथा वाक्य\n", encoding="utf-8")
        manifest = [{
            "language_id": "hi", "language_name": "Hindi",
            "train_file": "train.txt", "validation_file": "validation.txt",
            "test_file": "test.txt",
        }]
        manifest_path = root / "manifest.json"
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        loaded = load_manifest(manifest_path)
        clean = audit_language(loaded[0], root)
        if clean["status"] != "structural_checks_passed":
            raise AssertionError("Disjoint language splits were not accepted.")
        if clean["splits"]["train"]["sha256"] == clean["splits"]["test"]["sha256"]:
            raise AssertionError("Split checksums should differ.")

        (root / "test.txt").write_text("पहला वाक्य\n", encoding="utf-8")
        leaked = audit_language(loaded[0], root)
        if leaked["exact_line_overlap_counts"]["train_test_exact_lines"] != 1:
            raise AssertionError("Train/test exact-line leakage was not detected.")
        if leaked["status"] != "review_required":
            raise AssertionError("Leaked split should require review.")

        outside = root.parent / "outside-sarathi-audit.txt"
        outside.write_text("external text", encoding="utf-8")
        bad = dict(loaded[0])
        bad["test_file"] = "../outside-sarathi-audit.txt"
        try:
            audit_language(bad, root)
        except ValueError as exc:
            if "escapes manifest directory" not in str(exc):
                raise
        else:
            raise AssertionError("Audit accepted a path outside the manifest directory.")
        outside.unlink()

    print("Multilingual split audit tests passed.")


if __name__ == "__main__":
    main()
