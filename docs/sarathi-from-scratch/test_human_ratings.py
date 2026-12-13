"""Regression tests for provenance and multi-reviewer agreement."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from evaluate_human_ratings import load_ratings, summarize


def valid_record() -> dict[str, object]:
    return {
        "id": "rating-001",
        "answer_id": "answer-001",
        "topic": "language",
        "language": "Hindi",
        "language_id": "hi",
        "question": "भाषा मॉडल क्या है?",
        "reference_answer": "यह अगले टोकन का अनुमान लगाता है।",
        "generated_answer": "यह अगले टोकन का अनुमान लगाता है।",
        "source_name": "Project-authored fixture",
        "source_url_or_location": "local test fixture",
        "license_or_permission": "Original project-authored test fixture",
        "review_status": "reviewed",
        "reviewer": "Reviewer A",
        "correctness_score": 2,
        "language_quality_score": 2,
        "clarity_score": 2,
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-human-rating-") as temp:
        path = Path(temp) / "ratings.jsonl"
        first = valid_record()
        second = dict(first)
        second.update({
            "id": "rating-002",
            "reviewer": "Reviewer B",
            "correctness_score": 1,
            "language_quality_score": 2,
            "clarity_score": 1,
        })
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in (first, second)),
            encoding="utf-8",
        )
        rows, errors = load_ratings(path)
        if errors or len(rows) != 2:
            raise AssertionError(f"Valid multi-reviewer ratings rejected: {errors}")
        report = summarize(rows)
        if report["overall"]["answers_reviewed"] != 1:
            raise AssertionError("Answer count is incorrect.")
        if report["overall"]["answers_with_multiple_reviewers"] != 1:
            raise AssertionError("Multiple-reviewer answer count is incorrect.")
        language_report = report["by_language"]
        if len(language_report) != 1 or language_report[0]["language_id"] != "hi":
            raise AssertionError("Per-language report did not isolate Hindi.")
        if language_report[0]["answers_reviewed"] != 1 or language_report[0]["reviewers"] != 2:
            raise AssertionError("Per-language answer/reviewer counts are incorrect.")
        if language_report[0]["correctness_score"] != 1.5:
            raise AssertionError("Per-language correctness mean is incorrect.")
        if language_report[0]["reviewer_agreement"]["correctness_score"]["exact_agreement_rate_pct"] != 0.0:
            raise AssertionError("Per-language reviewer disagreement was not reported.")
        agreement = report["reviewer_agreement"]["by_dimension"]
        if agreement["correctness_score"]["reviewer_pairs_compared"] != 1:
            raise AssertionError("Pairwise reviewer comparison was not counted.")
        if agreement["correctness_score"]["exact_agreement_rate_pct"] != 0.0:
            raise AssertionError("Disagreement was not reported correctly.")

        for field in ("reference_answer", "source_name", "source_url_or_location", "license_or_permission"):
            invalid = dict(first)
            invalid.pop(field)
            path.write_text(json.dumps(invalid, ensure_ascii=False) + "\n", encoding="utf-8")
            _, errors = load_ratings(path)
            if not errors or not any(field in error for error in errors):
                raise AssertionError(f"Missing {field} was not rejected.")

        duplicate_reviewer = dict(first)
        duplicate_reviewer["id"] = "rating-003"
        path.write_text(
            "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in (first, duplicate_reviewer)),
            encoding="utf-8",
        )
        _, errors = load_ratings(path)
        if not any("more than once" in error for error in errors):
            raise AssertionError("Duplicate reviewer for one answer was not rejected.")

        single = [first]
        single_report = summarize(single)
        if single_report["reviewer_agreement"]["by_dimension"]["clarity_score"]["exact_agreement_rate_pct"] is not None:
            raise AssertionError("Agreement must be unavailable with only one reviewer.")
        if single_report["by_language"][0]["reviewer_agreement"]["clarity_score"]["status"] != "insufficient_multiple_reviewers":
            raise AssertionError("Per-language agreement must show when reviewer coverage is insufficient.")

    print("Sarathi human-rating tests passed.")


if __name__ == "__main__":
    main()
