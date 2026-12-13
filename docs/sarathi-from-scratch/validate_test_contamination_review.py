"""Validate human review records for semantic/translation test-set contamination.

This tool validates reviewer evidence; it does not discover semantic duplicates.
A missing, incomplete, uncertain, or confirmed-overlap review blocks readiness.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def load_register(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read review register: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Review register must be a JSON object.")
    if data.get("schema_version") != 1 or data.get("record_type") != "sarathi_test_contamination_review":
        raise ValueError("Unsupported review register schema or record_type.")
    if data.get("status") != "completed":
        raise ValueError("Review register status must be completed; template/pending registers cannot pass.")
    reviews = data.get("reviews")
    if not isinstance(reviews, list):
        raise ValueError("reviews must be an array.")
    return data


def load_candidate_inventory(path: Path) -> dict[str, Any]:
    """Load a declared candidate-pair inventory; this does not discover candidates."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read candidate inventory: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError("Candidate inventory must be a JSON object.")
    if data.get("schema_version") != 1 or data.get("record_type") != "sarathi_test_contamination_candidate_inventory":
        raise ValueError("Unsupported candidate inventory schema or record_type.")
    if data.get("status") != "complete":
        raise ValueError("Candidate inventory status must be complete; pending inventories cannot pass.")
    if data.get("inventory_completeness") != "partial_methods_only":
        raise ValueError("Candidate inventory must declare inventory_completeness=partial_methods_only; exhaustive completeness is not established.")
    limitations = data.get("discovery_limitations")
    if (not isinstance(limitations, list) or not limitations
            or any(not isinstance(item, str) or not item.strip() for item in limitations)):
        raise ValueError("Candidate inventory requires non-empty discovery_limitations strings.")
    for key in ("test_set_revision", "source_set_revision", "discovery_method", "discovery_run_reference"):
        if not isinstance(data.get(key), str) or not data[key].strip():
            raise ValueError(f"Candidate inventory requires non-empty {key}.")
    pairs = data.get("candidate_pairs")
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("Candidate inventory must contain at least one candidate pair.")
    seen: set[str] = set()
    required = ("review_id", "test_case_ref", "test_language_id", "candidate_source_ref",
                "source_language_id", "source_split", "review_type")
    for index, pair in enumerate(pairs):
        if not isinstance(pair, dict):
            raise ValueError(f"Candidate pair {index} must be an object.")
        for key in required:
            if not isinstance(pair.get(key), str) or not pair[key].strip():
                raise ValueError(f"Candidate pair {index} requires non-empty {key}.")
        if pair["review_id"] in seen:
            raise ValueError(f"Duplicate candidate inventory review_id: {pair['review_id']}")
        seen.add(pair["review_id"])
        if pair["source_split"] not in {"train", "validation"}:
            raise ValueError(f"Candidate pair {pair['review_id']} source_split must be train or validation.")
        if pair["review_type"] not in {"paraphrase", "translation", "semantic", "preprocessing", "other"}:
            raise ValueError(f"Candidate pair {pair['review_id']} has invalid review_type.")
    return data


def validate_inventory_coverage(inventory: dict[str, Any], register: dict[str, Any]) -> dict[str, Any]:
    pairs = inventory["candidate_pairs"]
    expected = {item["review_id"]: item for item in pairs}
    actual = {item.get("review_id"): item for item in register.get("reviews", []) if isinstance(item, dict)}
    missing = sorted(set(expected) - set(actual))
    unexpected = sorted(set(actual) - set(expected))
    mismatched = []
    fields = ("test_case_ref", "test_language_id", "candidate_source_ref",
              "source_language_id", "source_split", "review_type")
    for review_id in sorted(set(expected) & set(actual)):
        if any(expected[review_id].get(field) != actual[review_id].get(field) for field in fields):
            mismatched.append(review_id)
    return {"status": "blocked" if missing or unexpected or mismatched else "coverage_matches_inventory",
            "inventory_pair_count": len(expected), "review_record_count": len(actual),
            "missing_review_ids": missing, "unexpected_review_ids": unexpected,
            "pair_mismatch_review_ids": mismatched,
            "discovery_completeness_independently_verified": False}



