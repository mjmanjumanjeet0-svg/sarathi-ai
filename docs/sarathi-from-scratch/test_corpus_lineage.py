"""Regression tests for deterministic source-to-corpus lineage."""
from __future__ import annotations

import csv
import hashlib
import json
import tempfile
from pathlib import Path

from validate_source_ledger import REQUIRED, validate_bytes
from corpus_lineage import assemble, verify


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def row(source_id: str, path: str, data: bytes, split: str = "training") -> dict[str, str]:
    return {
        "source_id": source_id, "source_name": "Synthetic project test",
        "source_url_or_location": path, "license_or_permission": "Original synthetic test fixture",
        "review_status": "approved", "reviewer": "Independent test reviewer",
        "language_id": "hi", "language_name": "Hindi", "script": "Devanagari",
        "topic_id": "language", "accessed_on": "2026-12-19", "split": split,
        "content_sha256": digest(data), "permission_reference": "Synthetic fixture permission",
        "notes": "CI-only synthetic data; not a real corpus.",
    }


def write_ledger(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REQUIRED)
        writer.writeheader()
        writer.writerows(rows)


def must_fail(fn, phrase: str) -> None:
    try:
        fn()
    except (ValueError, OSError, csv.Error) as exc:
        if phrase.casefold() not in str(exc).casefold():
            raise AssertionError(f"Expected {phrase!r}, got {exc!r}") from exc
    else:
        raise AssertionError(f"Expected failure containing {phrase!r}")


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="sarathi-lineage-test-") as tmp:
        root = Path(tmp)
        # Empty CSV header cells must fail clearly rather than leaking parser/type errors.
        malformed_header = (",".join(REQUIRED) + ",\n").encode("utf-8")
        must_fail(lambda: validate_bytes(malformed_header), "header names")
        malformed_csv = (",".join(REQUIRED) + "\n" + '"' + "\n").encode("utf-8")
        must_fail(lambda: validate_bytes(malformed_csv), "unexpected end of data")
        sources = root / "sources"
        sources.mkdir()
        a = "नमस्ते सारथी।\r\n".encode("utf-8")
        b = "यह दूसरा नमूना है।\n\n".encode("utf-8")
        (sources / "a.txt").write_bytes(a)
        (sources / "b.txt").write_bytes(b)
        ledger = root / "ledger.csv"
        corpus = root / "train.txt"
        manifest = root / "train.lineage.json"
        write_ledger(ledger, [row("a", "a.txt", a), row("b", "b.txt", b)])
        result = assemble(ledger, sources, "training", corpus, manifest)
        assert result["source_count"] == 2
        assert verify(ledger, sources, "training", corpus, manifest)["status"] == "verified"
        expected = "नमस्ते सारथी।\nयह दूसरा नमूना है।\n".encode("utf-8")
        assert corpus.read_bytes() == expected

        # Source changed after approval.
        (sources / "a.txt").write_text("बदला हुआ पाठ", encoding="utf-8")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "Source SHA-256 mismatch")
        (sources / "a.txt").write_bytes(a)

        # A changed output is rejected even if the old lineage manifest remains.
        corpus.write_bytes(corpus.read_bytes() + b"extra")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "Corpus bytes do not equal")
        assemble(ledger, sources, "training", corpus, manifest)

        # Changed ledger/order/source set invalidates the ledger fingerprint.
        altered = row("c", "b.txt", b)
        write_ledger(ledger, [row("a", "a.txt", a), altered])
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "Ledger SHA-256")

        # Wrong split cannot reuse another split's manifest.
        write_ledger(ledger, [row("a", "a.txt", a, "validation")])
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "No ledger rows")

        # Unapproved rows fail at ledger validation before assembly.
        pending = row("a", "a.txt", a)
        pending["review_status"] = "pending"
        write_ledger(ledger, [pending])
        must_fail(lambda: assemble(ledger, sources, "training", corpus, manifest), "review_status must be 'approved'")

        # Path traversal and URL inputs cannot be used as local source files.
        escape = row("escape", "../outside.txt", a)
        write_ledger(ledger, [escape])
        must_fail(lambda: assemble(ledger, sources, "training", corpus, manifest), "escapes --sources-dir")

        # A symlink inside the source directory must not smuggle an outside file.
        outside = root / "outside.txt"
        outside.write_bytes(a)
        (sources / "linked-outside.txt").symlink_to(outside)
        symlink_escape = row("symlink-escape", "linked-outside.txt", a)
        write_ledger(ledger, [symlink_escape])
        must_fail(lambda: assemble(ledger, sources, "training", corpus, manifest), "escapes --sources-dir")

        url = row("url", "https://example.invalid/data.txt", a)
        write_ledger(ledger, [url])
        must_fail(lambda: assemble(ledger, sources, "training", corpus, manifest), "relative local file path")

        # A training manifest cannot be reused for the validation split
        # when both splits exist in the same approved ledger.
        train_corpus = root / "train-split.txt"
        train_manifest = root / "train-split.lineage.json"
        val_corpus = root / "validation-split.txt"
        val_manifest = root / "validation-split.lineage.json"
        write_ledger(ledger, [
            row("train-a", "a.txt", a, "training"),
            row("validation-b", "b.txt", b, "validation"),
        ])
        assemble(ledger, sources, "training", train_corpus, train_manifest)
        assemble(ledger, sources, "validation", val_corpus, val_manifest)
        assert verify(ledger, sources, "training", train_corpus, train_manifest)["split"] == "training"
        assert verify(ledger, sources, "validation", val_corpus, val_manifest)["split"] == "validation"
        must_fail(
            lambda: verify(ledger, sources, "training", val_corpus, val_manifest),
            "split does not match",
        )

        # JSON booleans must not pass as integer schema/order/count fields.
        assemble(ledger, sources, "training", corpus, manifest)
        pristine = json.loads(manifest.read_text(encoding="utf-8"))
        for field, value, message in (
            ("schema_version", True, "schema"),
            ("source_count", True, "source_count"),
        ):
            altered_manifest = dict(pristine)
            altered_manifest[field] = value
            manifest.write_text(json.dumps(altered_manifest), encoding="utf-8")
            must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), message)
        altered_manifest = dict(pristine)
        altered_manifest["unexpected"] = "not allowed"
        manifest.write_text(json.dumps(altered_manifest), encoding="utf-8")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "fields")
        altered_manifest = dict(pristine)
        altered_sources = [dict(item) for item in pristine["sources"]]
        altered_sources[0]["order"] = True
        altered_manifest["sources"] = altered_sources
        manifest.write_text(json.dumps(altered_manifest), encoding="utf-8")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "order")

        # Duplicate JSON keys must not be silently accepted by json.loads.
        duplicate_key_text = manifest.read_text(encoding="utf-8").replace(
            '"schema_version": 1,', '"schema_version": 1, "schema_version": 1,', 1
        )
        manifest.write_text(duplicate_key_text, encoding="utf-8")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "duplicate JSON key")

        # Duplicate keys inside nested source objects must also be rejected.
        nested_duplicate_text = manifest.read_text(encoding="utf-8").replace(
            '"source_id": "train-a",', '"source_id": "train-a", "source_id": "forged",', 1
        )
        manifest.write_text(nested_duplicate_text, encoding="utf-8")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "duplicate JSON key")

        # A modified manifest source list cannot be trusted.
        write_ledger(ledger, [row("a", "a.txt", a)])
        assemble(ledger, sources, "training", corpus, manifest)
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["sources"][0]["source_id"] = "forged"
        manifest.write_text(json.dumps(data), encoding="utf-8")
        must_fail(lambda: verify(ledger, sources, "training", corpus, manifest), "source list/order")

    print("Sarathi corpus-lineage tests passed.")


if __name__ == "__main__":
    main()
