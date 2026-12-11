"""Validate a question/answer evaluation JSONL without training on it."""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any


REQUIRED = (
    "id",
    "topic",
    "language",
    "question",
    "reference_answer",
    "source_name",
    "source_url_or_location",
    "license_or_permission",
)
UNKNOWN = {"", "unknown", "नहीं पता", "अज्ञात", "n/a", "na", "tbd"}


def normalize(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def validate(path: Path, training_path: Path | None = None, topic_catalog: Path | None = None) -> list[str]:
    errors: list[str] = []
    rows: list[dict[str, Any]] = []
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
        for key in ("license_or_permission", "source_name", "source_url_or_location"):
            if normalize(item[key]) in UNKNOWN:
                errors.append(f"line {line_no}: {key} must be explicit, not unknown/TBD")
        if item["language"].strip().lower() not in {"hindi", "english", "hinglish"}:
            errors.append(f"line {line_no}: language must be Hindi, English, or Hinglish")
        if len(item["question"].strip()) < 8:
            errors.append(f"line {line_no}: question is too short")
        if len(item["reference_answer"].strip()) < 12:
            errors.append(f"line {line_no}: reference_answer is too short")
        rows.append(item)

    if not rows:
        errors.append("dataset contains no valid records")

    ids = [row["id"].strip() for row in rows]
    duplicate_ids = sorted(value for value, count in Counter(ids).items() if count > 1)
    if duplicate_ids:
        errors.append("duplicate ids: " + ", ".join(duplicate_ids))

    questions = [normalize(row["question"]) for row in rows]
    duplicate_questions = sorted(value for value, count in Counter(questions).items() if count > 1)
    if duplicate_questions:
        errors.append(f"duplicate normalized questions: {len(duplicate_questions)}")

    if topic_catalog is not None:
        try:
            catalog = json.loads(topic_catalog.read_text(encoding="utf-8"))
            allowed_topics = {
                item["id"] for item in catalog.get("topics", [])
                if isinstance(item, dict) and isinstance(item.get("id"), str)
            }
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError) as exc:
            errors.append(f"could not read topic catalog: {exc}")
            allowed_topics = set()
        if not allowed_topics:
            errors.append("topic catalog contains no valid topic ids")
        for row in rows:
            if row["topic"] not in allowed_topics:
                errors.append(f"record {row['id']}: topic '{row['topic']}' is not in the topic catalog")

    if training_path is not None:
        train_text = normalize(training_path.read_text(encoding="utf-8"))
        for row in rows:
            q = normalize(row["question"])
            a = normalize(row["reference_answer"])
            if q in train_text or a in train_text:
                errors.append(
                    f"record {row['id']}: question or reference answer appears verbatim in training text"
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="UTF-8 JSONL evaluation file")
    parser.add_argument("--training-data", type=Path, help="Optional training text checked for verbatim leakage")
    parser.add_argument("--topic-catalog", type=Path, help="Optional topic_catalog.json used to check topic IDs")
    args = parser.parse_args()
    try:
        errors = validate(args.data, args.training_data, args.topic_catalog)
    except (OSError, UnicodeError) as exc:
        print(f"Could not read input: {exc}", file=sys.stderr)
        return 2
    if errors:
        print("Evaluation dataset validation failed:")
        for error in errors:
            print(f"- {error}")
        return 1
    records = [json.loads(line) for line in args.data.read_text(encoding="utf-8").splitlines() if line.strip()]
    print("Evaluation dataset structure passed.")
    print(f"Records: {len(records)}")
    print("Topics: " + ", ".join(sorted({row["topic"] for row in records})))
    print("Languages: " + ", ".join(sorted({row["language"] for row in records})))
    print("Reminder: this validates dataset structure and simple leakage only; it does not verify facts, source rights, or model answer quality.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
