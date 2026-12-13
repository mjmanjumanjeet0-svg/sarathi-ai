"""Assess whether each language has enough reviewed evaluation samples.

This is a structural sample-coverage check only. It never declares a model capable,
fluent, accurate, safe, or ready for release.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from evaluate_human_ratings import load_ratings


def build_report(
    rows: list[dict[str, Any]],
    min_answers: int = 30,
    min_reviewers: int = 2,
    min_topics: int = 3,
    min_multi_reviewed_answers: int = 10,
) -> dict[str, Any]:
    if min(min_answers, min_reviewers, min_topics, min_multi_reviewed_answers) < 1:
        raise ValueError("all minimum thresholds must be positive integers")
    languages: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        languages[row["language_id"]].append(row)

    results = []
    for language_id, items in sorted(languages.items()):
        answer_reviewers: dict[str, set[str]] = defaultdict(set)
        topics = set()
        reviewers = set()
        names = set()
        for row in items:
            answer_reviewers[row["answer_id"]].add(row["reviewer"])
            topics.add(row["topic"])
            reviewers.add(row["reviewer"])
            names.add(row["language"])
        answer_count = len(answer_reviewers)
        multi_count = sum(len(value) >= 2 for value in answer_reviewers.values())
        checks = {
            "minimum_unique_answers": answer_count >= min_answers,
            "minimum_distinct_reviewers": len(reviewers) >= min_reviewers,
            "minimum_topic_coverage": len(topics) >= min_topics,
            "minimum_answers_with_multiple_reviewers": multi_count >= min_multi_reviewed_answers,
        }
        results.append({
            "language_id": language_id,
            "language_names": sorted(names),
            "unique_answers": answer_count,
            "rating_records": len(items),
            "distinct_reviewers": len(reviewers),
            "topic_count": len(topics),
            "topics": sorted(topics),
            "answers_with_multiple_reviewers": multi_count,
            "checks": checks,
            "sample_coverage_status": "sample_coverage_thresholds_met" if all(checks.values()) else "insufficient_sample_coverage",
        })

    return {
        "schema_version": 1,
        "purpose": "Per-language evaluation sample coverage audit",
        "thresholds": {
            "minimum_unique_answers": min_answers,
            "minimum_distinct_reviewers": min_reviewers,
            "minimum_topics": min_topics,
            "minimum_answers_with_multiple_reviewers": min_multi_reviewed_answers,
        },
        "languages": results,
        "interpretation": {
            "sample_coverage_thresholds_met_means": "Only that the configured structural sample-count thresholds were met.",
            "does_not_mean": [
                "The model understands or supports this language.",
                "Answers are factually correct, fluent, culturally appropriate, or safe.",
                "The reviewers are qualified, independent, or unbiased.",
                "The language is ready for production or release.",
            ],
            "next_required_steps": [
                "Have qualified fluent reviewers inspect answers using a shared rubric.",
                "Review correctness, language quality, clarity, safety, and cultural context separately.",
                "Inspect per-topic results and reviewer disagreement; do not rely on aggregate averages alone.",
                "Use a genuinely held-out, rights-cleared evaluation set and document limitations.",
            ],
        },
    }


def positive_int(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a positive integer") from exc
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="Validated human-rating JSONL")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    parser.add_argument("--min-answers", type=positive_int, default=30)
    parser.add_argument("--min-reviewers", type=positive_int, default=2)
    parser.add_argument("--min-topics", type=positive_int, default=3)
    parser.add_argument("--min-multi-reviewed-answers", type=positive_int, default=10)
    args = parser.parse_args()
    try:
        rows, errors = load_ratings(args.data)
    except (OSError, UnicodeError) as exc:
        print(f"Could not read input: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("Human-rating validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    report = build_report(rows, args.min_answers, args.min_reviewers, args.min_topics, args.min_multi_reviewed_answers)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
