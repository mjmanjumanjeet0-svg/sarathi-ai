"""Tests for human test-contamination review register validation."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "docs" / "sarathi-from-scratch" / "validate_test_contamination_review.py"
SPEC = importlib.util.spec_from_file_location("sarathi_contamination_review", MODULE)
assert SPEC and SPEC.loader
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


def record(decision="not_duplicate"):
    return {
        "review_id": "r-001",
        "test_case_ref": "private:test-01",
        "test_language_id": "hi",
        "candidate_source_ref": "private:source-01",
        "source_language_id": "en",
        "source_split": "train",
        "review_type": "translation",
        "decision": decision,
        "reviewed_on": "2026-12-13",
        "rationale": "Reviewers compared meaning and context; no equivalent content found.",
        "evidence_reference": "private:evidence-01",
        "reviewers": [
            {"reviewer_reference": "reviewer-a", "fluent_in_test_language": True, "fluent_in_source_language": True},
            {"reviewer_reference": "reviewer-b", "fluent_in_test_language": True, "fluent_in_source_language": True},
        ],
        "adjudication_reference": "private:adjudication-01",
    }


def register(item):
    return {"schema_version": 1, "record_type": "sarathi_test_contamination_review", "status": "completed", "reviews": [item]}


class HumanContaminationReviewTests(unittest.TestCase):
    def test_two_fluent_reviewers_and_adjudication_clear_record(self):
        report = VALIDATOR.validate_register(register(record()))
        self.assertEqual(report["status"], "review_complete_no_confirmed_overlap")
        self.assertEqual(report["blocked_count"], 0)

    def test_pending_or_uncertain_decision_blocks(self):
        for decision in ("pending", "uncertain", "confirmed_overlap"):
            with self.subTest(decision=decision):
                report = VALIDATOR.validate_register(register(record(decision)))
                self.assertEqual(report["status"], "blocked")
                self.assertEqual(report["blocked_count"], 1)

    def test_one_reviewer_blocks(self):
        item = record()
        item["reviewers"] = item["reviewers"][:1]
        report = VALIDATOR.validate_register(register(item))
        self.assertEqual(report["status"], "blocked")
        self.assertIn("two_independent_reviewers_required", report["findings"][0]["reason"])

    def test_duplicate_reviewer_identity_blocks(self):
        item = record()
        item["reviewers"][1]["reviewer_reference"] = "reviewer-a"
        report = VALIDATOR.validate_register(register(item))
        self.assertEqual(report["status"], "blocked")

    def test_reviewer_must_be_fluent_in_both_languages(self):
        item = record()
        item["reviewers"][1]["fluent_in_source_language"] = False
        report = VALIDATOR.validate_register(register(item))
        self.assertEqual(report["status"], "blocked")

    def test_non_test_source_split_blocks(self):
        item = record()
        item["source_split"] = "test"
        report = VALIDATOR.validate_register(register(item))
        self.assertEqual(report["status"], "blocked")

    def test_missing_expected_record_blocks(self):
        report = VALIDATOR.validate_register(register(record()), {"r-001", "r-002"})
        self.assertEqual(report["status"], "blocked")
        self.assertIn("expected_review_record_missing", [x["reason"] for x in report["findings"]])

    def test_empty_review_list_blocks(self):
        report = VALIDATOR.validate_register({
            "schema_version": 1, "record_type": "sarathi_test_contamination_review",
            "status": "completed", "reviews": []
        })
        self.assertEqual(report["status"], "blocked")


    def test_inventory_requires_every_declared_pair_to_have_review(self):
        inventory = {
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_candidate_inventory",
            "status": "complete",
            "inventory_completeness": "partial_methods_only",
            "discovery_limitations": ["Only declared methods were run; this is not exhaustive."],
            "test_set_revision": "test-v1",
            "source_set_revision": "train-validation-v1",
            "discovery_method": "documented human plus automated candidate screening",
            "discovery_run_reference": "private-discovery-log",
            "candidate_pairs": [{
                "review_id": "r-001", "test_case_ref": "private:test-01",
                "test_language_id": "hi", "candidate_source_ref": "private:source-01",
                "source_language_id": "en", "source_split": "train",
                "review_type": "translation"
            }]
        }
        coverage = VALIDATOR.validate_inventory_coverage(inventory, register(record()))
        self.assertEqual(coverage["status"], "coverage_matches_inventory")
        self.assertFalse(coverage["discovery_completeness_independently_verified"])

    def test_inventory_missing_review_blocks_coverage(self):
        inventory = {
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_candidate_inventory",
            "status": "complete",
            "inventory_completeness": "partial_methods_only",
            "discovery_limitations": ["Only declared methods were run; this is not exhaustive."],
            "test_set_revision": "test-v1",
            "source_set_revision": "train-validation-v1",
            "discovery_method": "documented screening",
            "discovery_run_reference": "private-discovery-log",
            "candidate_pairs": [{
                "review_id": "r-002", "test_case_ref": "private:test-02",
                "test_language_id": "hi", "candidate_source_ref": "private:source-02",
                "source_language_id": "en", "source_split": "validation",
                "review_type": "semantic"
            }]
        }
        coverage = VALIDATOR.validate_inventory_coverage(inventory, register(record()))
        self.assertEqual(coverage["status"], "blocked")
        self.assertEqual(coverage["missing_review_ids"], ["r-002"])
        self.assertEqual(coverage["unexpected_review_ids"], ["r-001"])

    def test_inventory_pair_mismatch_blocks_coverage(self):
        inventory = {
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_candidate_inventory",
            "status": "complete",
            "inventory_completeness": "partial_methods_only",
            "discovery_limitations": ["Only declared methods were run; this is not exhaustive."],
            "test_set_revision": "test-v1",
            "source_set_revision": "train-validation-v1",
            "discovery_method": "documented screening",
            "discovery_run_reference": "private-discovery-log",
            "candidate_pairs": [{
                "review_id": "r-001", "test_case_ref": "private:test-01",
                "test_language_id": "hi", "candidate_source_ref": "private:other-source",
                "source_language_id": "en", "source_split": "train",
                "review_type": "translation"
            }]
        }
        coverage = VALIDATOR.validate_inventory_coverage(inventory, register(record()))
        self.assertEqual(coverage["status"], "blocked")
        self.assertEqual(coverage["pair_mismatch_review_ids"], ["r-001"])


    def test_inventory_loader_requires_explicit_partial_scope_and_limitations(self):
        base = {
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_candidate_inventory",
            "status": "complete",
            "inventory_completeness": "partial_methods_only",
            "discovery_limitations": ["Declared methods only; not exhaustive."],
            "test_set_revision": "test-v1",
            "source_set_revision": "train-validation-v1",
            "discovery_method": "documented screening",
            "discovery_run_reference": "private-discovery-log",
            "candidate_pairs": [{
                "review_id": "r-001", "test_case_ref": "private:test-01",
                "test_language_id": "hi", "candidate_source_ref": "private:source-01",
                "source_language_id": "en", "source_split": "train",
                "review_type": "translation"
            }]
        }
        cases = [
            ({key: value for key, value in base.items() if key != "inventory_completeness"},
             "inventory_completeness=partial_methods_only"),
            ({**base, "inventory_completeness": "exhaustive"},
             "inventory_completeness=partial_methods_only"),
            ({**base, "discovery_limitations": []}, "discovery_limitations"),
            ({**base, "discovery_limitations": [" "]}, "discovery_limitations"),
        ]
        for payload, message in cases:
            with self.subTest(payload=payload):
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory) / "inventory.json"
                    path.write_text(json.dumps(payload), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, message):
                        VALIDATOR.load_candidate_inventory(path)

    def test_complete_status_does_not_mean_exhaustive_inventory(self):
        payload = {
            "schema_version": 1,
            "record_type": "sarathi_test_contamination_candidate_inventory",
            "status": "complete",
            "inventory_completeness": "partial_methods_only",
            "discovery_limitations": ["Declared lexical methods only."],
            "test_set_revision": "test-v1",
            "source_set_revision": "train-validation-v1",
            "discovery_method": "lexical screening",
            "discovery_run_reference": "private-run",
            "candidate_pairs": [{
                "review_id": "r-001", "test_case_ref": "private:test-01",
                "test_language_id": "hi", "candidate_source_ref": "private:source-01",
                "source_language_id": "en", "source_split": "train",
                "review_type": "translation"
            }]
        }
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "inventory.json"
            path.write_text(json.dumps(payload), encoding="utf-8")
            loaded = VALIDATOR.load_candidate_inventory(path)
        self.assertEqual(loaded["status"], "complete")
        self.assertEqual(loaded["inventory_completeness"], "partial_methods_only")

    def test_template_status_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "status must be completed"):
            VALIDATOR.validate_register({"schema_version": 1, "record_type": "sarathi_test_contamination_review", "status": "template_only", "reviews": []})


if __name__ == "__main__":
    unittest.main(verbosity=2)
