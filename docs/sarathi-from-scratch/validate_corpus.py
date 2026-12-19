"""Check a local UTF-8 training corpus and its provenance manifest."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path

from tokenizer import tokenize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="UTF-8 text corpus")
    parser.add_argument("--manifest", required=True, help="JSON provenance manifest")
    parser.add_argument("--min-chars", type=int, default=100)
    parser.add_argument("--language-catalog", help="Optional multilingual_catalog.json")
    args = parser.parse_args()

    if args.min_chars < 1:
        parser.error("--min-chars must be positive")

    data_path = Path(args.data)
    manifest_path = Path(args.manifest)
    try:
        text = data_path.read_text(encoding="utf-8")
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as error:
        raise SystemExit(f"Corpus must be valid UTF-8: {error}") from error
    except json.JSONDecodeError as error:
        raise SystemExit(f"Manifest must be valid JSON: {error}") from error

    if not isinstance(manifest, dict):
        raise SystemExit("Manifest must contain a JSON object.")

    required = (
        "source_name", "source_url_or_location", "license_or_permission",
        "language", "review_status", "reviewer", "permission_reference", "content_sha256",
    )
    invalid = [
        key for key in required
        if not isinstance(manifest.get(key), str) or not manifest[key].strip()
    ]
    if invalid:
        raise SystemExit("Manifest fields must be non-empty strings: " + ", ".join(invalid))
    declared_hash = manifest["content_sha256"].strip().lower()
    actual_hash = hashlib.sha256(data_path.read_bytes()).hexdigest()
    if not re.fullmatch(r"[0-9a-f]{64}", declared_hash):
        raise SystemExit("Manifest content_sha256 must be a 64-character SHA-256 hex digest.")
    if declared_hash != actual_hash:
        raise SystemExit("Corpus SHA-256 does not match the reviewed manifest content_sha256.")

    if manifest["review_status"] != "approved":
        raise SystemExit(
            "Do not train on this corpus: review_status must be approved "
            "after a human has checked the source and reuse permission."
        )
    if manifest["reviewer"].strip().casefold() in {"unknown", "none", "pending", "tbd"}:
        raise SystemExit("Manifest must identify the human reviewer.")
    if manifest["permission_reference"].strip().casefold() in {"unknown", "none", "pending", "tbd"}:
        raise SystemExit("Manifest must include the exact license or written permission reference.")

    if args.language_catalog:
        try:
            catalog = json.loads(Path(args.language_catalog).read_text(encoding="utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise SystemExit(f"Language catalog must be valid UTF-8 JSON: {error}") from error
        if not isinstance(catalog, dict) or not isinstance(catalog.get("languages"), list):
            raise SystemExit("Language catalog must contain a languages array.")
        language_id = str(manifest.get("language_id", "")).strip()
        if not language_id:
            raise SystemExit("Manifest must include language_id when --language-catalog is used.")
        known_ids = {
            item.get("id") for item in catalog["languages"]
            if isinstance(item, dict) and isinstance(item.get("id"), str)
        }
        if language_id not in known_ids:
            raise SystemExit(f"Unknown language_id in manifest: {language_id}")
        print("Validated language ID:", language_id)
    license_text = str(manifest["license_or_permission"]).strip().lower()
    if license_text in {"unknown", "नहीं पता", "n/a", "na"}:
        raise SystemExit("Do not train on this corpus until its license/permission is verified.")

    if len(text) < args.min_chars:
        raise SystemExit(
            f"Corpus has {len(text)} characters; minimum required is {args.min_chars}."
        )
    if not text.strip():
        raise SystemExit("Corpus contains no non-whitespace text.")

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    unique_lines = set(lines)
    tokens = tokenize(text)
    unique_tokens = set(tokens)
    replacement_chars = text.count("\ufffd")
    control_chars = sum(
        1 for character in text
        if unicodedata.category(character) == "Cc" and character not in "\n\r\t"
    )
    whitespace_chars = sum(1 for character in text if character.isspace())
    longest_line = max((len(line) for line in lines), default=0)
    duplicate_line_rate = (len(lines) - len(unique_lines)) / max(1, len(lines))
    duplicate_token_rate = (len(tokens) - len(unique_tokens)) / max(1, len(tokens))

    print("Corpus validation passed.")
    print("Characters:", len(text))
    print("Non-empty lines:", len(lines))
    print("Unique non-empty lines:", len(unique_lines))
    print(f"Duplicate line rate: {duplicate_line_rate:.2%}")
    print("Tokens:", len(tokens))
    print("Unique tokens:", len(unique_tokens))
    print(f"Repeated-token rate: {duplicate_token_rate:.2%}")
    print("Whitespace characters:", whitespace_chars)
    print("Longest non-empty line:", longest_line)
    print("Unicode replacement characters:", replacement_chars)
    print("Unexpected control characters:", control_chars)
    print("Declared language:", manifest["language"])
    print("Declared license/permission:", manifest["license_or_permission"])
    if replacement_chars or control_chars:
        print("Warning: inspect encoding/control-character issues before training.")
    if duplicate_line_rate > 0.10:
        print("Warning: more than 10% of non-empty lines are duplicates.")
    if duplicate_token_rate > 0.95:
        print("Warning: token variety is very low; inspect corpus diversity.")
    print("Reminder: this report does not independently verify copyright or permissions.")


if __name__ == "__main__":
    main()
