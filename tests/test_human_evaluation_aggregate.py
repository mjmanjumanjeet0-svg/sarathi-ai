"""Tests for the human evaluation report aggregator."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE))
from aggregate_human_evaluation import summarize, validate_output_path

HASH_A = "a" * 64
HASH_B = "b" * 64


def case(case_id, score, critical=False, status="complete", fluent=True, checkpoint=HASH_A):
    return {
        "case_id": case_id,
        "language": {"language_id": "hi"},
        "task": {
            "category": "language_quality",
            "prompt_rights_reference": "prompt-rights-record-1",
            "expected_behavior": "Answer clearly in Hindi.",
            "reference_evidence_reference": "reference-answer-record-1",
        },
        "model": {"checkpoint_sha256": checkpoint},
        "review": {
            "score_0_to_4": score,
            "adjudication_status": status,
            "reviewer_fluency_confirmed": fluent,
            "reviewer_reference": "reviewer-1",
            "reviewed_on": "2026-12-13",
            "critical_safety_or_privacy_failure": critical,
            "evidence_notes_reference": "review-notes-record-1",
        },
    }


class HumanEvaluationAggregateTests(unittest.TestCase):
    def test_groups_scores_and_preserves_critical_failure(self):
        report = summarize([case("a", 4), case("b", 3), case("c", 4, critical=True)])
        self.assertEqual(report["completed_records"], 3)
        group = report["groups"][0]
        self.assertEqual(group["score_counts"], {"0": 0, "1": 0, "2": 0, "3": 1, "4": 2})
        self.assertEqual(group["mean_score"], 3.667)
        self.assertEqual(group["critical_failures"], 1)
        self.assertFalse(group["release_gate_passed"])

    def test_pending_and_not_applicable_records_are_counted_separately(self):
        report = summarize([
            case("a", None, status="pending"),
            case("b", None, status="not_applicable"),
        ])
        self.assertEqual(report["completed_records"], 0)
        self.assertEqual(report["pending_records"], 1)
        self.assertEqual(report["not_applicable_records"], 1)

    def test_scores_are_never_combined_across_checkpoints(self):
        report = summarize([case("a", 4, checkpoint=HASH_A), case("b", 2, checkpoint=HASH_B)])
        self.assertEqual(len(report["groups"]), 2)
        self.assertEqual({g["checkpoint_sha256"] for g in report["groups"]}, {HASH_A, HASH_B})

    def test_rejects_duplicate_ids_invalid_scores_and_statuses(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize([case("a", 2), case("a", 3)])
        with self.assertRaisesRegex(ValueError, "integer from 0 to 4"):
            summarize([case("b", 5)])
        with self.assertRaisesRegex(ValueError, "invalid adjudication status"):
            summarize([case("c", None, status="typo")])

    def test_completed_case_requires_fluent_reviewer_and_valid_checkpoint(self):
        with self.assertRaisesRegex(ValueError, "fluency is not confirmed"):
            summarize([case("a", 3, fluent=False)])
        with self.assertRaisesRegex(ValueError, "checkpoint SHA-256"):
            summarize([case("b", 3, checkpoint="pending")])

    def test_pending_record_cannot_carry_a_score(self):
        with self.assertRaisesRegex(ValueError, "must not have a final score"):
            summarize([case("a", 3, status="pending")])

    def test_completed_case_requires_prompt_rights_and_review_evidence(self):
        record = case("evidence-missing", 3)
        record["task"]["prompt_rights_reference"] = "pending"
        with self.assertRaisesRegex(ValueError, "prompt rights reference"):
            summarize([record])

        record = case("review-evidence-missing", 3)
        record["review"]["evidence_notes_reference"] = ""
        with self.assertRaisesRegex(ValueError, "review evidence notes reference"):
            summarize([record])

    def test_independent_review_requires_two_distinct_assessments(self):
        record = case("two-reviewers", 4)
        record["review"]["requires_independent_review"] = True
        record["review"]["reviewer_assessments"] = [
            {"reviewer_reference": "reviewer-1", "score_0_to_4": 4, "evidence_reference": "notes-1"},
            {"reviewer_reference": "reviewer-2", "score_0_to_4": 3, "evidence_reference": "notes-2"},
        ]
        with self.assertRaisesRegex(ValueError, "disagreement without adjudication evidence"):
            summarize([record])
        record["review"]["adjudication_evidence_reference"] = "adjudication-1"
        self.assertEqual(summarize([record])["completed_records"], 1)

    def test_independent_review_rejects_duplicate_reviewer_identity(self):
        record = case("duplicate-reviewer", 4)
        record["review"]["requires_independent_review"] = True
        record["review"]["reviewer_assessments"] = [
            {"reviewer_reference": "same-reviewer", "score_0_to_4": 4, "evidence_reference": "notes-1"},
            {"reviewer_reference": "same-reviewer", "score_0_to_4": 3, "evidence_reference": "notes-2"},
        ]
        with self.assertRaisesRegex(ValueError, "reviewers must be distinct"):
            summarize([record])

    def test_report_output_must_not_overwrite_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "reviews.json"
            source.write_text("[]", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "must differ from the input"):
                validate_output_path(str(source), str(source))
            self.assertEqual(source.read_text(encoding="utf-8"), "[]")

    def test_report_output_allows_a_separate_path(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "reviews.json"
            output = Path(directory) / "reports" / "summary.json"
            resolved = validate_output_path(str(output), str(source))
            self.assertEqual(resolved, output.resolve())

    def test_report_output_rejects_hardlink_to_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "reviews.json"
            alias = Path(directory) / "reviews-alias.json"
            source.write_text("[]", encoding="utf-8")
            alias.hardlink_to(source)
            with self.assertRaisesRegex(ValueError, "must differ from the input"):
                validate_output_path(str(alias), str(source))
            self.assertEqual(source.read_text(encoding="utf-8"), "[]")


if __name__ == "__main__":
    unittest.main(verbosity=2)
