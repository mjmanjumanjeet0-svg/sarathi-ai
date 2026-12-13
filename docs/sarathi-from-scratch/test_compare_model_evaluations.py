"""Tests for paired human-rating comparison between model versions."""
from __future__ import annotations

from compare_model_evaluations import compare


def row(answer_id: str, reviewer: str, score: int, question: str = "Q?") -> dict[str, object]:
    return {
        "answer_id": answer_id, "reviewer": reviewer, "topic": "language",
        "language": "Hindi", "language_id": "hi", "question": question,
        "reference_answer": "Expected answer", "correctness_score": score,
        "language_quality_score": score, "clarity_score": score,
    }


def main() -> None:
    baseline = [row("a1", "R1", 1), row("a1", "R2", 2), row("a2", "R1", 1)]
    candidate = [row("a1", "R1", 2), row("a1", "R2", 1), row("a2", "R1", 1)]
    report = compare(baseline, candidate, "v1", "v2")
    if report["paired_rating_count"] != 3:
        raise AssertionError("Paired rating count is incorrect.")
    metric = report["overall"]["correctness_score"]
    if metric["mean_change"] != 0.0 or metric["improved_pairs"] != 1 or metric["declined_pairs"] != 1:
        raise AssertionError("Paired score changes are incorrect.")
    if report["by_language"][0]["language_id"] != "hi":
        raise AssertionError("Language-level comparison is missing.")
    if len(report["by_reviewer"]) != 2 or len(report["by_answer"]) != 2:
        raise AssertionError("Reviewer- and answer-level diagnostics are missing.")
    reviewer_one = next(item for item in report["by_reviewer"] if item["reviewer"] == "R1")
    if reviewer_one["paired_rating_count"] != 2:
        raise AssertionError("Reviewer-level paired count is incorrect.")
    try:
        compare([row("a1", "R1", 1), row("a1", "R1", 2)], [row("a1", "R1", 2)], "v1", "v2")
    except ValueError as exc:
        if "duplicate answer/reviewer pair" not in str(exc):
            raise
    else:
        raise AssertionError("Duplicate answer/reviewer pairs must be rejected.")
    mismatch = [row("a1", "R1", 2, question="Different question?")]
    try:
        compare([row("a1", "R1", 1)], mismatch, "v1", "v2")
    except ValueError as exc:
        if "no comparable" not in str(exc):
            raise
    else:
        raise AssertionError("Different questions must not be paired.")
    try:
        compare(baseline, candidate, "same", "same")
    except ValueError:
        pass
    else:
        raise AssertionError("Identical model version names must be rejected.")
    print("Sarathi paired model-evaluation tests passed.")


if __name__ == "__main__":
    main()
