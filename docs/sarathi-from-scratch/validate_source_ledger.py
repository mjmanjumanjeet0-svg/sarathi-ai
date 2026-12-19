"""Validate a CSV source ledger before dataset ingestion.

This checks completeness and internal consistency only. It cannot establish
that a license or permission is legally sufficient or that a source is truthful.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
from datetime import date
from pathlib import Path

REQUIRED = (
    "source_id", "source_name", "source_url_or_location",
    "license_or_permission", "review_status", "reviewer", "language_id",
    "language_name", "script", "topic_id", "accessed_on", "split",
    "content_sha256", "permission_reference", "notes",
)
SPLITS = {"training", "validation", "evaluation"}
UNKNOWN = {"", "unknown", "none", "not checked", "pending", "n/a", "na", "tbd", "अज्ञात", "नहीं पता"}


def validate_bytes(data: bytes, require_records: bool = False) -> dict:
    """Validate the exact CSV bytes supplied by the caller."""
    try:
        decoded = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Source ledger is not valid UTF-8: {exc}") from exc
    import io
    with io.StringIO(decoded, newline="") as handle:
        reader = csv.DictReader(handle, strict=True)
        headers = reader.fieldnames or []
        if any(not isinstance(name, str) or not name.strip() for name in headers):
            raise ValueError("CSV header names must be non-empty text.")
        missing_headers = sorted(set(REQUIRED) - set(headers))
        duplicate_headers = sorted({name for name in headers if headers.count(name) > 1})
        unexpected_headers = sorted(set(headers) - set(REQUIRED))
        if missing_headers:
            raise ValueError("Missing CSV columns: " + ", ".join(missing_headers))
        if duplicate_headers:
            raise ValueError("Duplicate CSV columns: " + ", ".join(duplicate_headers))
        if unexpected_headers:
            raise ValueError("Unexpected CSV columns: " + ", ".join(unexpected_headers))
        rows = list(reader)

    if require_records and not rows:
        raise ValueError("Ledger has no source records.")
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    counts = {split: 0 for split in sorted(SPLITS)}
    errors: list[str] = []

    for line, row in enumerate(rows, 2):
        if row.get(None):
            errors.append(f"line {line}: unexpected extra CSV columns")
        values: dict[str, str] = {}
        malformed = False
        for field in REQUIRED:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"line {line}: {field} must be non-empty text")
                malformed = True
                values[field] = ""
            else:
                values[field] = value.strip()
        if malformed:
            continue

        for field in (
            "source_id", "source_name", "source_url_or_location",
            "license_or_permission", "reviewer", "language_id", "language_name",
            "script", "topic_id", "accessed_on", "permission_reference", "notes",
        ):
            if values[field].casefold() in UNKNOWN:
                errors.append(f"line {line}: {field} must be explicit, not unknown/TBD")

        if values["review_status"] != "approved":
            errors.append(f"line {line}: review_status must be 'approved' before ingestion")
        split = values["split"]
        if split not in SPLITS:
            errors.append(f"line {line}: split must be one of {', '.join(sorted(SPLITS))}")
        else:
            counts[split] += 1

        source_id = values["source_id"].casefold()
        if source_id in seen_ids:
            errors.append(f"line {line}: duplicate source_id {values['source_id']!r}")
        seen_ids.add(source_id)

        digest = values["content_sha256"].lower()
        if not re.fullmatch(r"[0-9a-f]{64}", digest):
            errors.append(f"line {line}: content_sha256 must be a 64-character SHA-256 hex digest")
        elif digest in seen_hashes:
            errors.append(f"line {line}: duplicate content_sha256 (exact duplicate source content)")
        seen_hashes.add(digest)

        date_text = values["accessed_on"]
        try:
            parsed_date = date.fromisoformat(date_text)
            if parsed_date.isoformat() != date_text:
                raise ValueError
        except ValueError:
            errors.append(f"line {line}: accessed_on must be a real calendar date in YYYY-MM-DD format")

    if errors:
        raise ValueError("Source ledger validation failed:\n- " + "\n- ".join(errors))
    return {
        "status": "passed" if rows else "empty_template",
        "source_records": len(rows),
        "records_by_split": counts,
        "limitations": [
            "Does not independently verify copyright, license terms, or written permission.",
            "Does not verify source authenticity, language, factual accuracy, or reviewer expertise.",
            "Checks exact hashes only; near-duplicate documents need a separate review.",
        ],
    }


def validate(path: Path, require_records: bool = False) -> dict:
    return validate_bytes(path.read_bytes(), require_records=require_records)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path, help="CSV source ledger")
    parser.add_argument("--require-records", action="store_true", help="Fail if the ledger is empty")
    parser.add_argument("--output", type=Path, help="Optional JSON report path")
    args = parser.parse_args()
    try:
        result = validate(args.ledger, args.require_records)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(str(exc))
        return 1
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
