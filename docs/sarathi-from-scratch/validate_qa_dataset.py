"""Validate a question/answer evaluation JSONL without training on it."""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any


REQUIRED = (
    "id", "topic", "language", "difficulty", "question", "reference_answer",
    "source_name", "source_url_or_location", "license_or_permission",
    "author", "review_notes", "review_evidence",
)
UNKNOWN = {"", "unknown", "नहीं पता", "अज्ञात", "n/a", "na", "tbd"}
REVIEW_STATES = {"reviewed", "pending", "rejected"}
DIFFICULTY_LEVELS = {"easy", "medium", "hard"}


def normalize(value: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"\s+", " ", value).strip()).casefold()

MIN_SHARED_TOKEN_RUN = 8


def word_tokens(value: str) -> list[str]:
    """Split Unicode letters/marks/numbers without dropping Hindi combining marks."""
    tokens: list[str] = []
    current: list[str] = []
    for char in normalize(value):
        if unicodedata.category(char)[0] in {"L", "M", "N"}:
            current.append(char)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


def token_runs(value: str, size: int = MIN_SHARED_TOKEN_RUN) -> set[tuple[str, ...]]:
    tokens = word_tokens(value)
    return {
        tuple(tokens[index:index + size])
        for index in range(max(0, len(tokens) - size + 1))
    }


def shared_token_run(candidate: str, training_runs: set[tuple[str, ...]]) -> bool:
    tokens = word_tokens(candidate)
    size = MIN_SHARED_TOKEN_RUN
    return len(tokens) >= size and any(
        tuple(tokens[index:index + size]) in training_runs
        for index in range(len(tokens) - size + 1)
    )


def validate(
    path: Path,
    training_path: Path | None = None,
    topic_catalog: Path | None = None,
    language_catalog: Path | None = None,
) -> list[str]:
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
        if language_catalog is None and item["language"].strip().lower() not in {"hindi", "english", "hinglish"}:
            errors.append(f"line {line_no}: without --language-catalog, language must be Hindi, English, or Hinglish")
        if item["difficulty"].strip().lower() not in DIFFICULTY_LEVELS:
            errors.append(f"line {line_no}: difficulty must be easy, medium, or hard")
        if len(item["question"].strip()) < 8:
            errors.append(f"line {line_no}: question is too short")
        if len(item["reference_answer"].strip()) < 12:
            errors.append(f"line {line_no}: reference_answer is too short")
        status = item.get("review_status")
        if not isinstance(status, str) or status not in REVIEW_STATES:
            errors.append(f"line {line_no}: review_status must be reviewed, pending, or rejected")
        elif status != "reviewed":
            errors.append(f"line {line_no}: review_status is '{status}', only reviewed records may enter evaluation")
        author = normalize(item["author"])
        reviewer_value = item.get("reviewer", "")
        if not isinstance(reviewer_value, str):
            errors.append(f"line {line_no}: reviewer must identify the human reviewer")
        else:
            reviewer = normalize(reviewer_value)
            if reviewer in UNKNOWN:
                errors.append(f"line {line_no}: reviewer must identify the human reviewer")
            elif author == reviewer:
                errors.append(f"line {line_no}: reviewer must be different from the question author")
        for key in ("review_notes", "review_evidence"):
            if normalize(item[key]) in UNKNOWN:
                errors.append(f"line {line_no}: {key} must contain a concrete review record")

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

    if language_catalog is not None:
        try:
            catalog = json.loads(language_catalog.read_text(encoding="utf-8"))
            languages = {
                item["id"]: item for item in catalog.get("languages", [])
                if isinstance(item, dict) and isinstance(item.get("id"), str)
            }
        except (OSError, UnicodeError, json.JSONDecodeError, AttributeError) as exc:
            errors.append(f"could not read language catalog: {exc}")
            languages = {}
        if not languages:
            errors.append("language catalog contains no valid language ids")
        for row in rows:
            language_id = row.get("language_id")
            if not isinstance(language_id, str) or language_id not in languages:
                errors.append(f"record {row['id']}: language_id must match an id in the language catalog")
                continue
            expected_name = languages[language_id].get("name", "")
            if normalize(row["language"]) != normalize(expected_name):
                errors.append(
                    f"record {row['id']}: language '{row['language']}' does not match "
                    f"catalog language_id '{language_id}' ({expected_name})"
                )


    if training_path is not None:
        train_text = normalize(training_path.read_text(encoding="utf-8"))
        training_runs = token_runs(train_text)
        for row in rows:
            q = normalize(row["question"])
            a = normalize(row["reference_answer"])
            if q in train_text or a in train_text:
                errors.append(
                    f"record {row['id']}: question or reference answer appears verbatim in training text"
                )
            elif shared_token_run(q, training_runs) or shared_token_run(a, training_runs):
                errors.append(
                    f"record {row['id']}: question or reference answer shares an "
                    f"{MIN_SHARED_TOKEN_RUN}-token sequence with training text "
                    "(possible near-verbatim leakage; review manually)"
                )

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, type=Path, help="UTF-8 JSONL evaluation file")
    parser.add_argument("--training-data", type=Path, help="Optional training text checked for verbatim leakage")
    parser.add_argument("--topic-catalog", type=Path, help="Optional topic_catalog.json used to check topic IDs")
    parser.add_argument("--language-catalog", type=Path, help="Optional multilingual_catalog.json; requires language_id and human review fields")
    args = parser.parse_args()
    try:
        errors = validate(args.data, args.training_data, args.topic_catalog, args.language_catalog)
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
    print("Languages: " + ", ".join(sorted({row["language"] for row in records})))
    if args.topic_catalog is not None:
        catalog = json.loads(args.topic_catalog.read_text(encoding="utf-8"))
        topic_ids = sorted(
            item["id"] for item in catalog.get("topics", [])
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        )
    else:
        topic_ids = sorted({row["topic"] for row in records})
    print("Topics: " + ", ".join(topic_ids))
    print("Topic/difficulty counts:")
    counts = Counter((row["topic"], row["difficulty"].strip().lower()) for row in records)
    for topic in topic_ids:
        for difficulty in ("easy", "medium", "hard"):
            print(f"  {topic} / {difficulty}: {counts[(topic, difficulty)]}")
    print("Reminder: this validates structure and simple leakage only; it does not verify facts, source rights, reviewer expertise, or model answer quality.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
