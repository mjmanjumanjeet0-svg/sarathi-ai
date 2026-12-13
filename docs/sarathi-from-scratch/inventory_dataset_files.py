"""Create a non-approving inventory of local text dataset candidates.

This tool reads candidate files only to validate UTF-8 and calculate mechanical
statistics and SHA-256 hashes. It never downloads data or approves rights,
privacy, language quality, or training eligibility.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

ALLOWED_SUFFIXES = {".txt", ".jsonl"}


def inspect_file(path: Path, root: Path) -> dict[str, Any]:
    resolved = path.resolve(strict=True)
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Candidate path escapes inventory root: {path}") from exc
    if path.is_symlink() or not resolved.is_file():
        raise ValueError(f"Candidate is not a regular, non-symlink file: {path}")
    raw = resolved.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    try:
        content = raw.decode("utf-8")
    except UnicodeDecodeError:
        return {
            "file": path.relative_to(root).as_posix(),
            "status": "blocked_invalid_utf8",
            "sha256": digest,
            "bytes": len(raw),
            "characters": None,
            "lines": None,
            "nonempty_lines": None,
        }
    lines = content.splitlines()
    jsonl_parse_errors = 0
    jsonl_non_object_rows = 0
    if path.suffix.lower() == ".jsonl":
        for line in lines:
            if not line.strip():
                continue
            try:
                value = json.loads(line, object_pairs_hook=reject_duplicate_json_keys)
            except (json.JSONDecodeError, ValueError):
                jsonl_parse_errors += 1
                continue
            if not isinstance(value, dict):
                jsonl_non_object_rows += 1
    jsonl_needs_review = bool(jsonl_parse_errors or jsonl_non_object_rows)
    status = (
        "blocked_empty" if not content.strip()
        else "review_required_jsonl_structure" if jsonl_needs_review
        else "pending_human_review"
    )
    return {
        "file": path.relative_to(root).as_posix(),
        "status": status,
        "sha256": digest,
        "bytes": len(raw),
        "characters": len(content),
        "lines": len(lines),
        "nonempty_lines": sum(bool(line.strip()) for line in lines),
        "jsonl_parse_errors": jsonl_parse_errors if path.suffix.lower() == ".jsonl" else None,
        "jsonl_non_object_rows": jsonl_non_object_rows if path.suffix.lower() == ".jsonl" else None,
    }


def reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def build_inventory(root: Path) -> dict[str, Any]:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Inventory root must be a directory.")
    records: list[dict[str, Any]] = []
    for current, directories, filenames in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        directories[:] = sorted(
            name for name in directories
            if not (current_path / name).is_symlink() and not name.startswith(".")
        )
        for filename in sorted(filenames):
            path = current_path / filename
            if filename.startswith(".") or path.suffix.lower() not in ALLOWED_SUFFIXES:
                continue
            if path.is_symlink():
                records.append({
                    "file": path.relative_to(root).as_posix(),
                    "status": "blocked_symlink",
                    "sha256": None,
                    "bytes": None,
                    "characters": None,
                    "lines": None,
                    "nonempty_lines": None,
                })
                continue
            records.append(inspect_file(path, root))
    records.sort(key=lambda item: item["file"])
    return {
        "schema_version": 1,
        "inventory_only": True,
        "training_approved": False,
        "human_rights_review_completed": False,
        "language_review_completed": False,
        "candidate_count": len(records),
        "pending_review_count": sum(item["status"] in {"pending_human_review", "review_required_jsonl_structure"} for item in records),
        "jsonl_structure_review_count": sum(item["status"] == "review_required_jsonl_structure" for item in records),
        "blocked_count": sum(item["status"].startswith("blocked_") for item in records),
        "files": records,
        "limitations": [
            "This inventory does not establish ownership, license permission, privacy compliance, language identity, or quality.",
            "A pending_human_review or review_required_jsonl_structure status is not approval and must not be used as training eligibility.",
            "JSONL checks only parse each non-empty line and require a JSON object; they do not validate dataset-specific schemas.",
            "Only UTF-8 text and JSONL files are inventoried; other formats are ignored.",
        ],
    }


def validate_output_path(output_path: Path, root: Path) -> Path:
    """Prevent reports from overwriting files inside the candidate data tree."""
    destination = output_path.resolve()
    inventory_root = root.resolve(strict=True)
    try:
        destination.relative_to(inventory_root)
    except ValueError:
        return destination
    raise ValueError("--output must resolve outside the inventory root.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path, help="Directory containing candidate files.")
    parser.add_argument("--output", type=Path, help="Write JSON report to this path; default is stdout.")
    args = parser.parse_args()
    report = build_inventory(args.root)
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        try:
            output = validate_output_path(args.output, args.root)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
