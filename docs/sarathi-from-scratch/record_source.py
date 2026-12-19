"""Create a provenance-ledger row for a local dataset file.

The command hashes the exact file bytes. New rows default to pending and
must be reviewed by a human before the ledger validator will accept them.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
from datetime import date
from pathlib import Path

from validate_source_ledger import REQUIRED, SPLITS


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def add_record(ledger: Path, source_file: Path, metadata: dict[str, str]) -> str:
    metadata_fields = set(REQUIRED) - {"content_sha256", "accessed_on", "notes"}
    missing = sorted(metadata_fields - set(metadata))
    if missing:
        raise ValueError("Missing source metadata fields: " + ", ".join(missing))
    blank = sorted(
        field for field in metadata_fields
        if not isinstance(metadata[field], str) or not metadata[field].strip()
    )
    if blank:
        raise ValueError("Source metadata fields must be non-empty text: " + ", ".join(blank))
    metadata = {key: value.strip() if isinstance(value, str) else value for key, value in metadata.items()}
    if not source_file.is_file():
        raise ValueError(f"Source file does not exist or is not a file: {source_file}")
    if metadata["split"] not in SPLITS:
        raise ValueError(f"split must be one of: {', '.join(sorted(SPLITS))}")
    if metadata["review_status"] not in {"pending", "approved", "rejected"}:
        raise ValueError("review_status must be pending, approved, or rejected")
    if metadata["review_status"] == "approved":
        raise ValueError("New records cannot be approved by this tool; obtain human review first.")
    if not ledger.exists():
        raise ValueError(f"Ledger does not exist: {ledger}. Start from the CSV template.")
    digest = sha256_file(source_file)

    with ledger.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        headers = reader.fieldnames or []
        duplicate_headers = sorted({name for name in headers if headers.count(name) > 1})
        missing_headers = sorted(set(REQUIRED) - set(headers))
        unexpected_headers = sorted(set(headers) - set(REQUIRED))
        if duplicate_headers:
            raise ValueError("Ledger has duplicate CSV columns: " + ", ".join(duplicate_headers))
        if missing_headers:
            raise ValueError("Ledger is missing CSV columns: " + ", ".join(missing_headers))
        if unexpected_headers:
            raise ValueError("Ledger has unexpected CSV columns: " + ", ".join(unexpected_headers))
        rows = list(reader)
        for line, row in enumerate(rows, 2):
            if row.get(None):
                raise ValueError(f"Ledger line {line} contains unexpected extra CSV values.")
            for field in REQUIRED:
                value = row.get(field)
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(f"Ledger line {line} has a missing or blank {field} field.")
        existing_ids = [row["source_id"].strip().casefold() for row in rows]
        if len(existing_ids) != len(set(existing_ids)):
            raise ValueError("Ledger already contains duplicate source_id values.")
        existing_hashes = [row["content_sha256"].strip().lower() for row in rows]
        if len(existing_hashes) != len(set(existing_hashes)):
            raise ValueError("Ledger already contains duplicate content_sha256 values.")
        if metadata["source_id"].casefold() in existing_ids:
            raise ValueError(f"source_id already exists: {metadata['source_id']}")
        if digest in existing_hashes:
            raise ValueError("This exact file content is already present in the ledger.")

    record = {
        **metadata,
        "accessed_on": metadata.get("accessed_on") or date.today().isoformat(),
        "content_sha256": digest,
        "notes": metadata.get("notes", "").strip() or "No additional notes provided at registration time.",
    }
    with ledger.open("a", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REQUIRED)
        writer.writerow(record)
    return digest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", required=True, type=Path)
    parser.add_argument("--file", required=True, type=Path)
    for field in (
        "source_id", "source_name", "source_url_or_location",
        "license_or_permission", "reviewer", "language_id", "language_name",
        "script", "topic_id", "split", "permission_reference",
    ):
        parser.add_argument(f"--{field.replace('_', '-')}", required=True)
    parser.add_argument("--review-status", choices=("pending", "rejected"), default="pending")
    parser.add_argument("--accessed-on", default="")
    parser.add_argument("--notes", default="")
    args = parser.parse_args()
    metadata = {
        field: getattr(args, field)
        for field in (
            "source_id", "source_name", "source_url_or_location",
            "license_or_permission", "reviewer", "language_id", "language_name",
            "script", "topic_id", "split", "permission_reference",
        )
    }
    metadata.update(review_status=args.review_status, accessed_on=args.accessed_on, notes=args.notes)
    try:
        digest = add_record(args.ledger, args.file, metadata)
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        parser.exit(1, f"Error: {exc}\\n")
    print(f"Ledger row added with review_status={args.review_status!r}.")
    print(f"SHA-256: {digest}")
    if args.review_status != "approved":
        print("This record is not eligible for training until a human approves it.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
