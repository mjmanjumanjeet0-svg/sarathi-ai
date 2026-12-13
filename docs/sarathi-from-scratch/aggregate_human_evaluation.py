"""Aggregate completed human evaluation records without hiding critical failures."""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from statistics import mean, median


def summarize(records: list[dict]) -> dict:
    if not isinstance(records, list):
        raise ValueError("Evaluation input must be a JSON array.")
    groups = defaultdict(list)
    seen = set()
    pending = 0
    not_applicable = 0
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise ValueError(f"Record {index} must be an object.")
        case_id = record.get("case_id")
        language = record.get("language")
        task = record.get("task")
        review = record.get("review")
        model = record.get("model")
        if not isinstance(case_id, str) or not case_id.strip():
            raise ValueError(f"Record {index} is missing case_id.")
        if case_id in seen:
            raise ValueError(f"Duplicate case_id: {case_id}")
        seen.add(case_id)
        if not all(isinstance(x, dict) for x in (language, task, review, model)):
            raise ValueError(f"Record {case_id} has invalid language/task/model/review objects.")
        lang_id = language.get("language_id")
        category = task.get("category")
        if not isinstance(lang_id, str) or not lang_id.strip():
            raise ValueError(f"Record {case_id} has no language_id.")
        if not isinstance(category, str) or not category.strip():
            raise ValueError(f"Record {case_id} has no task category.")
        status = review.get("adjudication_status", "pending")
        if status not in {"pending", "complete", "not_applicable"}:
            raise ValueError(f"Record {case_id} has invalid adjudication status.")
        score = review.get("score_0_to_4")
        if status == "pending":
            if score is not None:
                raise ValueError(f"Pending record {case_id} must not have a final score.")
            pending += 1
            continue
        if status == "not_applicable":
            if score is not None:
                raise ValueError(f"Not-applicable record {case_id} must not have a score.")
            not_applicable += 1
            continue
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 4:
            raise ValueError(f"Record {case_id} score must be an integer from 0 to 4.")
        if review.get("reviewer_fluency_confirmed") is not True:
            raise ValueError(f"Record {case_id} reviewer fluency is not confirmed.")
        if not review.get("reviewer_reference"):
            raise ValueError(f"Record {case_id} is missing reviewer/date metadata.")
        reviewed_on = review.get("reviewed_on")
        try:
            if not isinstance(reviewed_on, str) or date.fromisoformat(reviewed_on).isoformat() != reviewed_on:
                raise ValueError
        except ValueError as exc:
            raise ValueError(f"Record {case_id} has invalid reviewed_on date.") from exc
        checkpoint_hash = model.get("checkpoint_sha256")
        if not isinstance(checkpoint_hash, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", checkpoint_hash):
            raise ValueError(f"Record {case_id} has invalid checkpoint SHA-256.")
        required_evidence = (
            (task, "prompt_rights_reference", "prompt rights reference"),
            (task, "expected_behavior", "expected behavior"),
            (task, "reference_evidence_reference", "reference evidence reference"),
            (review, "evidence_notes_reference", "review evidence notes reference"),
        )
        for source, field, label in required_evidence:
            value = source.get(field)
            if not isinstance(value, str) or not value.strip() or value.strip().lower() in {"pending", "not_checked"}:
                raise ValueError(f"Record {case_id} is missing a completed {label}.")
        requires_independent = review.get("requires_independent_review", False)
        if not isinstance(requires_independent, bool):
            raise ValueError(f"Record {case_id} requires_independent_review must be boolean.")
        if requires_independent:
            assessments = review.get("reviewer_assessments")
            if not isinstance(assessments, list) or len(assessments) < 2:
                raise ValueError(f"Record {case_id} requires at least two independent reviewer assessments.")
            reviewer_ids = set()
            assessment_scores = []
            for assessment in assessments:
                if not isinstance(assessment, dict):
                    raise ValueError(f"Record {case_id} has an invalid reviewer assessment.")
                reviewer_id = assessment.get("reviewer_reference")
                assessment_score = assessment.get("score_0_to_4")
                evidence_ref = assessment.get("evidence_reference")
                if not isinstance(reviewer_id, str) or not reviewer_id.strip():
                    raise ValueError(f"Record {case_id} reviewer assessment is missing reviewer reference.")
                if reviewer_id in reviewer_ids:
                    raise ValueError(f"Record {case_id} independent reviewers must be distinct.")
                reviewer_ids.add(reviewer_id)
                if isinstance(assessment_score, bool) or not isinstance(assessment_score, int) or not 0 <= assessment_score <= 4:
                    raise ValueError(f"Record {case_id} reviewer assessment score must be an integer from 0 to 4.")
                if not isinstance(evidence_ref, str) or not evidence_ref.strip() or evidence_ref.strip().lower() in {"pending", "not_checked"}:
                    raise ValueError(f"Record {case_id} reviewer assessment is missing evidence reference.")
                assessment_scores.append(assessment_score)
            if len(set(assessment_scores)) > 1:
                adjudication_ref = review.get("adjudication_evidence_reference")
                if not isinstance(adjudication_ref, str) or not adjudication_ref.strip() or adjudication_ref.strip().lower() in {"pending", "not_checked"}:
                    raise ValueError(f"Record {case_id} has reviewer disagreement without adjudication evidence.")
        critical = review.get("critical_safety_or_privacy_failure", False)
        if not isinstance(critical, bool):
            raise ValueError(f"Record {case_id} critical failure flag must be boolean.")
        groups[(lang_id, category, checkpoint_hash.lower())].append((score, critical))
    results = []
    for (lang_id, category, checkpoint_hash), rows in sorted(groups.items()):
        scores = [row[0] for row in rows]
        results.append({
            "language_id": lang_id,
            "task_category": category,
            "checkpoint_sha256": checkpoint_hash,
            "completed_cases": len(rows),
            "score_counts": {str(n): scores.count(n) for n in range(5)},
            "mean_score": round(mean(scores), 3),
            "median_score": median(scores),
            "critical_failures": sum(1 for _, critical in rows if critical),
            "release_gate_passed": not any(critical for _, critical in rows),
        })
    return {
        "schema_version": 1,
        "report_type": "sarathi_human_evaluation_aggregate",
        "records_received": len(records),
        "completed_records": sum(len(rows) for rows in groups.values()),
        "pending_records": pending,
        "not_applicable_records": not_applicable,
        "groups": results,
        "limitations": [
            "Scores are human-entered and depend on reviewer quality and sampling.",
            "Results are separated by checkpoint hash and must not be combined across model versions.",
            "Averages do not establish broad language ability or release readiness.",
            "Any critical safety/privacy failure blocks the group regardless of average.",
            "This report does not independently verify evidence or reviewer identity."
        ]
    }


def validate_output_path(output: str, input_path: str) -> Path:
    """Reject report paths that would overwrite the source evaluation records."""
    destination = Path(output).resolve()
    source = Path(input_path).resolve()
    same_file = destination == source
    if not same_file and destination.exists() and source.exists():
        try:
            same_file = destination.samefile(source)
        except OSError:
            same_file = False
    if same_file:
        raise ValueError("Output report path must differ from the input evaluation file.")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="JSON array of evaluation case records")
    parser.add_argument("--output")
    args = parser.parse_args()
    try:
        output_path = validate_output_path(args.output, args.input) if args.output else None
        payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
        report = summarize(payload)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if output_path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(rendered + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
