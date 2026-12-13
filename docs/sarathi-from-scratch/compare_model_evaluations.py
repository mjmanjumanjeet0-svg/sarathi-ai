"""Compare two human-rated Sarathi model versions on paired answers.

Both JSONL files must use the same answer_id for the same held-out question,
language, topic, reference answer, and reviewer. This reports rating changes;
it does not establish statistical significance or model capability.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from evaluate_human_ratings import SCORE_FIELDS, load_ratings


IDENTITY_FIELDS = ("topic", "language", "language_id", "question", "reference_answer")
DIMENSIONS = SCORE_FIELDS


def _index(rows: list[dict[str, Any]]) -> dict[tuple[str, str], dict[str, Any]]:
    indexed: dict[tuple[str, str], dict[str, Any]] = {}
    for row in rows:
        key = (row["answer_id"], row["reviewer"])
        if key in indexed:
            raise ValueError(f"duplicate answer/reviewer pair: {key}")
        indexed[key] = row
    return indexed


def compare(
    baseline_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
    baseline_name: str = "baseline",
    candidate_name: str = "candidate",
) -> dict[str, Any]:
    if not baseline_name.strip() or not candidate_name.strip() or baseline_name == candidate_name:
        raise ValueError("model version names must be non-empty and different")
    baseline = _index(baseline_rows)
    candidate = _index(candidate_rows)
    common_keys = sorted(set(baseline) & set(candidate))
    mismatches = []
    paired = []
    for key in common_keys:
        left, right = baseline[key], candidate[key]
        different = [field for field in IDENTITY_FIELDS if left[field] != right[field]]
        if different:
            mismatches.append({"answer_id": key[0], "reviewer": key[1], "different_fields": different})
            continue
        paired.append((left, right))
    if not paired:
        raise ValueError("no comparable answer/reviewer pairs with matching question and reference metadata")

    def summarize_pairs(pairs: list[tuple[dict[str, Any], dict[str, Any]]]) -> dict[str, Any]:
        result = {}
        for field in DIMENSIONS:
            deltas = [right[field] - left[field] for left, right in pairs]
            result[field] = {
                "baseline_mean": round(sum(left[field] for left, _ in pairs) / len(pairs), 3),
                "candidate_mean": round(sum(right[field] for _, right in pairs) / len(pairs), 3),
                "mean_change": round(sum(deltas) / len(deltas), 3),
                "improved_pairs": sum(delta > 0 for delta in deltas),
                "unchanged_pairs": sum(delta == 0 for delta in deltas),
                "declined_pairs": sum(delta < 0 for delta in deltas),
            }
        return result

    grouped: dict[tuple[str, str], list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    by_language: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    by_reviewer: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    by_answer: dict[str, list[tuple[dict[str, Any], dict[str, Any]]]] = defaultdict(list)
    for left, right in paired:
        by_language[left["language_id"]].append((left, right))
        grouped[(left["language_id"], left["topic"])].append((left, right))
        by_reviewer[left["reviewer"]].append((left, right))
        by_answer[left["answer_id"]].append((left, right))

    return {
        "schema_version": 1,
        "baseline_model_version": baseline_name,
        "candidate_model_version": candidate_name,
        "paired_rating_count": len(paired),
        "baseline_unpaired_rating_count": len(set(baseline) - set(candidate)),
        "candidate_unpaired_rating_count": len(set(candidate) - set(baseline)),
        "metadata_mismatch_count": len(mismatches),
        "metadata_mismatches": mismatches,
        "overall": summarize_pairs(paired),
        "by_language": [
            {"language_id": language_id, "paired_rating_count": len(items), **summarize_pairs(items)}
            for language_id, items in sorted(by_language.items())
        ],
        "by_language_and_topic": [
            {"language_id": language_id, "topic": topic, "paired_rating_count": len(items), **summarize_pairs(items)}
            for (language_id, topic), items in sorted(grouped.items())
        ],
        "by_reviewer": [
            {"reviewer": reviewer, "paired_rating_count": len(items), **summarize_pairs(items)}
            for reviewer, items in sorted(by_reviewer.items())
        ],
        "by_answer": [
            {"answer_id": answer_id, "paired_rating_count": len(items), **summarize_pairs(items)}
            for answer_id, items in sorted(by_answer.items())
        ],
        "interpretation": {
            "positive_mean_change": "Candidate received higher average human scores on the paired ratings.",
            "negative_mean_change": "Candidate received lower average human scores on the paired ratings.",
            "limitations": [
                "This is a descriptive paired comparison, not a statistical significance test.",
                "Results depend on reviewer qualifications, consistency, blinding, and the shared rubric.",
                "Unpaired records and metadata mismatches are excluded from score deltas.",
                "The report does not establish factuality, general intelligence, safety, or release readiness.",
                "Use the same held-out questions, reference answers, reviewers, and review conditions for a fair comparison.",
            ],
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--baseline-name", default="baseline")
    parser.add_argument("--candidate-name", default="candidate")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        baseline_rows, baseline_errors = load_ratings(args.baseline)
        candidate_rows, candidate_errors = load_ratings(args.candidate)
    except (OSError, UnicodeError) as exc:
        print(f"Could not read rating data: {exc}", file=sys.stderr)
        return 2
    errors = [f"baseline: {item}" for item in baseline_errors] + [f"candidate: {item}" for item in candidate_errors]
    if errors:
        print("Human-rating validation failed:")
        for error in errors:
            print("- " + error)
        return 1
    try:
        report = compare(baseline_rows, candidate_rows, args.baseline_name, args.candidate_name)
    except ValueError as exc:
        print(f"Cannot compare model versions: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
