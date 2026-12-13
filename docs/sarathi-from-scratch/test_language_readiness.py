"""Tests for per-language evaluation sample coverage thresholds."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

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
    with tempfile.TemporaryDirectory(prefix="sarathi-language-catalog-") as temp:
        catalog_path = Path(temp) / "languages.json"
        catalog_path.write_text(json.dumps({"languages": [
            {"id": "hi", "name": "Hindi"},
            {"id": "bho", "name": "Bhojpuri"},
        ]}), encoding="utf-8")
        catalog_report = build_report(
            rows, min_answers=2, min_reviewers=2, min_topics=2,
            min_multi_reviewed_answers=2, language_catalog=catalog_path,
        )
        by_id = {item["language_id"]: item for item in catalog_report["languages"]}
        if by_id["bho"]["sample_coverage_status"] != "no_evaluation_samples":
            raise AssertionError("Catalog language with zero ratings was hidden.")
        if catalog_report["languages_without_ratings"] != ["bho"]:
            raise AssertionError("Missing-language audit summary is incorrect.")
        if catalog_report["catalog_language_count"] != 2:
            raise AssertionError("Catalog language count is incorrect.")
    try:
        build_report(rows, min_answers=0)
    except ValueError:
        pass
    else:
        raise AssertionError("Non-positive thresholds must be rejected.")
    try:
        build_report(rows, min_answers=True)
    except ValueError:
        pass
    else:
        raise AssertionError("Boolean thresholds must be rejected as non-integer values.")
    print("Sarathi language-readiness tests passed.")


if __name__ == "__main__":
    main()
