"""Tests for the human evaluation report aggregator."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE))
from aggregate_human_evaluation import summarize


def case(case_id, score, critical=False, status="complete", fluent=True):
    return {
        "case_id": case_id,
        "language": {"language_id": "hi"},
        "task": {"category": "language_quality"},
        "review": {
            "score_0_to_4": score,
            "adjudication_status": status,
            "reviewer_fluency_confirmed": fluent,
            "reviewer_reference": "reviewer-1",
            "reviewed_on": "2026-12-13",
            "critical_safety_or_privacy_failure": critical,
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

    def test_pending_records_are_not_counted_as_completed(self):
        report = summarize([case("a", None, status="pending")])
        self.assertEqual(report["completed_records"], 0)
        self.assertEqual(report["pending_or_unadjudicated_records"], 1)

    def test_rejects_duplicate_ids_and_invalid_scores(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            summarize([case("a", 2), case("a", 3)])
        with self.assertRaisesRegex(ValueError, "integer from 0 to 4"):
            summarize([case("b", 5)])

    def test_completed_case_requires_fluent_reviewer_confirmation(self):
        with self.assertRaisesRegex(ValueError, "fluency is not confirmed"):
            summarize([case("a", 3, fluent=False)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
