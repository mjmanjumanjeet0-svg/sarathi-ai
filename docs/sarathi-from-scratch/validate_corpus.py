"""Check a local UTF-8 training corpus and its provenance manifest."""
from __future__ import annotations

import argparse
import json
import unicodedata
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", required=True, help="UTF-8 text corpus")
    parser.add_argument("--manifest", required=True, help="JSON provenance manifest")
    parser.add_argument("--min-chars", type=int, default=100)
    args = parser.parse_args()

    if args.min_chars < 1:
        parser.error("--min-chars must be positive")

    data_path = Path(args.data)
    manifest_path = Path(args.manifest)
    text = data_path.read_text(encoding="utf-8")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

    required = ("source_name", "source_url_or_location", "license_or_permission", "language")
    missing = [key for key in required if not str(manifest.get(key, "")).strip()]
    if missing:
        raise SystemExit("Manifest is missing required fields: " + ", ".join(missing))

    license_text = str(manifest["license_or_permission"]).strip().lower()
    if license_text in {"unknown", "नहीं पता", "n/a", "na"}:
        raise SystemExit("Do not train on this corpus until its license/permission is verified.")

    if len(text) < args.min_chars:
        raise SystemExit(
            f"Corpus has {len(text)} characters; minimum required is {args.min_chars}."
        )

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    unique_lines = set(lines)
    replacement_chars = text.count("\ufffd")
    control_chars = sum(
        1 for character in text
        if unicodedata.category(character) == "Cc" and character not in "\n\r\t"
    )

    print("Corpus validation passed.")
    print("Characters:", len(text))
    print("Non-empty lines:", len(lines))
    print("Unique non-empty lines:", len(unique_lines))
    print(f"Duplicate line rate: {(len(lines) - len(unique_lines)) / max(1, len(lines)):.2%}")
    print("Unicode replacement characters:", replacement_chars)
    print("Unexpected control characters:", control_chars)
    print("Declared language:", manifest["language"])
    print("Declared license/permission:", manifest["license_or_permission"])
    if replacement_chars or control_chars:
        print("Warning: inspect encoding/control-character issues before training.")
    if len(unique_lines) < len(lines):
        print("Warning: repeated lines were found; review possible duplication.")


if __name__ == "__main__":
    main()
