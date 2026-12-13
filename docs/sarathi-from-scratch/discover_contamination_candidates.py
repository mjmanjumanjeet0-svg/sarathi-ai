"""Generate reproducible, privacy-preserving lexical contamination candidates.

This is a deterministic screen for exact, NFC/whitespace-normalized, and
same-language token-Jaccard near-duplicate lines. It does NOT discover
cross-language translations or semantic equivalence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalise(line: str) -> str:
    return " ".join(unicodedata.normalize("NFC", line).split())


def _tokens(line: str) -> set[str]:
    # Keep Indic combining marks attached to their base letters.
    tokens: set[str] = set()
    current: list[str] = []
    for char in _normalise(line).casefold():
        category = unicodedata.category(char)
        if category[0] in {"L", "N", "M"}:
            current.append(char)
        elif current:
            tokens.add("".join(current))
            current = []
    if current:
        tokens.add("".join(current))
    return tokens

def _jaccard(left: set[str], right: set[str]) -> float:
    union = left | right
    return len(left & right) / len(union) if union else 0.0


def _decode_lines(raw: bytes, path: Path) -> list[tuple[int, str]]:
    try:
        decoded = raw.decode("utf-8")
    except UnicodeError as exc:
        raise ValueError(f"Cannot read UTF-8 dataset file {path}: {exc}") from exc
    return [(number, line.strip()) for number, line in enumerate(decoded.splitlines(), 1) if line.strip()]


def discover(manifest_path: Path, threshold: float = 0.8) -> dict[str, Any]:
    if not 0.5 <= threshold <= 1.0:
        raise ValueError("threshold must be between 0.5 and 1.0")
    try:
        entries = json.loads(manifest_path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read split manifest: {exc}") from exc
    if not isinstance(entries, list) or not entries:
        raise ValueError("Split manifest must be a non-empty JSON array.")

    base = manifest_path.resolve().parent
    test_rows = []
    source_rows = []
    test_revision_parts: list[bytes] = []
    source_revision_parts: list[bytes] = []
    seen_languages = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Each manifest entry must be an object.")
        language = entry.get("language_id")
        if not isinstance(language, str) or not language.strip() or language in seen_languages:
            raise ValueError("Each language_id must be non-empty and unique.")
        seen_languages.add(language)
        for split, field in (("train", "train_file"), ("validation", "validation_file"), ("test", "test_file")):
            relative = entry.get(field)
            if not isinstance(relative, str) or not relative.strip():
                raise ValueError(f"{language} requires {field}.")
            path = (base / relative).resolve()
            try:
                path.relative_to(base)
            except ValueError as exc:
                raise ValueError(f"Dataset path escapes manifest directory: {relative}") from exc
            dataset_id = entry.get(f"{split}_dataset_id", f"{language}-{split}")
            if not isinstance(dataset_id, str) or not dataset_id.strip():
                raise ValueError(f"{language} has invalid {split}_dataset_id.")
            try:
                file_bytes = path.read_bytes()
            except OSError as exc:
                raise ValueError(f"Cannot read dataset file {path}: {exc}") from exc
            rows = [(language, split, dataset_id, number, text) for number, text in _decode_lines(file_bytes, path)]
            if split == "test":
                test_rows.extend(rows)
                test_revision_parts.append(language.encode("utf-8") + bytes([0]) + file_bytes)
            else:
                source_rows.extend(rows)
                source_revision_parts.append(language.encode("utf-8") + bytes([0]) + split.encode("ascii") + bytes([0]) + file_bytes)

    candidates = []
    for test in test_rows:
        tlanguage, _, test_id, test_line, test_text = test
        test_norm = _normalise(test_text)
        test_tokens = _tokens(test_text)
        for source in source_rows:
            slanguage, source_split, source_id, source_line, source_text = source
            source_norm = _normalise(source_text)
            if test_text == source_text:
                kind, score = "exact", 1.0
            elif test_norm == source_norm:
                kind, score = "normalized", 1.0
            elif tlanguage == slanguage:
                score = _jaccard(test_tokens, _tokens(source_text))
                if score < threshold:
                    continue
                kind = "lexical_near_duplicate"
            else:
                # Do not pretend lexical overlap detects translation.
                continue
            identity = "|".join((tlanguage, test_id, str(test_line), slanguage, source_id, str(source_line), kind))
            review_id = "lex-" + _sha(identity.encode("utf-8"))[:20]
            candidates.append({
                "review_id": review_id,
                "test_case_ref": f"{test_id}:line:{test_line}",
                "test_language_id": tlanguage,
                "candidate_source_ref": f"{source_id}:line:{source_line}",
                "source_language_id": slanguage,
                "source_split": source_split,
                "review_type": "preprocessing" if kind in {"exact", "normalized"} else "paraphrase",
                "match_method": kind,
                "similarity_score": round(score, 6),
            })

    candidates.sort(key=lambda item: item["review_id"])
    return {
        "schema_version": 1,
        "record_type": "sarathi_test_contamination_candidate_inventory",
        "status": "complete",
        "inventory_completeness": "partial_methods_only",
        "test_set_revision": _sha(bytes([10]).join(test_revision_parts)),
        "source_set_revision": _sha(bytes([10]).join(source_revision_parts)),
        "discovery_method": f"deterministic exact, NFC/whitespace, and same-language token-Jaccard scan; threshold={threshold}",
        "discovery_run_reference": "record-the-private-run-log-reference",
        "candidate_pairs": candidates,
        "discovery_scope": {
            "test_lines_scanned": len(test_rows),
            "source_lines_scanned": len(source_rows),
            "candidate_count": len(candidates),
            "methods": ["exact", "NFC_whitespace_normalized", "same_language_token_jaccard"],
            "completeness_scope": "all_declared_lexical_methods_completed; not_semantic_or_cross_language_exhaustive",
            "threshold": threshold,
            "cross_language_translation_discovery": "not_implemented",
            "semantic_embedding_discovery": "not_implemented",
            "independent_completeness_verification": False,
        },
        "limitations": [
            "This scan only covers exact, normalized, and same-language lexical near-duplicates.",
            "It does not discover cross-language translations, paraphrases with low lexical overlap, or semantic equivalence.",
            "Every candidate requires qualified human review; no candidate is automatically approved or rejected.",
            "A zero-candidate result is not proof that the test set is uncontaminated.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--jaccard-threshold", type=float, default=0.8)
    args = parser.parse_args()
    report = discover(Path(args.manifest).resolve(), args.jaccard_threshold)
    Path(args.output).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["discovery_scope"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
