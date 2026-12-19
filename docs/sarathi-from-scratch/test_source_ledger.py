"""Unit tests for the CSV source-ledger validator."""
from __future__ import annotations

import csv
import tempfile
from pathlib import Path

from validate_source_ledger import REQUIRED, validate


def write_ledger(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REQUIRED)
        writer.writeheader()
        writer.writerows(rows)


def valid_row(source_id: str = "src-1", digest: str = "a" * 64) -> dict[str, str]:
    return {
        "source_id": source_id, "source_name": "Project-authored sample",
        "source_url_or_location": "local test fixture",
        "license_or_permission": "Original project-authored test fixture",
        "review_status": "approved", "reviewer": "Test reviewer",
        "language_id": "hi", "language_name": "Hindi", "script": "Devanagari",
        "topic_id": "language", "accessed_on": "2026-12-12",
        "split": "training", "content_sha256": digest,
        "permission_reference": "project-authored fixture",
        "notes": "synthetic test data only",
    }


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-ledger-test-") as tmp:
        path = Path(tmp) / "ledger.csv"
        write_ledger(path, [])
        result = validate(path)
        assert result["status"] == "empty_template"
        try:
            validate(path, require_records=True)
        except ValueError:
            pass
        else:
            raise AssertionError("Empty ledger was accepted when records were required.")

        write_ledger(path, [valid_row()])
        result = validate(path, require_records=True)
        assert result["source_records"] == 1
        assert result["records_by_split"]["training"] == 1

        # Duplicate and unexpected headers must not be silently accepted.
        path.write_text(",".join((*REQUIRED, "source_id")) + "\\n", encoding="utf-8")
        try:
            validate(path)
        except ValueError as exc:
            assert "Duplicate CSV columns: source_id" in str(exc)
        else:
            raise AssertionError("Duplicate CSV header was accepted.")

        path.write_text(",".join((*REQUIRED, "unreviewed_extra")) + "\\n", encoding="utf-8")
        try:
            validate(path)
        except ValueError as exc:
            assert "Unexpected CSV columns: unreviewed_extra" in str(exc)
        else:
            raise AssertionError("Unexpected CSV header was accepted.")

        write_ledger(path, [valid_row(), valid_row(source_id="src-2", digest="a" * 64)])
        try:
            validate(path)
        except ValueError as exc:
            assert "duplicate content_sha256" in str(exc)
        else:
            raise AssertionError("Duplicate content hash was accepted.")

        rejected = valid_row()
        rejected["review_status"] = "pending"
        write_ledger(path, [rejected])
        try:
            validate(path)
        except ValueError as exc:
            assert "review_status must be 'approved'" in str(exc)
        else:
            raise AssertionError("Unapproved source was accepted.")

        bad_date = valid_row()
        bad_date["accessed_on"] = "12/12/2026"
        write_ledger(path, [bad_date])
        try:
            validate(path)
        except ValueError as exc:
            assert "YYYY-MM-DD" in str(exc)
        else:
            raise AssertionError("Invalid date format was accepted.")

        impossible_date = valid_row()
        impossible_date["accessed_on"] = "2026-02-30"
        write_ledger(path, [impossible_date])
        try:
            validate(path)
        except ValueError as exc:
            assert "real calendar date" in str(exc)
        else:
            raise AssertionError("Impossible calendar date was accepted.")

        # A truncated CSV row must fail cleanly rather than raising AttributeError.
        path.write_text(",".join(REQUIRED) + "\nsrc-1\n", encoding="utf-8")
        try:
            validate(path)
        except ValueError as exc:
            assert "must be non-empty text" in str(exc)
        else:
            raise AssertionError("Truncated CSV row was accepted.")

        blank_notes = valid_row()
        blank_notes["notes"] = ""
        write_ledger(path, [blank_notes])
        try:
            validate(path)
        except ValueError as exc:
            assert "notes must be non-empty text" in str(exc)
        else:
            raise AssertionError("Blank notes field was accepted.")

    print("Sarathi source ledger tests passed.")


if __name__ == "__main__":
    main()
