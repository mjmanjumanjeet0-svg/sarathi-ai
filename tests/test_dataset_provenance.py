"""Tests for the Sarathi dataset provenance auditor."""
from __future__ import annotations

import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE_DIR))

from audit_dataset_provenance import audit_manifest, load_manifest, validate_report_output_path  # noqa: E402


class DatasetProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        (self.base / "data").mkdir()
        self.content = "नमस्ते दुनिया\nSarathi dataset sample\n".encode("utf-8")
        (self.base / "data" / "hi.txt").write_bytes(self.content)
        self.entry = {
            "dataset_id": "sample-hi-v1",
            "language_id": "hi",
            "language_name": "Hindi",
            "source_title": "Sample permissioned corpus",
            "publisher": "Example Research Group",
            "source_url": "https://example.org/corpus",
            "license_id": "CC-BY-4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "rights_basis": "open_license",
            "collected_on": "2026-12-01",
            "file": "data/hi.txt",
            "sha256": hashlib.sha256(self.content).hexdigest(),
            "approval": {
                "status": "approved",
                "reviewer": "human-reviewer",
                "reviewed_on": "2026-12-02",
                "evidence_reference": "permission-record-001",
                "scope": "model_training",
            },
            "language_review": {
                "status": "approved", "reviewer": "fluent-reviewer",
                "reviewed_on": "2026-12-02", "evidence_reference": "language-review-001",
                "scope": "model_training",
            },
        }
        self.manifest = self.base / "manifest.json"

    def tearDown(self):
        self.temp.cleanup()

    def write_manifest(self, entries=None):
        self.manifest.write_text(
            json.dumps({"schema_version": 1, "datasets": entries or [self.entry]}),
            encoding="utf-8",
        )

    def test_approved_entry_with_matching_hash_is_eligible(self):
        self.write_manifest()
        report = audit_manifest(self.manifest)
        self.assertEqual(report["eligible_count"], 1)
        self.assertTrue(report["datasets"][0]["eligible_for_training"])
        self.assertFalse(report["datasets"][0]["rights_review_record_missing"])
        self.assertEqual(report["datasets"][0]["rights_review_status"], "human_approval_recorded_unverified")
        self.assertFalse(report["datasets"][0]["human_approval_independently_verified"])
        self.assertFalse(report["datasets"][0]["language_review_independently_verified"])
        self.assertTrue(report["datasets"][0]["independent_verification_required"])
        self.assertEqual(report["datasets"][0]["eligibility_basis"], "recorded_human_attestations_and_hash_match_unverified")
        self.assertGreaterEqual(len(report["datasets"][0]["human_review_checklist"]), 5)
        self.assertFalse(report["datasets"][0]["language_review_record_missing"])

    def test_evaluation_scope_is_not_eligible_for_training(self):
        entry = {**self.entry, "approval": {
            "status": "approved", "reviewer": "human-reviewer",
            "reviewed_on": "2026-12-02", "evidence_reference": "review-002",
            "scope": "model_evaluation",
        }, "language_review": {
            "status": "approved", "reviewer": "fluent-reviewer",
            "reviewed_on": "2026-12-02", "evidence_reference": "language-review-002",
            "scope": "model_evaluation",
        }}
        self.write_manifest([entry])
        result = audit_manifest(self.manifest)["datasets"][0]
        self.assertFalse(result["eligible_for_training"])
        self.assertTrue(result["eligible_for_evaluation"])

    def test_training_scope_is_not_eligible_for_final_evaluation(self):
        self.write_manifest()
        result = audit_manifest(self.manifest)["datasets"][0]
        self.assertTrue(result["eligible_for_training"])
        self.assertFalse(result["eligible_for_evaluation"])

    def test_pending_entry_is_blocked_even_when_hash_matches(self):
        entry = {**self.entry, "approval": {"status": "pending"}}
        self.write_manifest([entry])
        report = audit_manifest(self.manifest)
        self.assertEqual(report["blocked_count"], 1)
        self.assertFalse(report["datasets"][0]["eligible_for_training"])
        self.assertTrue(report["datasets"][0]["rights_review_record_missing"])
        self.assertEqual(report["datasets"][0]["rights_review_status"], "pending_human_review")

    def test_missing_language_review_blocks_training(self):
        entry = {key: value for key, value in self.entry.items() if key != "language_review"}
        self.write_manifest([entry])
        result = audit_manifest(self.manifest)["datasets"][0]
        self.assertFalse(result["eligible_for_training"])
        self.assertTrue(result["language_review_record_missing"])
        self.assertEqual(result["reason"], "human_language_review_not_approved")

    def test_language_review_scope_must_match_rights_scope(self):
        entry = {**self.entry, "language_review": {**self.entry["language_review"], "scope": "model_evaluation"}}
        self.write_manifest([entry])
        result = audit_manifest(self.manifest)["datasets"][0]
        self.assertFalse(result["eligible_for_training"])
        self.assertTrue(result["language_review_record_missing"])

    def test_approved_language_review_requires_complete_evidence(self):
        entry = {**self.entry, "language_review": {"status": "approved", "reviewer": "reviewer"}}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "requires language_review.reviewed_on"):
            load_manifest(self.manifest)

    def test_language_review_rejects_invalid_status(self):
        entry = {**self.entry, "language_review": {"status": "maybe"}}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "language_review.status"):
            load_manifest(self.manifest)

    def test_language_review_rejects_invalid_date(self):
        entry = {**self.entry, "language_review": {**self.entry["language_review"], "reviewed_on": "not-a-date"}}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "language_review.reviewed_on"):
            load_manifest(self.manifest)

    def test_changed_file_is_blocked_by_hash_mismatch(self):
        self.write_manifest()
        (self.base / "data" / "hi.txt").write_text("altered", encoding="utf-8")
        report = audit_manifest(self.manifest)
        self.assertEqual(report["datasets"][0]["reason"], "content_hash_mismatch")

    def test_missing_approval_evidence_is_rejected(self):
        entry = {**self.entry, "approval": {"status": "approved"}}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "requires approval.reviewer"):
            load_manifest(self.manifest)

    def test_non_https_source_is_rejected(self):
        entry = {**self.entry, "source_url": "http://example.org/corpus"}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "must use HTTPS"):
            load_manifest(self.manifest)

    def test_dataset_id_with_surrounding_whitespace_is_rejected(self):
        entry = {**self.entry, "dataset_id": " corpus-1 "}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "trimmed identifier"):
            load_manifest(self.manifest)

    def test_language_id_with_surrounding_whitespace_is_rejected(self):
        entry = {**self.entry, "language_id": " hi "}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "language_id must not contain"):
            load_manifest(self.manifest)

    def test_duplicate_dataset_id_is_rejected(self):
        self.write_manifest([self.entry, self.entry])
        with self.assertRaisesRegex(ValueError, "Duplicate dataset_id"):
            load_manifest(self.manifest)

    def test_path_traversal_is_rejected(self):
        entry = {**self.entry, "file": "../outside.txt"}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "escapes"):
            audit_manifest(self.manifest)

    def test_missing_file_is_rejected(self):
        entry = {**self.entry, "file": "data/missing.txt"}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "does not exist"):
            audit_manifest(self.manifest)

    def test_invalid_sha256_format_is_rejected(self):
        entry = {**self.entry, "sha256": "not-a-hash"}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "64 lowercase"):
            load_manifest(self.manifest)

    def test_approval_date_cannot_precede_dataset_collection(self):
        entry = {**self.entry, "approval": {
            **self.entry["approval"], "reviewed_on": "2026-11-30"
        }}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "approval.reviewed_on cannot precede collected_on"):
            load_manifest(self.manifest)

    def test_language_review_date_cannot_precede_dataset_collection(self):
        entry = {**self.entry, "language_review": {
            **self.entry["language_review"], "reviewed_on": "2026-11-30"
        }}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "language_review.reviewed_on cannot precede collected_on"):
            load_manifest(self.manifest)

    def test_duplicate_json_keys_are_rejected(self):
        self.manifest.write_text(
            '{"schema_version":1,"datasets":[{"dataset_id":"first",'
            '"dataset_id":"second"}]}',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key: dataset_id"):
            load_manifest(self.manifest)

    def test_unknown_dataset_field_is_rejected(self):
        entry = {**self.entry, "rights_approved_by_magic": True}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "unsupported fields: rights_approved_by_magic"):
            load_manifest(self.manifest)

    def test_unknown_approval_field_is_rejected(self):
        entry = {**self.entry, "approval": {
            **self.entry["approval"], "unrestricted": True
        }}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "unsupported approval fields: unrestricted"):
            load_manifest(self.manifest)

    def test_unknown_language_review_field_is_rejected(self):
        entry = {**self.entry, "language_review": {
            **self.entry["language_review"], "all_languages": True
        }}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "unsupported language_review fields: all_languages"):
            load_manifest(self.manifest)

    def test_schema_version_must_be_integer_not_boolean_or_string(self):
        for schema_version in (True, "1", 1.0):
            with self.subTest(schema_version=schema_version):
                self.manifest.write_text(
                    json.dumps({"schema_version": schema_version, "datasets": [self.entry]}),
                    encoding="utf-8",
                )
                with self.assertRaisesRegex(ValueError, "schema_version 1"):
                    load_manifest(self.manifest)

    def test_empty_manifest_is_rejected(self):
        self.manifest.write_text('{"schema_version":1,"datasets":[]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "non-empty array"):
            load_manifest(self.manifest)

    def test_noncanonical_dates_are_rejected(self):
        entry = {**self.entry, "collected_on": "20261201"}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "collected_on must be YYYY-MM-DD"):
            load_manifest(self.manifest)

    def test_pending_language_review_rejects_invalid_optional_scope(self):
        entry = {**self.entry, "language_review": {"status": "pending", "scope": "all_uses"}}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "language_review.scope"):
            load_manifest(self.manifest)

    def test_pending_approval_rejects_malformed_optional_date(self):
        entry = {**self.entry, "approval": {"status": "pending", "reviewed_on": "2026-99-99"}}
        self.write_manifest([entry])
        with self.assertRaisesRegex(ValueError, "approval.reviewed_on"):
            load_manifest(self.manifest)


    def test_unhashable_enum_values_are_rejected_as_value_errors(self):
        cases = [
            ({**self.entry, "rights_basis": []}, "rights_basis"),
            ({**self.entry, "approval": {"status": []}}, "approval.status"),
            ({**self.entry, "approval": {**self.entry["approval"], "scope": []}}, "approval.scope"),
            ({**self.entry, "language_review": {"status": []}}, "language_review.status"),
            ({**self.entry, "language_review": {**self.entry["language_review"], "scope": []}}, "language_review.scope"),
        ]
        for entry, message in cases:
            with self.subTest(message=message):
                self.write_manifest([entry])
                with self.assertRaisesRegex(ValueError, message):
                    load_manifest(self.manifest)


    def test_report_output_cannot_overwrite_manifest_or_dataset(self):
        self.write_manifest()
        for destination in (self.manifest, self.base / "data" / "hi.txt"):
            with self.subTest(destination=destination):
                with self.assertRaisesRegex(ValueError, "must not overwrite"):
                    validate_report_output_path(destination, self.manifest, [self.entry])

    def test_report_output_allows_separate_path(self):
        self.write_manifest()
        destination = validate_report_output_path(
            self.base / "reports" / "audit.json", self.manifest, [self.entry]
        )
        self.assertEqual(destination, (self.base / "reports" / "audit.json").resolve())


if __name__ == "__main__":
    unittest.main(verbosity=2)
