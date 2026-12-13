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
    language_catalog: Path | None = None,
) -> dict[str, Any]:
    thresholds = (min_answers, min_reviewers, min_topics, min_multi_reviewed_answers)
    if any(type(value) is not int or value < 1 for value in thresholds):
        raise ValueError("all minimum thresholds must be positive integers")
    catalog_languages: dict[str, dict[str, Any]] = {}
    if language_catalog is not None:
        try:
            catalog = json.loads(language_catalog.read_text(encoding="utf-8"))
            entries = catalog.get("languages") if isinstance(catalog, dict) else None
            if not isinstance(entries, list):
                raise ValueError("language catalog must contain a languages list")
            for entry in entries:
                if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"].strip():
                    raise ValueError("every language catalog entry must have a non-empty string id")
                language_id = entry["id"]
                if language_id in catalog_languages:
                    raise ValueError(f"duplicate language id in catalog: {language_id}")
                catalog_languages[language_id] = entry
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError(f"could not read language catalog: {exc}") from exc
    languages: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        languages[row["language_id"]].append(row)

    unknown_ids = sorted(set(languages) - set(catalog_languages)) if language_catalog is not None else []
    if unknown_ids:
        raise ValueError("rating data contains language IDs absent from catalog: " + ", ".join(unknown_ids))
    if catalog_languages:
        for language_id in catalog_languages:
            languages.setdefault(language_id, [])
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
            "language_names": sorted(names) if names else ([catalog_languages[language_id].get("name", language_id)] if language_id in catalog_languages else []),
            "unique_answers": answer_count,
            "rating_records": len(items),
            "distinct_reviewers": len(reviewers),
            "topic_count": len(topics),
            "topics": sorted(topics),
            "answers_with_multiple_reviewers": multi_count,
            "checks": checks,
            "sample_coverage_status": "sample_coverage_thresholds_met" if all(checks.values()) else "no_evaluation_samples" if not items else "insufficient_sample_coverage",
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
        "catalog_language_count": len(catalog_languages) if language_catalog is not None else None,
        "languages_with_any_ratings": sum(bool(items) for items in languages.values()),
        "languages_without_ratings": sorted(language_id for language_id, items in languages.items() if not items),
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
    parser.add_argument("--language-catalog", type=Path, help="Include every catalog language, including languages with zero ratings")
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
    try:
        report = build_report(rows, args.min_answers, args.min_reviewers, args.min_topics, args.min_multi_reviewed_answers, args.language_catalog)
    except (OSError, ValueError) as exc:
        print(f"Could not build language coverage report: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
