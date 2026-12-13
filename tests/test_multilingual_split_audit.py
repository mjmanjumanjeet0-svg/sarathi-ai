"""Regression tests for the multilingual dataset split auditor."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from unittest import mock
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "docs" / "sarathi-from-scratch" / "audit_multilingual_splits.py"
SPEC = importlib.util.spec_from_file_location("sarathi_split_audit", MODULE_PATH)
assert SPEC and SPEC.loader
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class MultilingualSplitAuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)

    def tearDown(self) -> None:
        self.temp.cleanup()

    def write(self, name: str, content: bytes | str) -> str:
        path = self.base / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content.encode("utf-8") if isinstance(content, str) else content)
        return name

    def entry(self, train: str, validation: str, test: str, language_id: str = "hi") -> dict:
        return {
            "language_id": language_id,
            "language_name": "Hindi",
            "train_file": train,
            "validation_file": validation,
            "test_file": test,
        }

    def test_clean_splits_pass_with_hashes_and_counts(self) -> None:
        train = self.write("train.txt", "नमस्ते\nभारत\n")
        validation = self.write("validation.txt", "विद्यालय\n")
        test = self.write("test.txt", "पुस्तकालय\n")
        result = AUDIT.audit_language(self.entry(train, validation, test), self.base)
        self.assertEqual(result["status"], "structural_checks_passed")
        self.assertEqual(result["exact_line_overlap_counts"]["train_validation_exact_lines"], 0)
        self.assertEqual(result["normalized_line_overlap_counts"]["train_validation_normalized_lines"], 0)
        self.assertEqual(result["splits"]["train"]["nonempty_lines"], 2)
        self.assertEqual(len(result["splits"]["train"]["sha256"]), 64)

    def test_exact_line_overlap_requires_review(self) -> None:
        train = self.write("train.txt", "साझा पंक्ति\nअलग\n")
        validation = self.write("validation.txt", "साझा पंक्ति\n")
        test = self.write("test.txt", "तीसरी पंक्ति\n")
        result = AUDIT.audit_language(self.entry(train, validation, test), self.base)
        self.assertEqual(result["status"], "review_required")
        self.assertEqual(result["exact_line_overlap_counts"]["train_validation_exact_lines"], 1)

    def test_unicode_normalized_overlap_is_detected(self) -> None:
        train = self.write("train.txt", "café\n")
        validation = self.write("validation.txt", "cafe\u0301\n")
        test = self.write("test.txt", "तीसरी पंक्ति\n")
        result = AUDIT.audit_language(self.entry(train, validation, test), self.base)
        self.assertEqual(result["exact_line_overlap_counts"]["train_validation_exact_lines"], 0)
        self.assertEqual(result["normalized_line_overlap_counts"]["train_validation_normalized_lines"], 1)
        self.assertEqual(result["status"], "review_required")

    def test_split_file_cannot_be_reused_by_another_language(self) -> None:
        payload = [
            self.entry("shared.txt", "hi-val.txt", "hi-test.txt", "hi"),
            self.entry("shared.txt", "en-val.txt", "en-test.txt", "en"),
        ]
        manifest = self.base / "manifest.json"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "reused across languages"):
            AUDIT.load_manifest(manifest)

    def test_path_alias_cannot_reuse_same_file_across_languages(self) -> None:
        payload = [
            self.entry("shared.txt", "hi-val.txt", "hi-test.txt", "hi"),
            self.entry("data/../shared.txt", "en-val.txt", "en-test.txt", "en"),
        ]
        manifest = self.base / "manifest.json"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "reused across languages"):
            AUDIT.load_manifest(manifest)

    def test_duplicate_lines_inside_split_are_reported(self) -> None:
        train = self.write("train.txt", "एक\nएक\n")
        validation = self.write("validation.txt", "दो\n")
        test = self.write("test.txt", "तीन\n")
        result = AUDIT.audit_language(self.entry(train, validation, test), self.base)
        self.assertEqual(result["splits"]["train"]["duplicate_line_count"], 1)
        self.assertEqual(result["status"], "review_required")

    def test_identical_split_content_is_rejected(self) -> None:
        train = self.write("train.txt", "same content\n")
        validation = self.write("validation.txt", "same content\n")
        test = self.write("test.txt", "different\n")
        with self.assertRaisesRegex(ValueError, "Identical file content"):
            AUDIT.audit_language(self.entry(train, validation, test), self.base)

    def test_path_traversal_is_rejected(self) -> None:
        outside = self.base.parent / (self.base.name + "-outside.txt")
        outside.write_text("outside", encoding="utf-8")
        try:
            validation = self.write("validation.txt", "valid")
            test = self.write("test.txt", "different")
            with self.assertRaisesRegex(ValueError, "escapes manifest directory"):
                AUDIT.inspect_split(self.base, "../" + outside.name, "hi", "train")
        finally:
            outside.unlink(missing_ok=True)

    def test_empty_and_invalid_utf8_files_are_rejected(self) -> None:
        empty = self.write("empty.txt", " \n")
        with self.assertRaisesRegex(ValueError, "is empty"):
            AUDIT.inspect_split(self.base, empty, "hi", "train")
        invalid = self.write("invalid.txt", b"\xff\xfe")
        with self.assertRaisesRegex(ValueError, "not valid UTF-8"):
            AUDIT.inspect_split(self.base, invalid, "hi", "train")

    def test_manifest_rejects_unknown_fields(self) -> None:
        payload = [self.entry("a.txt", "b.txt", "c.txt")]
        payload[0]["train_datasets_id"] = "typo-id"
        manifest = self.base / "manifest.json"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsupported fields: train_datasets_id"):
            AUDIT.load_manifest(manifest)

    def test_manifest_rejects_padded_language_and_dataset_ids(self) -> None:
        payload = [self.entry("a.txt", "b.txt", "c.txt", " hi ")]
        manifest = self.base / "manifest.json"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "language_id must not contain"):
            AUDIT.load_manifest(manifest)

        payload = [self.entry("a.txt", "b.txt", "c.txt")]
        payload[0]["train_dataset_id"] = " train-id "
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "train_dataset_id must be a non-empty trimmed identifier"):
            AUDIT.load_manifest(manifest)

    def test_manifest_rejects_duplicate_language_ids_and_duplicate_paths(self) -> None:
        payload = [
            self.entry("a.txt", "b.txt", "c.txt", "hi"),
            self.entry("d.txt", "e.txt", "f.txt", "hi"),
        ]
        manifest = self.base / "manifest.json"
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Duplicate language_id"):
            AUDIT.load_manifest(manifest)

        payload = [self.entry("same.txt", "same.txt", "third.txt")]
        manifest.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "paths must differ"):
            AUDIT.load_manifest(manifest)


    def test_cli_writes_machine_readable_report(self) -> None:
        train = self.write("train.txt", "नमस्ते\\n")
        validation = self.write("validation.txt", "विद्यालय\\n")
        test = self.write("test.txt", "पुस्तकालय\\n")
        manifest = self.base / "manifest.json"
        manifest.write_text(
            json.dumps([self.entry(train, validation, test)], ensure_ascii=False),
            encoding="utf-8",
        )
        output = self.base / "audit-report.json"
        import contextlib
        import io
        import sys

        stdout = io.StringIO()
        with mock.patch.object(
            sys, "argv",
            ["audit_multilingual_splits.py", "--manifest", str(manifest), "--output", str(output)],
        ), contextlib.redirect_stdout(stdout):
            AUDIT.main()

        printed = json.loads(stdout.getvalue())
        saved = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(printed, saved)
        self.assertEqual(saved["report_type"], "per_language_dataset_split_audit")
        self.assertEqual(saved["languages"][0]["status"], "structural_checks_passed")
        self.assertEqual(saved["cross_language_test_leakage"]["status"], "no_line_overlap_detected")

    def test_missing_split_file_is_rejected(self) -> None:
        train = self.write("train.txt", "train")
        test = self.write("test.txt", "test")
        with self.assertRaisesRegex(ValueError, "Missing hi validation file"):
            AUDIT.audit_language(self.entry(train, "missing.txt", test), self.base)

    def test_manifest_rejects_duplicate_json_keys(self) -> None:
        manifest = self.base / "manifest.json"
        manifest.write_text(
            '[{"language_id":"hi","language_id":"en","language_name":"Hindi",'
            '"train_file":"a.txt","validation_file":"b.txt","test_file":"c.txt"}]',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key: language_id"):
            AUDIT.load_manifest(manifest)

    def test_manifest_rejects_empty_or_malformed_json(self) -> None:
        manifest = self.base / "manifest.json"
        manifest.write_text("[]", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "non-empty JSON array"):
            AUDIT.load_manifest(manifest)
        manifest.write_text("{bad json", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Cannot read manifest"):
            AUDIT.load_manifest(manifest)


    def test_whitespace_normalized_overlap_is_detected(self) -> None:
        train = self.write("train.txt", "यह   एक\tसाझा पंक्ति है\n")
        validation = self.write("validation.txt", "यह एक साझा पंक्ति है\n")
        test = self.write("test.txt", "तीसरी अलग पंक्ति\n")
        result = AUDIT.audit_language(self.entry(train, validation, test), self.base)
        self.assertEqual(result["exact_line_overlap_counts"]["train_validation_exact_lines"], 0)
        self.assertEqual(result["normalized_line_overlap_counts"]["train_validation_normalized_lines"], 1)
        self.assertEqual(result["status"], "review_required")


    def test_normalized_duplicate_lines_within_split_are_reported(self) -> None:
        train = self.write("train.txt", "café\n cafe\u0301  \n")
        validation = self.write("validation.txt", "अलग पंक्ति\n")
        test = self.write("test.txt", "तीसरी पंक्ति\n")
        result = AUDIT.audit_language(self.entry(train, validation, test), self.base)
        self.assertEqual(result["splits"]["train"]["duplicate_line_count"], 0)
        self.assertEqual(result["splits"]["train"]["normalized_duplicate_line_count"], 1)
        self.assertEqual(result["status"], "review_required")


    def test_test_split_leakage_is_detected_across_languages(self) -> None:
        hi_train = self.write("hi-train.txt", "हिंदी प्रशिक्षण पंक्ति\\n")
        hi_val = self.write("hi-val.txt", "हिंदी सत्यापन\\n")
        hi_test = self.write("hi-test.txt", "यह   साझा परीक्षण पंक्ति है\\n")
        en_train = self.write("en-train.txt", "यह साझा परीक्षण पंक्ति है\\n")
        en_val = self.write("en-val.txt", "English validation line\\n")
        en_test = self.write("en-test.txt", "English held out line\\n")
        entries = [
            self.entry(hi_train, hi_val, hi_test, "hi"),
            self.entry(en_train, en_val, en_test, "en"),
        ]

        report = AUDIT.audit_test_leakage_across_languages(entries, self.base)

        self.assertEqual(report["status"], "review_required")
        self.assertEqual(report["finding_count"], 1)
        finding = report["findings"][0]
        self.assertEqual(finding["test_language_id"], "hi")
        self.assertEqual(finding["source_language_id"], "en")
        self.assertEqual(finding["source_split"], "train")
        self.assertEqual(finding["exact_overlap_lines"], 0)
        self.assertEqual(finding["normalized_overlap_lines"], 1)
        self.assertNotIn("यह साझा परीक्षण पंक्ति है", json.dumps(report, ensure_ascii=False))

    def test_test_split_cross_language_audit_passes_without_overlap(self) -> None:
        entries = []
        for language, prefix in (("hi", "हिन्दी"), ("en", "English")):
            train = self.write(f"{language}-train.txt", f"{prefix} training unique\\n")
            validation = self.write(f"{language}-validation.txt", f"{prefix} validation unique\\n")
            test = self.write(f"{language}-test.txt", f"{prefix} heldout unique\\n")
            entries.append(self.entry(train, validation, test, language))

        report = AUDIT.audit_test_leakage_across_languages(entries, self.base)

        self.assertEqual(report["status"], "no_line_overlap_detected")
        self.assertEqual(report["finding_count"], 0)
        self.assertEqual(report["findings"], [])

if __name__ == "__main__":
    unittest.main(verbosity=2)
