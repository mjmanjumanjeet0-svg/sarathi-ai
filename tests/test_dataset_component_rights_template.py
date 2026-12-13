#!/usr/bin/env python3
"""Fail-closed structural checks for the component-level rights review template."""

import json
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "docs" / "sarathi-from-scratch" / "DATASET_COMPONENT_RIGHTS_REVIEW_TEMPLATE.json"


class DatasetComponentRightsTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads(TEMPLATE.read_text(encoding="utf-8"))

    def test_template_is_explicitly_pending(self):
        self.assertEqual(self.record["schema_version"], 1)
        self.assertEqual(self.record["record_type"], "sarathi_dataset_component_rights_review")
        self.assertEqual(self.record["record_status"], "pending")
        self.assertIn("not legal advice", self.record["warning"])

    def test_dataset_identity_and_exact_component_are_required(self):
        dataset = self.record["dataset"]
        for field in (
            "dataset_id", "exact_title", "publisher_or_rightsholder",
            "exact_revision_or_commit", "component_id", "language_id",
            "file_manifest_sha256",
        ):
            with self.subTest(field=field):
                self.assertEqual(dataset[field], "pending")

    def test_rights_are_not_preapproved(self):
        rights = self.record["rights_evidence"]
        for field in (
            "evidence_applies_to_this_exact_component",
            "publisher_authority_checked",
            "underlying_source_rights_reviewed",
            "model_training_permission_confirmed",
            "model_evaluation_permission_confirmed",
        ):
            with self.subTest(field=field):
                self.assertIs(rights[field], False)
        self.assertEqual(rights["commercial_use"], "not_checked")
        self.assertEqual(rights["redistribution"], "not_checked")

    def test_privacy_and_independent_human_review_start_pending(self):
        privacy = self.record["privacy_and_safety"]
        self.assertEqual(privacy["pii_screening_status"], "not_checked")
        self.assertEqual(privacy["sensitive_or_confidential_data_status"], "not_checked")
        review = self.record["human_review"]
        self.assertEqual(review["decision"], "pending")
        self.assertIs(review["independent_reviewer_required"], True)
        self.assertEqual(review["independent_reviewer_decision"], "pending")

    def test_exclusion_limitations_are_explicit(self):
        limitations = " ".join(self.record["limitations"]).lower()
        self.assertIn("public accessibility", limitations)
        self.assertIn("remain excluded", limitations)
        self.assertIn("independent legal verification", limitations)


if __name__ == "__main__":
    unittest.main()
