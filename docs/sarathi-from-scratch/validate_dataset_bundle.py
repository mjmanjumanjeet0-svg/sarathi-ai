"""Validate that multilingual split manifests and provenance records agree.

This is a fail-closed readiness gate. It does not grant rights or replace human review.
Each language entry must identify distinct train/validation/test dataset IDs.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from typing import Any

from audit_dataset_provenance import audit_manifest, reject_duplicate_json_keys
from audit_multilingual_splits import (
    audit_language,
    audit_test_leakage_across_languages,
    load_manifest as load_split_manifest,
)
from audit_text_quality import audit_text_file
from validate_test_contamination_review import (load_register, validate_register, load_candidate_inventory, validate_inventory_coverage)


SPLITS = (
    ("train", "train_file", "train_dataset_id", "model_training"),
    ("validation", "validation_file", "validation_dataset_id", "model_training"),
    ("test", "test_file", "test_dataset_id", "model_evaluation"),
)


def validate_bundle(split_manifest_path: Path, provenance_manifest_path: Path, contamination_review_path: Path | None = None, candidate_inventory_path: Path | None = None) -> dict[str, Any]:
    split_manifest_path = split_manifest_path.resolve()
    provenance_manifest_path = provenance_manifest_path.resolve()
    languages = load_split_manifest(split_manifest_path)
    contamination_report = None
    contamination_review_ok = False
    if contamination_review_path is not None and candidate_inventory_path is not None:
        inventory = load_candidate_inventory(candidate_inventory_path.resolve())
        register = load_register(contamination_review_path.resolve())
        expected_ids = {item["review_id"] for item in inventory["candidate_pairs"]}
        contamination_report = validate_register(register, expected_ids)
        coverage = validate_inventory_coverage(inventory, register)
        contamination_report["candidate_inventory_coverage"] = coverage
        if coverage["status"] != "coverage_matches_inventory":
            contamination_report["status"] = "blocked"
            contamination_report["blocked_count"] += (
                len(coverage["missing_review_ids"])
                + len(coverage["unexpected_review_ids"])
                + len(coverage["pair_mismatch_review_ids"])
            )
        contamination_review_ok = contamination_report["status"] == "review_complete_no_confirmed_overlap"
    provenance_report = audit_manifest(provenance_manifest_path)
    provenance_payload = json.loads(
        provenance_manifest_path.read_text(encoding="utf-8"),
        object_pairs_hook=reject_duplicate_json_keys,
    )
    provenance_entries = {item["dataset_id"]: item for item in provenance_payload["datasets"]}
    provenance_results = {item["dataset_id"]: item for item in provenance_report["datasets"]}
    seen_dataset_ids: set[str] = set()
    language_results = []
    blocked: list[str] = []
    cross_language_test_leakage = audit_test_leakage_across_languages(
        languages, split_manifest_path.parent
    )
    cross_language_test_leakage_ok = (
        cross_language_test_leakage["status"] == "no_line_overlap_detected"
    )
    if not cross_language_test_leakage_ok:
        blocked.append("cross_language_test_leakage:review_required")
    if not contamination_review_ok:
        blocked.append("semantic_translation_contamination_review:missing_or_blocked")

    for language in languages:
        language_id = language["language_id"]
        split_audit = audit_language(language, split_manifest_path.parent)
        checks = []
        for split_name, file_key, id_key, required_scope in SPLITS:
            dataset_id = language.get(id_key)
            if not isinstance(dataset_id, str) or not dataset_id.strip():
                raise ValueError(f"{language_id}: missing required {id_key}.")
            if dataset_id in seen_dataset_ids:
                raise ValueError(f"Dataset ID reused across language splits: {dataset_id}.")
            seen_dataset_ids.add(dataset_id)
            entry = provenance_entries.get(dataset_id)
            if entry is None:
                raise ValueError(f"{language_id} {split_name}: unknown provenance dataset ID {dataset_id}.")
            if entry["language_id"] != language_id:
                raise ValueError(f"{dataset_id}: language_id does not match split manifest.")
            if entry["file"] != language[file_key]:
                raise ValueError(f"{dataset_id}: provenance file does not match {language_id} {split_name} file.")
            result = provenance_results[dataset_id]
            scope_ok = result["approval_scope"] == required_scope
            eligible = (
                result["eligible_for_training"] if required_scope == "model_training"
                else result["eligible_for_evaluation"]
            )
            quality = audit_text_file(split_manifest_path.parent / language[file_key])
            quality_ok = quality["status"] == "passed"
            ok = bool(eligible and scope_ok and quality_ok)
            checks.append({
                "split": split_name,
                "dataset_id": dataset_id,
                "required_scope": required_scope,
                "approval_status": result["approval_status"],
                "rights_review_status": result["rights_review_status"],
                "language_review_status": result["language_review_status"],
                "human_approval_independently_verified": result["human_approval_independently_verified"],
                "language_review_independently_verified": result["language_review_independently_verified"],
                "independent_verification_required": result["independent_verification_required"],
                "eligibility_basis": result["eligibility_basis"],
                "hash_matches": result["hash_matches"],
                "eligible": ok,
                "quality": quality,
                "reason": (
                    result["reason"] if not (eligible and scope_ok)
                    else "text_quality_review_required" if not quality_ok
                    else "approved_hash_and_manifest_match"
                ),
            })
            if not ok:
                blocked.append(dataset_id)

        split_ok = split_audit["status"] == "structural_checks_passed"
        if not split_ok:
            blocked.append(f"{language_id}:split_leakage_or_duplicates")
        quality_summary = {
            "files_checked": len(checks),
            "files_requiring_review": sum(
                check["quality"]["status"] != "passed" for check in checks
            ),
            "characters": sum(check["quality"]["characters"] for check in checks),
            "utf8_bytes": sum(check["quality"]["utf8_bytes"] for check in checks),
            "total_lines": sum(check["quality"]["total_lines"] for check in checks),
            "nonempty_lines": sum(check["quality"]["nonempty_lines"] for check in checks),
            "blank_lines": sum(check["quality"]["blank_lines"] for check in checks),
            "duplicate_nonempty_lines": sum(
                check["quality"]["duplicate_nonempty_lines"] for check in checks
            ),
            "by_split": {
                check["split"]: {
                    "status": check["quality"]["status"],
                    "characters": check["quality"]["characters"],
                    "total_lines": check["quality"]["total_lines"],
                    "nonempty_lines": check["quality"]["nonempty_lines"],
                    "duplicate_nonempty_lines": check["quality"]["duplicate_nonempty_lines"],
                    "issues": check["quality"]["issues"],
                }
                for check in checks
            },
            "note": "Counts are mechanical file statistics, not a measure of language fluency or semantic quality.",
        }
        checks_by_split = {check["split"]: check for check in checks}
        training_ready = (
            split_ok
            and cross_language_test_leakage_ok
            and contamination_review_ok
            and checks_by_split["train"]["eligible"]
            and checks_by_split["validation"]["eligible"]
        )
        evaluation_ready = (
            split_ok
            and cross_language_test_leakage_ok
            and contamination_review_ok
            and checks_by_split["test"]["eligible"]
        )
        language_results.append({
            "language_id": language_id,
            "language_name": language["language_name"],
            "split_audit_status": split_audit["status"],
            "split_warnings": split_audit["warnings"],
            "text_quality_summary": quality_summary,
            "provenance_checks": checks,
            "training_ready": training_ready,
            "evaluation_ready": evaluation_ready,
            "ready": training_ready and evaluation_ready,
        })

    unused_provenance_ids = sorted(set(provenance_entries) - seen_dataset_ids)
    # Fail closed: every provenance record must be explicitly assigned to one
    # declared language split. Unreferenced records are not silently ignored.
    blocked.extend(f"unused_provenance:{dataset_id}" for dataset_id in unused_provenance_ids)
    training_ready = bool(language_results) and all(
        item["training_ready"] for item in language_results
    ) and not unused_provenance_ids
    evaluation_ready = bool(language_results) and all(
        item["evaluation_ready"] for item in language_results
    ) and not unused_provenance_ids
    return {
        "schema_version": 1,
        "report_type": "sarathi_dataset_readiness",
        "training_ready": training_ready,
        "evaluation_ready": evaluation_ready,
        "ready": training_ready and evaluation_ready and not blocked,
        "language_count": len(language_results),
        "dataset_records_used": len(seen_dataset_ids),
        "blocked_count": len(blocked),
        "blocked_items": sorted(set(blocked)),
        "unused_provenance_dataset_ids": unused_provenance_ids,
        "cross_language_test_leakage": cross_language_test_leakage,
        "contamination_review": contamination_report or {
            "status": "blocked",
            "reason": (
                "review_register_missing" if contamination_review_path is None
                else "candidate_inventory_missing" if candidate_inventory_path is None
                else "review_gate_not_run"
            ),
        },
        "languages": language_results,
        "limitations": [
            "A passing report verifies manifest consistency, file hashes, split structure, and recorded approvals only.",
            "Eligible flags rely on recorded human attestations that are not independently verified; independent verification remains required.",
            "Basic text checks do not identify language, judge grammar, factuality, or semantic quality.",
            "Cross-language held-out test checks detect exact and normalized line overlap only; they do not detect paraphrases, translations, semantic duplicates, or indirect contamination.",
            "It does not prove copyright ownership, license interpretation, or absence of paraphrased duplicates.",
            "A human rights-holder review and fluent language review remain mandatory.",
            "Readiness is not evidence that model training has run or that a checkpoint exists.",
        ],
    }



def validate_report_output_path(output_path: Path, split_manifest_path: Path,
                                provenance_manifest_path: Path,
                                languages: list[dict[str, Any]],
                                contamination_review_path: Path | None = None,
                                candidate_inventory_path: Path | None = None) -> Path:
    """Prevent a readiness report from overwriting manifests or source datasets."""
    destination = output_path.resolve()
    split_manifest_path = split_manifest_path.resolve()
    provenance_manifest_path = provenance_manifest_path.resolve()
    protected = {split_manifest_path, provenance_manifest_path}
    if contamination_review_path is not None:
        protected.add(contamination_review_path.resolve())
    if candidate_inventory_path is not None:
        protected.add(candidate_inventory_path.resolve())
    base = split_manifest_path.parent
    for language in languages:
        for _, file_key, _, _ in SPLITS:
            protected.add((base / language[file_key]).resolve())
    if destination in protected:
        raise ValueError(
            "Report output must not overwrite either manifest or any dataset file."
        )
    return destination


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--splits-manifest", required=True)
    parser.add_argument("--provenance-manifest", required=True)
    parser.add_argument("--contamination-review-register", required=True)
    parser.add_argument("--contamination-candidate-inventory", required=True)
    parser.add_argument("--output")
    parser.add_argument("--require-ready", action="store_true")
    args = parser.parse_args()
    try:
        report = validate_bundle(Path(args.splits_manifest), Path(args.provenance_manifest), Path(args.contamination_review_register), Path(args.contamination_candidate_inventory))
    except (ValueError, OSError, KeyError, UnicodeError, json.JSONDecodeError) as exc:
        parser.error(str(exc))
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    print(rendered)
    if args.output:
        try:
            languages = load_split_manifest(Path(args.splits_manifest).resolve())
            destination = validate_report_output_path(
                Path(args.output), Path(args.splits_manifest),
                Path(args.provenance_manifest), languages,
                Path(args.contamination_review_register), Path(args.contamination_candidate_inventory)
            )
        except (ValueError, OSError, KeyError, UnicodeError, json.JSONDecodeError) as exc:
            parser.error(str(exc))
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered + "\n", encoding="utf-8")
    if args.require_ready and not report["ready"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
