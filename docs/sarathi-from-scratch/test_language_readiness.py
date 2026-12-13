"""Tests for per-language evaluation sample coverage thresholds."""
from __future__ import annotations

from evaluate_language_readiness import build_report


def main() -> None:
    rows = []
    for answer_no in range(2):
        for reviewer in ("Reviewer A", "Reviewer B"):
            rows.append({
                "answer_id": f"hi-{answer_no}",
                "language_id": "hi",
                "language": "Hindi",
                "topic": "language" if answer_no == 0 else "history",
                "reviewer": reviewer,
            })
    report = build_report(rows, min_answers=2, min_reviewers=2, min_topics=2, min_multi_reviewed_answers=2)
    hindi = report["languages"][0]
    if hindi["sample_coverage_status"] != "sample_coverage_thresholds_met":
        raise AssertionError("A language meeting every structural threshold was rejected.")
    if hindi["answers_with_multiple_reviewers"] != 2 or hindi["topic_count"] != 2:
        raise AssertionError("Per-language coverage counts are incorrect.")
    limited = build_report(rows, min_answers=3, min_reviewers=3, min_topics=3, min_multi_reviewed_answers=3)
    if limited["languages"][0]["sample_coverage_status"] != "insufficient_sample_coverage":
        raise AssertionError("Insufficient samples incorrectly passed.")
    if not report["interpretation"]["does_not_mean"]:
        raise AssertionError("Capability limitations must be explicit.")
    try:
        build_report(rows, min_answers=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Non-positive thresholds must be rejected.")
    print("Sarathi language-readiness tests passed.")


if __name__ == "__main__":
    main()
