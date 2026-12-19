"""Tests for safe source-file ledger recording."""
from __future__ import annotations

import csv
import hashlib
import tempfile
from pathlib import Path

from validate_source_ledger import REQUIRED
from record_source import add_record


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-record-source-") as tmp:
        root = Path(tmp)
        ledger = root / "ledger.csv"
        source = root / "hindi.txt"
        with ledger.open("w", encoding="utf-8", newline="") as handle:
            csv.DictWriter(handle, fieldnames=REQUIRED).writeheader()
        source.write_text("यह केवल परीक्षण सामग्री है।", encoding="utf-8")
        metadata = {
            "source_id": "fixture-1", "source_name": "Project test fixture",
            "source_url_or_location": "temporary local test file",
            "license_or_permission": "Original project-authored test fixture",
            "review_status": "pending", "reviewer": "Pending human reviewer",
            "language_id": "hi", "language_name": "Hindi", "script": "Devanagari",
            "topic_id": "language", "split": "training",
            "permission_reference": "project-authored test fixture",
            "accessed_on": "2026-12-12", "notes": "synthetic test only",
        }
        digest = add_record(ledger, source, metadata)
        assert digest == hashlib.sha256(source.read_bytes()).hexdigest()
        with ledger.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert len(rows) == 1 and rows[0]["review_status"] == "pending"
        assert rows[0]["content_sha256"] == digest

        # Duplicate content must be rejected even when its source_id differs.
        try:
            add_record(ledger, source, {**metadata, "source_id": "fixture-2"})
        except ValueError as exc:
            assert "exact file content" in str(exc)
        else:
            raise AssertionError("Duplicate file content was accepted.")

        # Empty optional notes must be normalized to a non-empty audit note.
        notes_source = root / "notes-test.txt"
        notes_source.write_text("different synthetic fixture", encoding="utf-8")
        add_record(
            ledger,
            notes_source,
            {**metadata, "source_id": "fixture-notes", "notes": ""},
        )
        with ledger.open("r", encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert rows[-1]["notes"] == "No additional notes provided at registration time."

        # This recorder must never grant approval automatically.
        try:
            add_record(
                ledger,
                source,
                {**metadata, "source_id": "fixture-3", "review_status": "approved"},
            )
        except ValueError as exc:
            assert "cannot be approved" in str(exc)
        else:
            raise AssertionError("Tool allowed automatic approval.")

        # Incomplete metadata must fail with a clear validation error, not KeyError.
        incomplete = dict(metadata)
        incomplete.pop("source_id")
        try:
            add_record(ledger, source, incomplete)
        except ValueError as exc:
            assert "Missing source metadata fields: source_id" in str(exc)
        else:
            raise AssertionError("Missing source metadata was accepted.")

        blank_metadata = {**metadata, "source_name": "   "}
        try:
            add_record(ledger, source, blank_metadata)
        except ValueError as exc:
            assert "must be non-empty text: source_name" in str(exc)
        else:
            raise AssertionError("Blank source metadata was accepted.")

        # Recorder must reject duplicate, unexpected, and malformed ledger columns.
        malformed_ledger = root / "malformed-ledger.csv"
        malformed_ledger.write_text(",".join((*REQUIRED, "source_id")) + "\n", encoding="utf-8")
        try:
            add_record(malformed_ledger, source, {**metadata, "source_id": "duplicate-header"})
        except ValueError as exc:
            assert "duplicate CSV columns: source_id" in str(exc)
        else:
            raise AssertionError("Recorder accepted duplicate ledger headers.")

        malformed_ledger.write_text(",".join((*REQUIRED, "unreviewed_extra")) + "\n", encoding="utf-8")
        try:
            add_record(malformed_ledger, source, {**metadata, "source_id": "extra-header"})
        except ValueError as exc:
            assert "unexpected CSV columns: unreviewed_extra" in str(exc)
        else:
            raise AssertionError("Recorder accepted unexpected ledger headers.")

        malformed_ledger.write_text(",".join(REQUIRED) + "\n" + ",".join(["x"] * (len(REQUIRED) + 1)) + "\n", encoding="utf-8")
        try:
            add_record(malformed_ledger, source, {**metadata, "source_id": "extra-row-value"})
        except ValueError as exc:
            assert "unexpected extra CSV values" in str(exc)
        else:
            raise AssertionError("Recorder accepted a row with extra CSV values.")

        malformed_ledger.write_text(",".join(REQUIRED) + "\nshort-row\n", encoding="utf-8")
        try:
            add_record(malformed_ledger, source, {**metadata, "source_id": "truncated-existing-row"})
        except ValueError as exc:
            assert "missing or blank" in str(exc)
        else:
            raise AssertionError("Recorder accepted a truncated existing ledger row.")

        blank_existing_row = {
            **metadata,
            "source_id": "old-row",
            "accessed_on": "2026-12-12",
            "content_sha256": "a" * 64,
            "notes": "",
        }
        with malformed_ledger.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=REQUIRED)
            writer.writeheader()
            writer.writerow(blank_existing_row)
        try:
            add_record(malformed_ledger, source, {**metadata, "source_id": "blank-existing-row"})
        except ValueError as exc:
            assert "missing or blank notes field" in str(exc)
        else:
            raise AssertionError("Recorder accepted an existing row with blank metadata.")

    print("Sarathi source recorder tests passed.")


if __name__ == "__main__":
    main()
