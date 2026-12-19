"""Deterministic local corpus assembly and source-to-corpus lineage verification.

Only approved ledger rows in one split are eligible. Source locations must be
relative local paths under --sources-dir; URLs and path traversal are rejected.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import unicodedata
from pathlib import Path

from validate_source_ledger import REQUIRED, validate_bytes as validate_ledger_bytes

TRANSFORM = "sarathi-corpus-assembly-v1:nfc+lf+one-trailing-newline+ordered-concat"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def load_rows(ledger: Path, split: str) -> tuple[list[dict[str, str]], str]:
    # Validate and parse one immutable byte snapshot so a concurrent ledger
    # replacement cannot make the approval check refer to different CSV rows.
    ledger_bytes = ledger.read_bytes()
    validate_ledger_bytes(ledger_bytes, require_records=True)
    decoded = ledger_bytes.decode("utf-8-sig")
    with io.StringIO(decoded, newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    selected = [row for row in rows if row["split"].strip() == split]
    if not selected:
        raise ValueError(f"No ledger rows found for split={split!r}.")
    if any(row["review_status"].strip() != "approved" for row in selected):
        raise ValueError("Every selected source must have review_status=approved.")
    return selected, sha256_bytes(ledger_bytes)


def resolve_source(root: Path, location: str) -> tuple[Path, str]:
    value = location.strip()
    if not value or "://" in value or value.startswith(("www.", "/", "\\")):
        raise ValueError(f"source_url_or_location must be a relative local file path: {value!r}")
    candidate = (root / value).resolve()
    try:
        relative = candidate.relative_to(root.resolve())
    except ValueError as exc:
        raise ValueError(f"Source path escapes --sources-dir: {value!r}") from exc
    if not candidate.is_file():
        raise ValueError(f"Source file not found: {value!r}")
    return candidate, relative.as_posix()


def assemble(ledger: Path, sources_dir: Path, split: str, output: Path, manifest_path: Path) -> dict:
    rows, ledger_hash = load_rows(ledger, split)
    pieces: list[str] = []
    entries: list[dict[str, str | int]] = []
    for order, row in enumerate(rows, 1):
        source_path, relative = resolve_source(sources_dir, row["source_url_or_location"])
        raw = source_path.read_bytes()
        actual_hash = sha256_bytes(raw)
        expected_hash = row["content_sha256"].strip().lower()
        if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or actual_hash != expected_hash:
            raise ValueError(f"Source SHA-256 mismatch for source_id={row['source_id']!r}.")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Source is not valid UTF-8: {relative}") from exc
        normalized = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
        pieces.append(normalized.rstrip("\n") + "\n")
        entries.append({
            "order": order,
            "source_id": row["source_id"].strip(),
            "relative_path": relative,
            "source_sha256": actual_hash,
        })

    corpus = "".join(pieces).encode("utf-8")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_bytes(corpus)
    manifest = {
        "schema_version": 1,
        "split": split,
        "transform": TRANSFORM,
        "ledger_sha256": ledger_hash,
        "corpus_sha256": sha256_bytes(corpus),
        "source_count": len(entries),
        "sources": entries,
        "limitations": [
            "Hashes prove byte identity, not copyright permission, source authenticity, or factual quality.",
            "A human must independently review legal rights and source suitability.",
        ],
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def reject_duplicate_json_keys(pairs: list[tuple[str, object]]) -> dict:
    """Reject duplicate object keys instead of silently keeping the last value."""
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Lineage manifest contains duplicate JSON key: {key!r}.")
        result[key] = value
    return result


def validate_manifest_structure(recorded: object) -> dict:
    """Reject ambiguous JSON types and unknown/missing manifest fields."""
    if not isinstance(recorded, dict):
        raise ValueError("Lineage manifest must be a JSON object.")
    required = {
        "schema_version", "split", "transform", "ledger_sha256",
        "corpus_sha256", "source_count", "sources", "limitations",
    }
    if set(recorded) != required:
        raise ValueError("Lineage manifest fields do not match the supported schema.")
    if type(recorded["schema_version"]) is not int or recorded["schema_version"] != 1:
        raise ValueError("Unsupported or altered lineage schema/transform.")
    if not isinstance(recorded["split"], str):
        raise ValueError("Lineage manifest split must be text.")
    if not isinstance(recorded["transform"], str):
        raise ValueError("Lineage manifest transform must be text.")
    for field in ("ledger_sha256", "corpus_sha256"):
        value = recorded[field]
        if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
            raise ValueError(f"Lineage manifest {field} must be a lowercase SHA-256 digest.")
    if type(recorded["source_count"]) is not int or recorded["source_count"] < 1:
        raise ValueError("Lineage manifest source_count must be a positive integer.")
    if not isinstance(recorded["sources"], list):
        raise ValueError("Lineage manifest sources must be a list.")
    source_fields = {"order", "source_id", "relative_path", "source_sha256"}
    for index, item in enumerate(recorded["sources"], 1):
        if not isinstance(item, dict) or set(item) != source_fields:
            raise ValueError(f"Lineage manifest source entry {index} has invalid fields.")
        if type(item["order"]) is not int or item["order"] < 1:
            raise ValueError(f"Lineage manifest source entry {index} order must be a positive integer.")
        for field in ("source_id", "relative_path", "source_sha256"):
            if not isinstance(item[field], str) or not item[field]:
                raise ValueError(f"Lineage manifest source entry {index} {field} must be non-empty text.")
        if not re.fullmatch(r"[0-9a-f]{64}", item["source_sha256"]):
            raise ValueError(f"Lineage manifest source entry {index} has invalid SHA-256.")
    if not isinstance(recorded["limitations"], list) or not all(
        isinstance(item, str) for item in recorded["limitations"]
    ):
        raise ValueError("Lineage manifest limitations must be a list of text.")
    return recorded


def verify(ledger: Path, sources_dir: Path, split: str, corpus_path: Path, manifest_path: Path) -> dict:
    try:
        recorded = json.loads(
            manifest_path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_json_keys,
        )
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read lineage manifest: {exc}") from exc
    recorded = validate_manifest_structure(recorded)
    rows, ledger_hash = load_rows(ledger, split)
    if recorded.get("schema_version") != 1 or recorded.get("transform") != TRANSFORM:
        raise ValueError("Unsupported or altered lineage schema/transform.")
    if recorded.get("split") != split:
        raise ValueError("Lineage manifest split does not match requested split.")
    if recorded.get("ledger_sha256") != ledger_hash:
        raise ValueError("Ledger SHA-256 does not match lineage manifest.")
    if not corpus_path.is_file():
        raise ValueError(f"Corpus file not found: {corpus_path}")

    expected_entries: list[dict[str, str | int]] = []
    pieces: list[str] = []
    for order, row in enumerate(rows, 1):
        source_path, relative = resolve_source(sources_dir, row["source_url_or_location"])
        raw = source_path.read_bytes()
        actual_hash = sha256_bytes(raw)
        if actual_hash != row["content_sha256"].strip().lower():
            raise ValueError(f"Source SHA-256 mismatch for source_id={row['source_id']!r}.")
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError(f"Source is not valid UTF-8: {relative}") from exc
        normalized = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
        pieces.append(normalized.rstrip("\n") + "\n")
        expected_entries.append({
            "order": order,
            "source_id": row["source_id"].strip(),
            "relative_path": relative,
            "source_sha256": actual_hash,
        })

    expected_corpus = "".join(pieces).encode("utf-8")
    actual_corpus = corpus_path.read_bytes()
    if recorded.get("sources") != expected_entries or recorded.get("source_count") != len(expected_entries):
        raise ValueError("Lineage source list/order does not match the approved ledger rows.")
    if recorded.get("corpus_sha256") != sha256_bytes(expected_corpus):
        raise ValueError("Lineage manifest corpus hash does not match reconstructed approved sources.")
    if actual_corpus != expected_corpus:
        raise ValueError("Corpus bytes do not equal deterministic assembly of approved sources.")
    if sha256_bytes(actual_corpus) != recorded.get("corpus_sha256"):
        raise ValueError("Corpus SHA-256 does not match lineage manifest.")
    return {
        "status": "verified",
        "split": split,
        "source_count": len(expected_entries),
        "ledger_sha256": ledger_hash,
        "corpus_sha256": sha256_bytes(actual_corpus),
        "transform": TRANSFORM,
        "limitations": [
            "Verification proves the corpus matches these local ledger inputs and transformation.",
            "It does not establish legal rights, source authenticity, reviewer identity, or data quality.",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("assemble", "verify"):
        cmd = sub.add_parser(name)
        cmd.add_argument("--ledger", required=True, type=Path)
        cmd.add_argument("--sources-dir", required=True, type=Path)
        cmd.add_argument("--split", required=True, choices=("training", "validation", "evaluation"))
        cmd.add_argument("--corpus", required=True, type=Path)
        cmd.add_argument("--lineage-manifest", required=True, type=Path)
    args = parser.parse_args()
    try:
        if args.command == "assemble":
            result = assemble(args.ledger, args.sources_dir, args.split, args.corpus, args.lineage_manifest)
            print(json.dumps({"status": "assembled", "split": args.split, "source_count": result["source_count"], "corpus_sha256": result["corpus_sha256"]}, ensure_ascii=False, indent=2))
        else:
            print(json.dumps(verify(args.ledger, args.sources_dir, args.split, args.corpus, args.lineage_manifest), ensure_ascii=False, indent=2))
    except (OSError, UnicodeError, csv.Error, ValueError) as exc:
        print(f"Lineage check failed: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
