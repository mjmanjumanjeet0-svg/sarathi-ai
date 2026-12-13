"""Audit dataset provenance and human approval before Sarathi training.

This tool checks metadata completeness and file integrity. It does not verify
copyright ownership, interpret licenses, or replace legal/human review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
REQUIRED_FIELDS = (
    "dataset_id", "language_id", "language_name", "source_title", "publisher",
    "source_url", "license_id", "license_url", "rights_basis", "collected_on",
    "file", "sha256", "approval",
)
RIGHTS_BASES = {"open_license", "explicit_permission", "public_domain", "other_reviewed"}
APPROVAL_STATES = {"pending", "approved", "rejected"}
APPROVAL_SCOPES = {"model_training", "model_evaluation"}


def is_https_url(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    parsed = urlparse(value)
    return parsed.scheme == "https" and bool(parsed.netloc)


def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def load_manifest(path: Path) -> list[dict[str, Any]]:
    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_json_keys
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read provenance manifest: {exc}") from exc
    if (not isinstance(payload, dict)
            or type(payload.get("schema_version")) is not int
            or payload.get("schema_version") != 1):
        raise ValueError("Manifest must be an object with schema_version 1.")
    entries = payload.get("datasets")
    if not isinstance(entries, list) or not entries:
        raise ValueError("Manifest datasets must be a non-empty array.")
    seen: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"Dataset entry {index} must be an object.")
        allowed_fields = set(REQUIRED_FIELDS) | {"language_review"}
        unexpected = sorted(set(entry) - allowed_fields)
        if unexpected:
            raise ValueError(
                f"Dataset entry {index} has unsupported fields: {', '.join(unexpected)}"
            )
        missing = [field for field in REQUIRED_FIELDS if field not in entry]
        if missing:
            raise ValueError(f"Dataset entry {index} missing fields: {', '.join(missing)}")
        dataset_id = entry["dataset_id"]
        if not isinstance(dataset_id, str) or not dataset_id.strip() or dataset_id != dataset_id.strip():
            raise ValueError(f"Dataset entry {index} has invalid dataset_id; use a non-empty trimmed identifier.")
        if dataset_id in seen:
            raise ValueError(f"Duplicate dataset_id: {dataset_id}")
        seen.add(dataset_id)
        for field in REQUIRED_FIELDS[:-1]:
            if not isinstance(entry[field], str) or not entry[field].strip():
                raise ValueError(f"{dataset_id}: {field} must be a non-empty string.")
        for field in ("language_id",):
            if entry[field] != entry[field].strip():
                raise ValueError(f"{dataset_id}: {field} must not contain leading or trailing whitespace.")
        if not is_https_url(entry["source_url"]) or not is_https_url(entry["license_url"]):
            raise ValueError(f"{dataset_id}: source_url and license_url must use HTTPS.")
        if not isinstance(entry["rights_basis"], str) or entry["rights_basis"] not in RIGHTS_BASES:
            raise ValueError(f"{dataset_id}: unsupported rights_basis.")
        if not SHA256_RE.fullmatch(entry["sha256"]):
            raise ValueError(f"{dataset_id}: sha256 must be 64 lowercase hexadecimal characters.")
        def valid_iso_date(value: Any) -> bool:
            if not isinstance(value, str):
                return False
            try:
                return date.fromisoformat(value).isoformat() == value
            except ValueError:
                return False

        if not valid_iso_date(entry["collected_on"]):
            raise ValueError(f"{dataset_id}: collected_on must be YYYY-MM-DD.")
        collected_date = date.fromisoformat(entry["collected_on"])
        approval = entry["approval"]
        approval_allowed = {"status", "reviewer", "reviewed_on", "evidence_reference", "scope"}
        if isinstance(approval, dict):
            unexpected_approval = sorted(set(approval) - approval_allowed)
            if unexpected_approval:
                raise ValueError(
                    f"{dataset_id}: unsupported approval fields: {', '.join(unexpected_approval)}"
                )
        if not isinstance(approval, dict) or not isinstance(approval.get("status"), str) or approval.get("status") not in APPROVAL_STATES:
            raise ValueError(f"{dataset_id}: approval.status must be pending, approved, or rejected.")
        for key in ("reviewer", "evidence_reference"):
            if key in approval and (not isinstance(approval[key], str) or not approval[key].strip()):
                raise ValueError(f"{dataset_id}: approval.{key} must be a non-empty string when provided.")
        if "scope" in approval and (not isinstance(approval["scope"], str) or approval["scope"] not in APPROVAL_SCOPES):
            raise ValueError(f"{dataset_id}: approval.scope must be model_training or model_evaluation.")
        if "reviewed_on" in approval and not valid_iso_date(approval["reviewed_on"]):
            raise ValueError(f"{dataset_id}: approval.reviewed_on must be YYYY-MM-DD.")
        if approval["status"] == "approved":
            for key in ("reviewer", "reviewed_on", "evidence_reference", "scope"):
                if not isinstance(approval.get(key), str) or not approval[key].strip():
                    raise ValueError(f"{dataset_id}: approved entry requires approval.{key}.")
        if approval.get("reviewed_on") and valid_iso_date(approval["reviewed_on"]):
            if date.fromisoformat(approval["reviewed_on"]) < collected_date:
                raise ValueError(f"{dataset_id}: approval.reviewed_on cannot precede collected_on.")
        language_review = entry.get("language_review")
        if language_review is not None:
            language_review_allowed = {
                "status", "reviewer", "reviewed_on", "evidence_reference", "scope"
            }
            if isinstance(language_review, dict):
                unexpected_review = sorted(set(language_review) - language_review_allowed)
                if unexpected_review:
                    raise ValueError(
                        f"{dataset_id}: unsupported language_review fields: "
                        f"{', '.join(unexpected_review)}"
                    )
            if not isinstance(language_review, dict) or not isinstance(language_review.get("status"), str) or language_review.get("status") not in APPROVAL_STATES:
                raise ValueError(f"{dataset_id}: language_review.status must be pending, approved, or rejected.")
            for key in ("reviewer", "evidence_reference"):
                if key in language_review and (not isinstance(language_review[key], str) or not language_review[key].strip()):
                    raise ValueError(f"{dataset_id}: language_review.{key} must be a non-empty string when provided.")
            if "scope" in language_review and (not isinstance(language_review["scope"], str) or language_review["scope"] not in APPROVAL_SCOPES):
                raise ValueError(f"{dataset_id}: language_review.scope must be model_training or model_evaluation.")
            if "reviewed_on" in language_review and not valid_iso_date(language_review["reviewed_on"]):
                raise ValueError(f"{dataset_id}: language_review.reviewed_on must be YYYY-MM-DD.")
            if language_review["status"] == "approved":
                for key in ("reviewer", "reviewed_on", "evidence_reference", "scope"):
                    if not isinstance(language_review.get(key), str) or not language_review[key].strip():
                        raise ValueError(f"{dataset_id}: approved language review requires language_review.{key}.")
            if language_review.get("reviewed_on") and valid_iso_date(language_review["reviewed_on"]):
                if date.fromisoformat(language_review["reviewed_on"]) < collected_date:
                    raise ValueError(f"{dataset_id}: language_review.reviewed_on cannot precede collected_on.")
    return entries


def inspect_dataset(entry: dict[str, Any], base: Path) -> dict[str, Any]:
    dataset_id = entry["dataset_id"]
    path = (base / entry["file"]).resolve()
    try:
        path.relative_to(base.resolve())
    except ValueError as exc:
        raise ValueError(f"{dataset_id}: dataset file path escapes manifest directory.") from exc
    if not path.is_file():
        raise ValueError(f"{dataset_id}: dataset file does not exist: {entry['file']}")
    raw = path.read_bytes()
    if not raw.strip():
        raise ValueError(f"{dataset_id}: dataset file is empty.")
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{dataset_id}: dataset file must be UTF-8.") from exc
    actual_hash = hashlib.sha256(raw).hexdigest()
    hash_matches = actual_hash == entry["sha256"]
    approval_state = entry["approval"]["status"]
    approved = approval_state == "approved"
    scope = entry["approval"].get("scope") if approved else None
    language_review = entry.get("language_review")
    language_review_approved = (
        isinstance(language_review, dict)
        and language_review.get("status") == "approved"
        and language_review.get("scope") == scope
        and all(isinstance(language_review.get(key), str) and language_review[key].strip()
                for key in ("reviewer", "reviewed_on", "evidence_reference"))
    )
    eligible_for_training = hash_matches and approved and language_review_approved and scope == "model_training"
    eligible_for_evaluation = hash_matches and approved and language_review_approved and scope == "model_evaluation"
    return {
        "dataset_id": dataset_id,
        "language_id": entry["language_id"],
        "file": entry["file"],
        "expected_sha256": entry["sha256"],
        "actual_sha256": actual_hash,
        "hash_matches": hash_matches,
        "approval_status": approval_state,
        "rights_basis": entry["rights_basis"],
        "approval_scope": scope,
        "human_review_checklist": [
            "Confirm the source publisher and the right to provide this exact material.",
            "Read the exact license or written permission; do not rely on the license label alone.",
            "Confirm that the terms explicitly allow the intended model-training or evaluation use.",
            "Check attribution, redistribution, commercial-use, and derivative-work conditions.",
            "Screen for personal, confidential, sensitive, or otherwise restricted information.",
            "Record the reviewer, review date, evidence reference, and permitted scope.",
        ],
        "rights_review_status": "human_approval_recorded_unverified" if approved else "pending_human_review",
        "human_approval_independently_verified": False,
        "rights_review_record_missing": not approved,
        "language_review_status": "human_approval_recorded_unverified" if language_review_approved else "pending_human_review",
        "language_review_independently_verified": False,
        "independent_verification_required": True,
        "eligibility_basis": (
            "recorded_human_attestations_and_hash_match_unverified"
            if hash_matches and approved and language_review_approved
            else "not_eligible_pending_required_checks"
        ),
        "language_review_record_missing": not language_review_approved,
        "eligible_for_training": eligible_for_training,
        "eligible_for_evaluation": eligible_for_evaluation,
        "reason": (
            "content_hash_mismatch" if not hash_matches
            else "human_rights_review_not_approved" if not approved
            else "human_language_review_not_approved" if not language_review_approved
            else "approved_for_training" if eligible_for_training
            else "approved_for_evaluation" if eligible_for_evaluation
            else "approval_scope_not_supported"
        ),
    }


def audit_manifest(manifest_path: Path) -> dict[str, Any]:
    entries = load_manifest(manifest_path)
    results = [inspect_dataset(entry, manifest_path.resolve().parent) for entry in entries]
    eligible = [item["dataset_id"] for item in results if item["eligible_for_training"]]
    blocked = [item["dataset_id"] for item in results if not item["eligible_for_training"]]
    return {
        "schema_version": 1,
        "report_type": "sarathi_dataset_provenance_audit",
        "manifest": manifest_path.name,
        "dataset_count": len(results),
        "eligible_count": len(eligible),
        "blocked_count": len(blocked),
        "eligible_dataset_ids": eligible,
        "blocked_dataset_ids": blocked,
        "datasets": results,
        "limitations": [
            "A matching SHA-256 proves file integrity against the manifest, not ownership or license validity.",
            "Eligibility flags mean only that required human attestations are recorded and the file hash matches; independent verification remains required.",
            "An approved status and evidence reference record human assertions; reviewer identity, evidence contents, and legal rights are not independently verified by this tool.",
            "Verify source terms, attribution, redistribution, commercial-use, and model-training rights separately.",
            "Do not train on pending, rejected, private, or unlicensed data.",
            "Every dataset must have a recorded fluent human language review approved for the same scope; missing review records block training and evaluation.",
        ],
    }



def validate_report_output_path(output_path: Path, manifest_path: Path,
                                entries: list[dict[str, Any]]) -> Path:
    """Prevent an audit report from overwriting its manifest or source datasets."""
    destination = output_path.resolve()
    protected = {manifest_path.resolve()}
    base = manifest_path.resolve().parent
    for entry in entries:
        protected.add((base / entry["file"]).resolve())
    if destination in protected:
        raise ValueError("Report output must not overwrite the provenance manifest or any dataset file.")
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="Versioned JSON provenance manifest")
    parser.add_argument("--output", help="Optional JSON report path")
    parser.add_argument("--require-all-approved", action="store_true",
                        help="Exit nonzero if any dataset is blocked")
    args = parser.parse_args()
    manifest_path = Path(args.manifest).resolve()
    try:
        report = audit_manifest(manifest_path)
    except ValueError as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        try:
            destination = validate_report_output_path(
                Path(args.output), manifest_path, load_manifest(manifest_path)
            )
        except ValueError as exc:
            parser.error(str(exc))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\n", encoding="utf-8")
    if args.require_all_approved and report["blocked_count"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
