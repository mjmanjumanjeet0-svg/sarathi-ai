"""Summarize human ratings of Sarathi answers by language, topic, and reviewer agreement.

Input is UTF-8 JSONL. This tool aggregates human-entered ratings; it does not
automatically judge answer correctness.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

SCORE_FIELDS = ("correctness_score", "language_quality_score", "clarity_score")
REQUIRED = (
    "id", "answer_id", "topic", "language", "language_id", "question",
    "reference_answer", "generated_answer", "source_name",
    "source_url_or_location", "license_or_permission", "review_status", "reviewer",
)


def load_ratings(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    seen_ids: set[str] = set()
    seen_answer_reviewers: set[tuple[str, str]] = set()
    answer_content: dict[str, tuple[str, str, str, str, str, str]] = {}
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"line {line_no}: invalid JSON ({exc.msg})")
            continue
        if not isinstance(item, dict):
            errors.append(f"line {line_no}: each record must be a JSON object")
            continue
        missing = [key for key in REQUIRED if not isinstance(item.get(key), str) or not item[key].strip()]
        if missing:
            errors.append(f"line {line_no}: missing/empty fields: {', '.join(missing)}")
            continue
        if item["review_status"] != "reviewed":
            errors.append(f"line {line_no}: review_status must be 'reviewed'")
        if item["id"] in seen_ids:
            errors.append(f"line {line_no}: duplicate rating id '{item['id']}'")
        seen_ids.add(item["id"])
        pair = (item["answer_id"], item["reviewer"])
        if pair in seen_answer_reviewers:
            errors.append(f"line {line_no}: reviewer '{item['reviewer']}' rated answer_id '{item['answer_id']}' more than once")
        seen_answer_reviewers.add(pair)
        identity = tuple(item[key] for key in (
            "topic", "language", "language_id", "question", "reference_answer", "generated_answer"
        ))
        previous = answer_content.setdefault(item["answer_id"], identity)
        if previous != identity:
            errors.append(f"line {line_no}: answer_id '{item['answer_id']}' has inconsistent question/answer metadata")
        for field in SCORE_FIELDS:
            score = item.get(field)
            if isinstance(score, bool) or not isinstance(score, int) or score not in (0, 1, 2):
                errors.append(f"line {line_no}: {field} must be an integer 0, 1, or 2")
        rows.append(item)
    if not rows:
        errors.append("ratings file contains no records")
    return rows, errors


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    by_answer: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        groups[(row["language_id"], row["language"], row["topic"])].append(row)
        by_answer[row["answer_id"]].append(row)

    def stats(items: list[dict[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {"rating_count": len(items)}
        for field in SCORE_FIELDS:
            result[field] = round(sum(row[field] for row in items) / len(items), 3)
        result["all_dimensions_at_least_1_rate_pct"] = round(
            100 * sum(all(row[field] >= 1 for field in SCORE_FIELDS) for row in items) / len(items), 1
        )
        return result

    by_language: dict[str, list[dict[str, Any]]] = defaultdict(list)
    language_answers: dict[str, dict[str, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for row in rows:
        by_language[row['language_id']].append(row)
        language_answers[row['language_id']][row['answer_id']].append(row)

    language_summaries = []
    for language_id, language_rows in sorted(by_language.items()):
        answer_groups = language_answers[language_id]
        pair_count = sum(len(group) * (len(group) - 1) // 2 for group in answer_groups.values())
        agreement = {}
        for field in SCORE_FIELDS:
            matches = sum(int(left[field] == right[field]) for group in answer_groups.values() for left, right in combinations(group, 2))
            agreement[field] = {
                'reviewer_pairs_compared': pair_count,
                'exact_agreement_rate_pct': round(100 * matches / pair_count, 1) if pair_count else None,
                'status': 'measured' if pair_count else 'insufficient_multiple_reviewers',
            }
        language_summaries.append({
            'language_id': language_id,
            'language': sorted({row['language'] for row in language_rows}),
            **stats(language_rows),
            'answers_reviewed': len(answer_groups),
            'answers_with_multiple_reviewers': sum(len(group) >= 2 for group in answer_groups.values()),
            'reviewers': len({row['reviewer'] for row in language_rows}),
            'topic_count': len({row['topic'] for row in language_rows}),
            'topics': sorted({row['topic'] for row in language_rows}),
            'reviewer_agreement': agreement,
        })
    pairwise: dict[str, dict[str, Any]] = {}
    for field in SCORE_FIELDS:
        compared_pairs = 0
        exact_matches = 0
        compared_answers = 0
        for answer_rows in by_answer.values():
            if len(answer_rows) < 2:
                continue
            compared_answers += 1
            for left, right in combinations(answer_rows, 2):
                compared_pairs += 1
                exact_matches += int(left[field] == right[field])
        pairwise[field] = {
            "answers_with_multiple_reviewers": compared_answers,
            "reviewer_pairs_compared": compared_pairs,
            "exact_agreement_rate_pct": round(100 * exact_matches / compared_pairs, 1) if compared_pairs else None,
            "status": "measured" if compared_pairs else "insufficient_multiple_reviewers",
        }

    return {
        "overall": {
            **stats(rows),
            "answers_reviewed": len(by_answer),
            "answers_with_multiple_reviewers": sum(len(items) >= 2 for items in by_answer.values()),
            "reviewers": len({row["reviewer"] for row in rows}),
        },
        "reviewer_agreement": {
            "method": "Pairwise exact agreement on the 0-2 human score for each answer; each reviewer pair is counted once per answer.",
            "by_dimension": pairwise,
            "limitations": [
                "Agreement measures consistency, not whether a rating is correct.",
                "A null agreement rate means no answer had ratings from at least two reviewers.",
                "Small reviewer samples produce unstable agreement estimates.",
            ],
        },
        "by_language": language_summaries,
        "groups": [
            {
                "language_id": language_id,
                "language": language,
                "topic": topic,
                **stats(items),
            }
            for (language_id, language, topic), items in sorted(groups.items())
        ],
        "score_scale": {
            "0": "not acceptable",
            "1": "partly acceptable / needs improvement",
            "2": "acceptable",
        },
        "limitations": [
            "Scores are human ratings, not automatic truth verification.",
            "Results are meaningful only if reviewers are qualified and apply a consistent rubric.",
            "Small samples are unstable; always report rating_count with every score.",
            "This report does not establish general intelligence or support for an entire language.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="Human-reviewed answer ratings JSONL")
    parser.add_argument("--output", type=Path, help="Optional path for a JSON report")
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
    report = summarize(rows)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
