"""Tests for the integrated multilingual dataset readiness gate."""
from __future__ import annotations
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE))
from validate_dataset_bundle import validate_bundle, validate_report_output_path


class DatasetBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.split_path = self.base / "splits.json"
        self.provenance_path = self.base / "provenance.json"
        self.files = {
            "train.txt": "हिंदी ट्रेनिंग सामग्री एक\n",
            "validation.txt": "हिंदी सत्यापन सामग्री दो\n",
            "test.txt": "हिंदी अंतिम परीक्षा सामग्री तीन\n",
        }
        for name, value in self.files.items():
            (self.base / name).write_text(value, encoding="utf-8")
        self.ids = {
            "train": "hi-train-v1",
            "validation": "hi-validation-v1",
            "test": "hi-test-v1",
        }
        self.inventory_path = self.base / "candidate-inventory.json"
        self.inventory_path.write_text(json.dumps({
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_candidate_inventory",
            "status": "complete",
            "inventory_completeness": "partial_methods_only",
            "discovery_limitations": [
                "Synthetic CI fixture only; the listed methods are not exhaustive.",
                "Automated discovery cannot guarantee detection of all semantic equivalents or translations."
            ],
            "test_set_revision": "synthetic-test-v1",
            "source_set_revision": "synthetic-train-validation-v1",
            "discovery_method": "synthetic CI fixture only",
            "discovery_run_reference": "synthetic-ci-discovery",
            "candidate_pairs": [{
                "review_id": "synthetic-review-1",
                "test_case_ref": "synthetic-test",
                "test_language_id": "hi",
                "candidate_source_ref": "synthetic-train",
                "source_language_id": "hi",
                "source_split": "train",
                "review_type": "semantic"
            }]
        }, ensure_ascii=False), encoding="utf-8")
        self.review_path = self.base / "contamination-review.json"
        self.review_path.write_text(json.dumps({
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_review",
            "status": "completed",
            "reviews": [{
                "review_id": "synthetic-review-1", "test_case_ref": "synthetic-test",
                "test_language_id": "hi", "candidate_source_ref": "synthetic-train",
                "source_language_id": "hi", "source_split": "train", "review_type": "semantic",
                "decision": "not_duplicate", "reviewed_on": "2026-12-02",
                "rationale": "Synthetic fixture only; not a real human review.",
                "evidence_reference": "synthetic-evidence",
                "reviewers": [
                    {"reviewer_reference": "synthetic-reviewer-a", "fluent_in_test_language": True, "fluent_in_source_language": True},
                    {"reviewer_reference": "synthetic-reviewer-b", "fluent_in_test_language": True, "fluent_in_source_language": True}
                ], "adjudication_reference": "synthetic-adjudication"
            }]
        }, ensure_ascii=False), encoding="utf-8")
        self.write_manifests()

    def tearDown(self):
        self.temp.cleanup()

    def write_manifests(self, test_scope="model_evaluation", change_file=None):
        split = [{
            "language_id": "hi",
            "language_name": "Hindi",
            "train_file": "train.txt",
            "validation_file": "validation.txt",
            "test_file": "test.txt",
            "train_dataset_id": self.ids["train"],
            "validation_dataset_id": self.ids["validation"],
            "test_dataset_id": self.ids["test"],
        }]
        entries = []
        for split_name, file_name in (
            ("train", "train.txt"), ("validation", "validation.txt"), ("test", "test.txt")
        ):
            actual_file = change_file if split_name == "test" and change_file else file_name
            raw = (self.base / file_name).read_bytes()
            scope = "model_training" if split_name != "test" else test_scope
            entries.append({
                "dataset_id": self.ids[split_name],
                "language_id": "hi",
                "language_name": "Hindi",
                "source_title": "Reviewed sample source",
                "publisher": "Rights holder",
                "source_url": "https://example.org/dataset",
                "license_id": "CC-BY-4.0",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "rights_basis": "open_license",
                "collected_on": "2026-12-01",
                "file": actual_file,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "approval": {
                    "status": "approved",
                    "reviewer": "human-reviewer",
                    "reviewed_on": "2026-12-02",
                    "evidence_reference": "review-record",
                    "scope": scope,
                },
                "language_review": {
                    "status": "approved",
                    "reviewer": "fluent-reviewer",
                    "reviewed_on": "2026-12-02",
                    "evidence_reference": "language-review-record",
                    "scope": scope,
                },
            })
        self.split_path.write_text(json.dumps(split, ensure_ascii=False), encoding="utf-8")
        self.provenance_path.write_text(
            json.dumps({"schema_version": 1, "datasets": entries}, ensure_ascii=False),
            encoding="utf-8",
        )

    def test_report_output_cannot_overwrite_split_manifest(self):
        with self.assertRaisesRegex(ValueError, "must not overwrite"):
            validate_report_output_path(
                self.split_path, self.split_path, self.provenance_path,
                [{"train_file": "train.txt", "validation_file": "validation.txt", "test_file": "test.txt"}],
            )

    def test_report_output_cannot_overwrite_provenance_manifest(self):
        with self.assertRaisesRegex(ValueError, "must not overwrite"):
            validate_report_output_path(
                self.provenance_path, self.split_path, self.provenance_path,
                [{"train_file": "train.txt", "validation_file": "validation.txt", "test_file": "test.txt"}],
            )

    def test_report_output_cannot_overwrite_dataset_file(self):
        with self.assertRaisesRegex(ValueError, "must not overwrite"):
            validate_report_output_path(
                self.base / "train.txt", self.split_path, self.provenance_path,
                [{"train_file": "train.txt", "validation_file": "validation.txt", "test_file": "test.txt"}],
            )

    def test_report_output_cannot_overwrite_contamination_review_register(self):
        with self.assertRaisesRegex(ValueError, "must not overwrite"):
            validate_report_output_path(
                self.review_path, self.split_path, self.provenance_path,
                [{"train_file": "train.txt", "validation_file": "validation.txt", "test_file": "test.txt"}],
                self.review_path,
            )

    def test_report_output_allows_separate_destination(self):
        destination = validate_report_output_path(
            self.base / "reports" / "readiness.json",
            self.split_path, self.provenance_path,
            [{"train_file": "train.txt", "validation_file": "validation.txt", "test_file": "test.txt"}],
        )
        self.assertEqual(destination, (self.base / "reports" / "readiness.json").resolve())

    def test_consistent_approved_bundle_is_ready(self):
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertTrue(report["ready"])
        self.assertTrue(report["training_ready"])
        self.assertTrue(report["evaluation_ready"])
        self.assertTrue(report["languages"][0]["training_ready"])
        self.assertTrue(report["languages"][0]["evaluation_ready"])
        self.assertEqual(report["language_count"], 1)
        self.assertEqual(report["dataset_records_used"], 3)
        self.assertEqual(report["blocked_count"], 0)
        for check in report["languages"][0]["provenance_checks"]:
            self.assertEqual(check["rights_review_status"], "human_approval_recorded_unverified")
            self.assertEqual(check["language_review_status"], "human_approval_recorded_unverified")
            self.assertFalse(check["human_approval_independently_verified"])
            self.assertFalse(check["language_review_independently_verified"])
            self.assertTrue(check["independent_verification_required"])
            self.assertEqual(check["eligibility_basis"], "recorded_human_attestations_and_hash_match_unverified")
        self.assertTrue(any("independent verification remains required" in item for item in report["limitations"]))
        quality = report["languages"][0]["text_quality_summary"]
        self.assertEqual(quality["files_checked"], 3)
        self.assertEqual(quality["files_requiring_review"], 0)
        self.assertEqual(quality["nonempty_lines"], 3)
        self.assertEqual(set(quality["by_split"]), {"train", "validation", "test"})
        self.assertIn("not a measure of language fluency", quality["note"])

    def test_missing_candidate_inventory_blocks_readiness(self):
        report = validate_bundle(
            self.split_path, self.provenance_path, self.review_path
        )
        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertFalse(report["evaluation_ready"])
        self.assertEqual(report["contamination_review"]["reason"], "candidate_inventory_missing")
        self.assertIn(
            "semantic_translation_contamination_review:missing_or_blocked",
            report["blocked_items"],
        )

    def test_missing_contamination_review_blocks_readiness(self):
        report = validate_bundle(self.split_path, self.provenance_path)
        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertFalse(report["evaluation_ready"])
        self.assertEqual(report["contamination_review"]["reason"], "review_register_missing")
        self.assertIn("semantic_translation_contamination_review:missing_or_blocked", report["blocked_items"])

    def test_pending_contamination_review_blocks_readiness(self):
        payload = json.loads(self.review_path.read_text(encoding="utf-8"))
        payload["reviews"][0]["decision"] = "pending"
        self.review_path.write_text(json.dumps(payload), encoding="utf-8")
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertFalse(report["ready"])
        self.assertEqual(report["contamination_review"]["status"], "blocked")

    def test_missing_fluent_language_review_blocks_integrated_readiness(self):
        payload = json.loads(self.provenance_path.read_text(encoding="utf-8"))
        del payload["datasets"][0]["language_review"]
        self.provenance_path.write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertTrue(report["evaluation_ready"])
        train_check = report["languages"][0]["provenance_checks"][0]
        self.assertFalse(train_check["eligible"])
        self.assertEqual(train_check["reason"], "human_language_review_not_approved")
        self.assertEqual(report["blocked_count"], 1)

    def test_test_data_cannot_use_training_approval_scope(self):
        self.write_manifests(test_scope="model_training")
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertFalse(report["ready"])
        self.assertTrue(report["training_ready"])
        self.assertFalse(report["evaluation_ready"])
        self.assertTrue(report["languages"][0]["training_ready"])
        self.assertFalse(report["languages"][0]["evaluation_ready"])
        test_check = report["languages"][0]["provenance_checks"][2]
        self.assertFalse(test_check["eligible"])

    def test_unused_provenance_record_blocks_readiness(self):
        payload = json.loads(self.provenance_path.read_text(encoding="utf-8"))
        unused = dict(payload["datasets"][0])
        unused["dataset_id"] = "hi-unused-v1"
        payload["datasets"].append(unused)
        self.provenance_path.write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertFalse(report["evaluation_ready"])
        self.assertEqual(report["unused_provenance_dataset_ids"], ["hi-unused-v1"])
        self.assertIn("unused_provenance:hi-unused-v1", report["blocked_items"])
        self.assertEqual(report["blocked_count"], 1)

    def test_duplicate_provenance_json_keys_are_rejected(self):
        self.provenance_path.write_text(
            '{"schema_version":1,"datasets":[],"datasets":[]}',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key: datasets"):
            validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)

    def test_duplicate_split_manifest_json_keys_are_rejected(self):
        self.split_path.write_text(
            '[{"language_id":"hi","language_id":"en","language_name":"Hindi",'
            '"train_file":"train.txt","validation_file":"validation.txt",'
            '"test_file":"test.txt"}]',
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "Duplicate JSON object key: language_id"):
            validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)

    def test_manifest_path_mismatch_is_rejected(self):
        self.write_manifests(change_file="validation.txt")
        with self.assertRaisesRegex(ValueError, "provenance file does not match"):
            validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)

    def test_missing_dataset_id_is_rejected(self):
        payload = json.loads(self.split_path.read_text(encoding="utf-8"))
        del payload[0]["validation_dataset_id"]
        self.split_path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "missing required validation_dataset_id"):
            validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)


    def test_language_review_scope_mismatch_blocks_only_affected_readiness(self):
        payload = json.loads(self.provenance_path.read_text(encoding="utf-8"))
        payload["datasets"][0]["language_review"]["scope"] = "model_evaluation"
        self.provenance_path.write_text(
            json.dumps(payload, ensure_ascii=False), encoding="utf-8"
        )
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertTrue(report["evaluation_ready"])
        train_check = report["languages"][0]["provenance_checks"][0]
        self.assertFalse(train_check["eligible"])
        self.assertEqual(train_check["reason"], "human_language_review_not_approved")
        self.assertEqual(report["blocked_count"], 1)



    def test_cross_language_test_overlap_blocks_integrated_readiness(self):
        hindi_test = (self.base / "test.txt").read_text(encoding="utf-8")
        english_files = {
            "en-train.txt": hindi_test,
            "en-validation.txt": "English validation material unique\n",
            "en-test.txt": "English held out material unique\n",
        }
        for name, value in english_files.items():
            (self.base / name).write_text(value, encoding="utf-8")

        split_payload = json.loads(self.split_path.read_text(encoding="utf-8"))
        split_payload.append({
            "language_id": "en",
            "language_name": "English",
            "train_file": "en-train.txt",
            "validation_file": "en-validation.txt",
            "test_file": "en-test.txt",
            "train_dataset_id": "en-train-v1",
            "validation_dataset_id": "en-validation-v1",
            "test_dataset_id": "en-test-v1",
        })
        self.split_path.write_text(
            json.dumps(split_payload, ensure_ascii=False), encoding="utf-8"
        )

        provenance = json.loads(self.provenance_path.read_text(encoding="utf-8"))
        for split_name, file_name, scope in (
            ("train", "en-train.txt", "model_training"),
            ("validation", "en-validation.txt", "model_training"),
            ("test", "en-test.txt", "model_evaluation"),
        ):
            raw = (self.base / file_name).read_bytes()
            provenance["datasets"].append({
                "dataset_id": f"en-{split_name}-v1",
                "language_id": "en",
                "language_name": "English",
                "source_title": "Reviewed sample source",
                "publisher": "Rights holder",
                "source_url": "https://example.org/dataset",
                "license_id": "CC-BY-4.0",
                "license_url": "https://creativecommons.org/licenses/by/4.0/",
                "rights_basis": "open_license",
                "collected_on": "2026-12-01",
                "file": file_name,
                "sha256": hashlib.sha256(raw).hexdigest(),
                "approval": {
                    "status": "approved",
                    "reviewer": "human-reviewer",
                    "reviewed_on": "2026-12-02",
                    "evidence_reference": "review-record",
                    "scope": scope,
                },
                "language_review": {
                    "status": "approved",
                    "reviewer": "fluent-reviewer",
                    "reviewed_on": "2026-12-02",
                    "evidence_reference": "language-review-record",
                    "scope": scope,
                },
            })
        self.provenance_path.write_text(
            json.dumps(provenance, ensure_ascii=False), encoding="utf-8"
        )

        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)

        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertFalse(report["evaluation_ready"])
        leakage = report["cross_language_test_leakage"]
        self.assertEqual(leakage["status"], "review_required")
        self.assertEqual(leakage["finding_count"], 1)
        self.assertIn(
            "cross_language_test_leakage:review_required",
            report["blocked_items"],
        )
        self.assertFalse(report["languages"][0]["training_ready"])
        self.assertFalse(report["languages"][0]["evaluation_ready"])

    def test_split_leakage_blocks_both_training_and_evaluation_readiness(self):
        (self.base / "test.txt").write_text(
            self.files["train.txt"] + "अलग अतिरिक्त पंक्ति\n", encoding="utf-8"
        )
        self.write_manifests()
        report = validate_bundle(self.split_path, self.provenance_path, self.review_path, self.inventory_path)
        self.assertFalse(report["ready"])
        self.assertFalse(report["training_ready"])
        self.assertFalse(report["evaluation_ready"])
        language = report["languages"][0]
        self.assertEqual(language["split_audit_status"], "review_required")
        self.assertTrue(any(
            "Exact non-empty line overlap" in warning
            for warning in language["split_warnings"]
        ))
        self.assertGreater(report["blocked_count"], 0)



if __name__ == "__main__":
    unittest.main(verbosity=2)
