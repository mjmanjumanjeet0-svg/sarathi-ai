"""Regression tests for provenance-aware human rating validation."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path

from evaluate_human_ratings import load_ratings, summarize


def valid_record() -> dict[str, object]:
    return {
        "id": "hi-001",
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
        "reviewer": "Test reviewer",
        "correctness_score": 2,
        "language_quality_score": 2,
        "clarity_score": 2,
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-human-rating-") as temp:
        path = Path(temp) / "ratings.jsonl"
        record = valid_record()
        path.write_text(json.dumps(record, ensure_ascii=False) + "\n", encoding="utf-8")
        rows, errors = load_ratings(path)
        if errors or len(rows) != 1:
            raise AssertionError(f"Valid provenance-backed rating rejected: {errors}")
        report = summarize(rows)
        if report["overall"]["answers_rated"] != 1:
            raise AssertionError("Human-rating report lost its sample count.")

        for field in ("reference_answer", "source_name", "source_url_or_location", "license_or_permission"):
            invalid = dict(record)
            invalid.pop(field)
            path.write_text(json.dumps(invalid, ensure_ascii=False) + "\n", encoding="utf-8")
            _, errors = load_ratings(path)
            if not errors or not any(field in error for error in errors):
                raise AssertionError(f"Missing {field} was not rejected.")

    print("Sarathi human-rating tests passed.")


if __name__ == "__main__":
    main()
