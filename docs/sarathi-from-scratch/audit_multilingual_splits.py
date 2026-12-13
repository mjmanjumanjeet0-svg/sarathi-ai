"""Audit per-language train/validation/test text splits before model evaluation.

This checks file identity and exact-line leakage only. It does not identify a
language, validate factuality, prove data rights, or judge linguistic quality.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any
import unicodedata



def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects instead of silently keeping the last key."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_manifest(path: Path) -> list[dict[str, Any]]:
    try:
        payload = json.loads(
            path.read_text(encoding="utf-8"), object_pairs_hook=reject_duplicate_json_keys
        )
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read manifest: {exc}") from exc
    if not isinstance(payload, list) or not payload:
        raise ValueError("Manifest must be a non-empty JSON array.")
    seen: set[str] = set()
    global_paths: dict[str, str] = {}
    base = path.resolve().parent
    for index, item in enumerate(payload):
        if not isinstance(item, dict):
            raise ValueError(f"Entry {index} must be an object.")
        allowed_fields = {
            "language_id", "language_name", "train_file", "validation_file", "test_file",
            "train_dataset_id", "validation_dataset_id", "test_dataset_id",
        }
        unexpected = sorted(set(item) - allowed_fields)
        if unexpected:
            raise ValueError(
                f"Entry {index} has unsupported fields: {', '.join(unexpected)}"
            )
        for key in ("language_id", "language_name", "train_file", "validation_file", "test_file"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"Entry {index} requires non-empty {key}.")
        language_id = item["language_id"]
        if language_id != language_id.strip():
            raise ValueError(f"Entry {index} language_id must not contain leading or trailing whitespace.")
        for id_key in ("train_dataset_id", "validation_dataset_id", "test_dataset_id"):
            if id_key in item and (not isinstance(item[id_key], str) or not item[id_key].strip() or item[id_key] != item[id_key].strip()):
                raise ValueError(f"Entry {index} {id_key} must be a non-empty trimmed identifier.")
        if language_id in seen:
            raise ValueError(f"Duplicate language_id: {language_id}")
        seen.add(language_id)
        names = [item[k] for k in ("train_file", "validation_file", "test_file")]
        normalized_paths = []
        for name in names:
            resolved = (base / name).resolve()
            try:
                resolved.relative_to(base)
            except ValueError as exc:
                raise ValueError(f"{language_id}: split path escapes manifest directory: {name}") from exc
            normalized_paths.append(resolved.as_posix())
        if len(set(normalized_paths)) != 3:
            raise ValueError(f"Train/validation/test paths must differ for {language_id}.")
        for split_name, relative in zip(("train", "validation", "test"), normalized_paths):
            previous = global_paths.get(relative)
            if previous is not None:
                raise ValueError(f"Dataset split path reused across languages: {relative} ({previous} and {language_id}:{split_name}).")
            global_paths[relative] = f"{language_id}:{split_name}"
    return payload


def inspect_split(base: Path, relative: str, language_id: str, split: str) -> tuple[dict, set[str], set[str]]:
    path = (base / relative).resolve()
    try:
        path.relative_to(base.resolve())
    except ValueError as exc:
        raise ValueError(f"{language_id} {split} path escapes manifest directory.") from exc
    if not path.is_file():
        raise ValueError(f"Missing {language_id} {split} file: {relative}")
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{language_id} {split} file is not valid UTF-8.") from exc
    if not text.strip():
        raise ValueError(f"{language_id} {split} file is empty.")
    lines = {line.strip() for line in text.splitlines() if line.strip()}
    normalized_lines = {
        " ".join(unicodedata.normalize("NFC", line).split())
        for line in text.splitlines() if line.strip()
    }
    nonempty_line_count = sum(bool(line.strip()) for line in text.splitlines())
    stats = {
        "file": relative,
        "sha256": sha256(raw),
        "characters": len(text),
        "nonempty_lines": nonempty_line_count,
        "unique_nonempty_lines": len(lines),
        "duplicate_line_count": nonempty_line_count - len(lines),
        "unique_normalized_nonempty_lines": len(normalized_lines),
        "normalized_duplicate_line_count": nonempty_line_count - len(normalized_lines),
    }
    return stats, lines, normalized_lines


def audit_language(entry: dict, base: Path) -> dict:
    split_specs = (
        ("train", "train_file"),
        ("validation", "validation_file"),
        ("test", "test_file"),
    )
    results = {}
    line_sets = {}
    normalized_line_sets = {}
    hashes = set()
    for split, field in split_specs:
        stats, lines, normalized_lines = inspect_split(
            base, entry[field], entry["language_id"], split
        )
        if stats["sha256"] in hashes:
            raise ValueError(
                f"Identical file content reused across splits for {entry['language_id']}."
            )
        hashes.add(stats["sha256"])
        results[split] = stats
        line_sets[split] = lines
        normalized_line_sets[split] = normalized_lines

    overlaps = {
        "train_validation_exact_lines": len(line_sets["train"] & line_sets["validation"]),
        "train_test_exact_lines": len(line_sets["train"] & line_sets["test"]),
        "validation_test_exact_lines": len(line_sets["validation"] & line_sets["test"]),
    }
    normalized_overlaps = {
        "train_validation_normalized_lines": len(normalized_line_sets["train"] & normalized_line_sets["validation"]),
        "train_test_normalized_lines": len(normalized_line_sets["train"] & normalized_line_sets["test"]),
        "validation_test_normalized_lines": len(normalized_line_sets["validation"] & normalized_line_sets["test"]),
    }
    warnings = []
    if any(overlaps.values()):
        warnings.append("Exact non-empty line overlap found across splits; review possible leakage.")
    if any(normalized_overlaps.values()):
        warnings.append("Unicode NFC/whitespace-normalized line overlap found across splits; review possible leakage.")
    if any(results[split]["duplicate_line_count"] for split in results):
        warnings.append("Repeated exact lines exist within at least one split.")
    if any(results[split]["normalized_duplicate_line_count"] for split in results):
        warnings.append("Repeated Unicode NFC/whitespace-normalized lines exist within at least one split.")
    return {
        "language_id": entry["language_id"],
        "language_name": entry["language_name"],
        "splits": results,
        "exact_line_overlap_counts": overlaps,
        "normalized_line_overlap_counts": normalized_overlaps,
        "warnings": warnings,
        "status": "review_required" if warnings else "structural_checks_passed",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output")
    args = parser.parse_args()
    manifest_path = Path(args.manifest).resolve()
    entries = load_manifest(manifest_path)
    languages = [audit_language(entry, manifest_path.parent) for entry in entries]
    report = {
        "schema_version": 1,
        "report_type": "per_language_dataset_split_audit",
        "languages": languages,
        "limitations": [
            "Unicode NFC plus whitespace normalization catches some equivalent-line leakage, but not paraphrases or near-duplicates.",
            "The audit does not detect language identity or code-switching.",
            "A structurally clean split does not establish data rights, factuality, or quality.",
            "Have fluent reviewers inspect each language and retain source provenance.",
        ],
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
