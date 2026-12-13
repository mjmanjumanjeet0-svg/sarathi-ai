"""Tests for conservative dataset text-quality checks."""
from __future__ import annotations
import sys
import tempfile
import unittest
from pathlib import Path
MODULE = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE))
from audit_text_quality import audit_text_file

class TextQualityAuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "sample.txt"
    def tearDown(self):
        self.temp.cleanup()
    def test_valid_unicode_text_passes(self):
        self.path.write_text("नमस्ते दुनिया\nHello world\n", encoding="utf-8")
        self.assertEqual(audit_text_file(self.path)["status"], "passed")
    def test_replacement_character_requires_review(self):
        self.path.write_text("खराब \ufffd पाठ\n", encoding="utf-8")
        self.assertIn("unicode_replacement_characters", audit_text_file(self.path)["issues"])
    def test_unexpected_control_character_requires_review(self):
        self.path.write_bytes(b"valid\x00text\n")
        self.assertIn("unexpected_control_characters", audit_text_file(self.path)["issues"])
    def test_duplicate_nonempty_lines_require_review(self):
        self.path.write_text("same line\nsame line\n", encoding="utf-8")
        report = audit_text_file(self.path)
        self.assertEqual(report["duplicate_nonempty_lines"], 1)
        self.assertIn("duplicate_nonempty_lines_require_review", report["issues"])

    def test_whitespace_only_file_requires_review(self):
        self.path.write_text(" \n\t\n", encoding="utf-8")
        self.assertIn("empty_or_whitespace_only", audit_text_file(self.path)["issues"])

    def test_del_and_c1_controls_require_review(self):
        self.path.write_text("text\u007f\u0085", encoding="utf-8")
        report = audit_text_file(self.path)
        self.assertEqual(report["unexpected_control_character_count"], 2)
        self.assertIn("unexpected_control_characters", report["issues"])

    def test_utf8_bom_is_reported_for_review(self):
        self.path.write_text("\ufeffनमस्ते", encoding="utf-8")
        report = audit_text_file(self.path)
        self.assertTrue(report["utf8_bom_present"])
        self.assertIn("utf8_bom_requires_review", report["issues"])

    def test_indic_joiners_are_not_misclassified_as_controls(self):
        self.path.write_text("क्\u200dष\nक्\u200cष", encoding="utf-8")
        report = audit_text_file(self.path)
        self.assertEqual(report["unexpected_control_character_count"], 0)
        self.assertEqual(report["status"], "passed")

if __name__ == "__main__":
    unittest.main(verbosity=2)