def validate_register(data: dict[str, Any], expected_review_ids: set[str] | None = None) -> dict[str, Any]:
    if data.get("schema_version") != 1 or data.get("record_type") != "sarathi_test_contamination_review":
        raise ValueError("Unsupported review register schema or record_type.")
    if data.get("status") != "completed":
        raise ValueError("Review register status must be completed; template/pending registers cannot pass.")
    reviews = data.get("reviews")
    findings: list[dict[str, str]] = []
    seen: set[str] = set()
    allowed_types = {"paraphrase", "translation", "semantic", "preprocessing", "other"}
    allowed_decisions = {"confirmed_overlap", "not_duplicate", "uncertain", "pending"}

    if not reviews:
        findings.append({"review_id": "register", "status": "blocked", "reason": "no_review_records"})

    for index, item in enumerate(reviews):
        label = f"record_{index}"
        if not isinstance(item, dict):
            findings.append({"review_id": label, "status": "blocked", "reason": "record_not_object"})
            continue
        review_id = item.get("review_id")
        if isinstance(review_id, str) and review_id.strip():
            label = review_id
            if review_id in seen:
                findings.append({"review_id": label, "status": "blocked", "reason": "duplicate_review_id"})
                continue
            seen.add(review_id)

        required_strings = (
            "review_id", "test_case_ref", "test_language_id", "candidate_source_ref",
            "source_language_id", "source_split", "review_type", "decision",
            "reviewed_on", "rationale", "evidence_reference",
        )
        missing = [key for key in required_strings if not isinstance(item.get(key), str) or not item[key].strip()]
        if missing:
            findings.append({"review_id": label, "status": "blocked", "reason": "missing:" + ",".join(missing)})
            continue
        if item["source_split"] not in {"train", "validation"}:
            findings.append({"review_id": label, "status": "blocked", "reason": "source_split_must_be_train_or_validation"})
            continue
        if item["review_type"] not in allowed_types:
            findings.append({"review_id": label, "status": "blocked", "reason": "invalid_review_type"})
            continue
        if item["decision"] not in allowed_decisions:
            findings.append({"review_id": label, "status": "blocked", "reason": "invalid_decision"})
            continue
        try:
            parsed_date = dt.date.fromisoformat(item["reviewed_on"])
            if parsed_date.isoformat() != item["reviewed_on"]:
                raise ValueError
        except ValueError:
            findings.append({"review_id": label, "status": "blocked", "reason": "reviewed_on_must_be_YYYY-MM-DD"})
            continue

        reviewers = item.get("reviewers")
        if not isinstance(reviewers, list) or len(reviewers) < 2:
            findings.append({"review_id": label, "status": "blocked", "reason": "two_independent_reviewers_required"})
            continue
        reviewer_refs = []
        reviewer_valid = True
        for reviewer in reviewers:
            if not isinstance(reviewer, dict):
                reviewer_valid = False
                break
            ref = reviewer.get("reviewer_reference")
            if not isinstance(ref, str) or not ref.strip() or reviewer.get("fluent_in_test_language") is not True or reviewer.get("fluent_in_source_language") is not True:
                reviewer_valid = False
                break
            reviewer_refs.append(ref)
        if not reviewer_valid or len(set(reviewer_refs)) < 2:
            findings.append({"review_id": label, "status": "blocked", "reason": "reviewers_must_be_distinct_and_fluent_in_both_languages"})
            continue
        if item["decision"] == "not_duplicate":
            if not item.get("adjudication_reference") or not isinstance(item["adjudication_reference"], str):
                findings.append({"review_id": label, "status": "blocked", "reason": "independent_adjudication_reference_required"})
                continue
            if not item.get("rationale", "").strip() or not item.get("evidence_reference", "").strip():
                findings.append({"review_id": label, "status": "blocked", "reason": "rationale_and_evidence_required"})
                continue
            findings.append({"review_id": label, "status": "cleared", "reason": "two_fluent_reviewers_and_adjudication_recorded"})
        else:
            findings.append({"review_id": label, "status": "blocked", "reason": "decision_requires_hold:" + item["decision"]})

    if expected_review_ids is not None:
        missing_ids = sorted(expected_review_ids - seen)
        for missing_id in missing_ids:
            findings.append({"review_id": missing_id, "status": "blocked", "reason": "expected_review_record_missing"})

    blocked = [item for item in findings if item["status"] != "cleared"]
    return {
        "schema_version": 1,
        "report_type": "human_test_contamination_review",
        "status": "blocked" if blocked else "review_complete_no_confirmed_overlap",
        "review_count": len(reviews),
        "cleared_count": sum(item["status"] == "cleared" for item in findings),
        "blocked_count": len(blocked),
        "findings": findings,
        "limitations": [
            "This validates supplied human review records; it does not discover semantic, paraphrase, or translation duplicates.",
            "Candidate discovery and reviewer evidence must be documented separately.",
            "A clear register is not proof that no unreviewed contamination exists.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--register", required=True)
    parser.add_argument("--candidate-inventory", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    inventory = load_candidate_inventory(Path(args.candidate_inventory))
    register = load_register(Path(args.register))
    report = validate_register(register, {item["review_id"] for item in inventory["candidate_pairs"]})
    coverage = validate_inventory_coverage(inventory, register)
    report["candidate_inventory_coverage"] = coverage
    if coverage["status"] != "coverage_matches_inventory":
        report["status"] = "blocked"
        coverage_blockers = (
            len(coverage["missing_review_ids"])
            + len(coverage["unexpected_review_ids"])
            + len(coverage["pair_mismatch_review_ids"])
        )
        report["blocked_count"] += coverage_blockers
        for review_id in coverage["missing_review_ids"]:
            report["findings"].append({"review_id": review_id, "status": "blocked", "reason": "inventory_review_record_missing"})
        for review_id in coverage["unexpected_review_ids"]:
            report["findings"].append({"review_id": review_id, "status": "blocked", "reason": "review_not_in_candidate_inventory"})
        for review_id in coverage["pair_mismatch_review_ids"]:
            report["findings"].append({"review_id": review_id, "status": "blocked", "reason": "review_pair_does_not_match_inventory"})
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
