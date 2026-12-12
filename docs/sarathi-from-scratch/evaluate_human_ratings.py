"""Summarize human ratings of Sarathi answers by language and topic.

Input is UTF-8 JSONL. This tool does not judge answers automatically; it only
aggregates ratings entered by human reviewers.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

SCORE_FIELDS = ("correctness_score", "language_quality_score", "clarity_score")
REQUIRED = (
    "id", "topic", "language", "language_id", "question", "reference_answer",
    "generated_answer", "source_name", "source_url_or_location",
    "license_or_permission", "review_status", "reviewer",
)


def load_ratings(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    rows: list[dict[str, Any]] = []
    errors: list[str] = []
    seen: set[str] = set()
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
        if not item["generated_answer"].strip():
            errors.append(f"line {line_no}: generated_answer is empty")
        if not item["reviewer"].strip():
            errors.append(f"line {line_no}: reviewer is required")
        if item["id"] in seen:
            errors.append(f"line {line_no}: duplicate id '{item['id']}'")
        seen.add(item["id"])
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
    for row in rows:
        groups[(row["language_id"], row["language"], row["topic"])].append(row)

    def stats(items: list[dict[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {"answers_rated": len(items)}
        for field in SCORE_FIELDS:
            result[field] = round(sum(row[field] for row in items) / len(items), 3)
        result["all_dimensions_at_least_1_rate_pct"] = round(
            100 * sum(all(row[field] >= 1 for field in SCORE_FIELDS) for row in items) / len(items), 1
        )
        return result

    return {
        "overall": stats(rows),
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
            "Small samples are unstable; always report answers_rated with every score.",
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
