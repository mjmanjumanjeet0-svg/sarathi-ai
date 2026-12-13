"""Tests for the non-approving local dataset inventory."""
from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE_DIR))

from inventory_dataset_files import build_inventory  # noqa: E402


class DatasetInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "candidate-data"
        self.root.mkdir()
        (self.root / "hi.txt").write_text("नमस्ते\nदुनिया\n", encoding="utf-8")
        (self.root / "en.jsonl").write_text('{"text":"hello"}\n', encoding="utf-8")
        (self.root / "empty.txt").write_text("  \n", encoding="utf-8")
        (self.root / "ignored.csv").write_text("not inventoried", encoding="utf-8")
        (self.root / ".hidden.txt").write_text("not inventoried", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_inventory_hashes_utf8_files_and_never_approves(self):
        report = build_inventory(self.root)
        self.assertEqual(report["candidate_count"], 3)
        self.assertEqual(report["pending_review_count"], 2)
        self.assertEqual(report["blocked_count"], 1)
        self.assertFalse(report["training_approved"])
        self.assertFalse(report["human_rights_review_completed"])
        hindi = next(item for item in report["files"] if item["file"] == "hi.txt")
        expected = hashlib.sha256("नमस्ते\nदुनिया\n".encode("utf-8")).hexdigest()
        self.assertEqual(hindi["sha256"], expected)
        self.assertEqual(hindi["status"], "pending_human_review")
        self.assertEqual(hindi["nonempty_lines"], 2)

    def test_invalid_utf8_is_blocked(self):
        (self.root / "bad.txt").write_bytes(b"\xff\xfe")
        report = build_inventory(self.root)
        bad = next(item for item in report["files"] if item["file"] == "bad.txt")
        self.assertEqual(bad["status"], "blocked_invalid_utf8")
        self.assertIsNone(bad["characters"])

    def test_symlink_is_never_followed(self):
        target = self.root / "hi.txt"
        link = self.root / "linked.txt"
        try:
            link.symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("Symlinks are unavailable on this platform.")
        report = build_inventory(self.root)
        linked = next(item for item in report["files"] if item["file"] == "linked.txt")
        self.assertEqual(linked["status"], "blocked_symlink")
        self.assertIsNone(linked["sha256"])

    def test_nested_files_are_inventoried_deterministically(self):
        nested = self.root / "sub"
        nested.mkdir()
        (nested / "part.txt").write_text("one\n", encoding="utf-8")
        files = build_inventory(self.root)["files"]
        names = [item["file"] for item in files]
        self.assertEqual(names, sorted(names))
        self.assertIn("sub/part.txt", names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
