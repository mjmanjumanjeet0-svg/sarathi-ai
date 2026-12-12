"""Audit source-separated Sarathi dataset split manifests.

Each input is JSONL with one record per source/document. This checks metadata,
source-ID overlap, and duplicate content hashes across splits. It does not
verify copyright, factual quality, or whether a source is truly independent.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

SPLITS = ("training", "validation", "evaluation")
REQUIRED = {
    "source_id", "source_name", "source_url_or_location",
    "license_or_permission", "review_status", "reviewer",
    "split", "content_sha256",
}


def load_manifest(path: Path, expected_split: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            row = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{line_number}: invalid JSON: {exc}") from exc
        if not isinstance(row, dict):
            raise ValueError(f"{path}:{line_number}: each JSONL row must be an object")
        missing = sorted(REQUIRED - row.keys())
        if missing:
            raise ValueError(f"{path}:{line_number}: missing fields: {', '.join(missing)}")
        if row["split"] != expected_split:
            raise ValueError(
                f"{path}:{line_number}: expected split {expected_split!r}, "
                f"got {row['split']!r}"
            )
        for field in REQUIRED:
            if not isinstance(row[field], str) or not row[field].strip():
                raise ValueError(f"{path}:{line_number}: {field} must be non-empty text")
        if row["review_status"] != "approved":
            raise ValueError(
                f"{path}:{line_number}: source must have review_status='approved'"
            )
        permission = row["license_or_permission"].strip().lower()
        if permission in {"unknown", "none", "not checked", "pending"}:
            raise ValueError(f"{path}:{line_number}: reuse permission is not approved")
        digest = row["content_sha256"].strip().lower()
        if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError(f"{path}:{line_number}: content_sha256 must be 64 hex characters")
        row["_line"] = line_number
        rows.append(row)
    if not rows:
        raise ValueError(f"{path}: manifest contains no source records")
    return rows


def audit(paths: dict[str, Path]) -> dict[str, Any]:
    by_split = {
        split: load_manifest(paths[split], split)
        for split in SPLITS
    }
    errors: list[str] = []
    seen_ids: dict[str, str] = {}
    seen_hashes: dict[str, str] = {}
    seen_locations: dict[str, str] = {}
    counts: dict[str, int] = {}

    for split in SPLITS:
        counts[split] = len(by_split[split])
        for row in by_split[split]:
            source_id = row["source_id"]
            digest = row["content_sha256"].lower()
            location = row["source_url_or_location"].strip().rstrip("/")
            if source_id in seen_ids:
                errors.append(
                    f"source_id {source_id!r} appears in both "
                    f"{seen_ids[source_id]} and {split}"
                )
            else:
                seen_ids[source_id] = split
            if location in seen_locations:
                errors.append(
                    f"source location {location!r} appears in both "
                    f"{seen_locations[location]} and {split}"
                )
            else:
                seen_locations[location] = split
            if digest in seen_hashes:
                errors.append(
                    f"identical content hash appears in both "
                    f"{seen_hashes[digest]} and {split}"
                )
            else:
                seen_hashes[digest] = split

    if errors:
        raise ValueError("Dataset split audit failed:\n- " + "\n- ".join(errors))
    return {
        "status": "passed",
        "records": counts,
        "unique_source_ids": len(seen_ids),
        "unique_content_hashes": len(seen_hashes),
        "unique_source_locations": len(seen_locations),
        "limitations": [
            "Checks exact SHA-256 duplicates only; it does not detect near-duplicates.",
            "Does not establish legal permission or verify source authenticity.",
            "Does not prove factual quality, language quality, or split independence.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for split in SPLITS:
        parser.add_argument(f"--{split}", required=True, help=f"{split} JSONL manifest")
    parser.add_argument("--output", default=None, help="Optional JSON report path")
    args = parser.parse_args()
    result = audit({split: Path(getattr(args, split)) for split in SPLITS})
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
