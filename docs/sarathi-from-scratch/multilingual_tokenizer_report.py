"""Build per-language held-out tokenizer coverage reports from a JSON manifest.

This measures tokenizer behavior only. It does not measure fluency, comprehension,
factuality, or model quality.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from tokenizer import build_vocabulary, encode as word_encode, decode as word_decode
from subword_tokenizer import BPETokenizer


def _read_manifest(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list) or not data:
        raise ValueError("manifest must be a non-empty JSON array")
    seen = set()
    for index, item in enumerate(data):
        if not isinstance(item, dict):
            raise ValueError(f"entry {index} must be an object")
        for key in ("language_id", "language_name", "train_file", "test_file"):
            if not isinstance(item.get(key), str) or not item[key].strip():
                raise ValueError(f"entry {index} requires non-empty {key}")
        if item["language_id"] in seen:
            raise ValueError(f"duplicate language_id: {item['language_id']}")
        seen.add(item["language_id"])
        if item["train_file"] == item["test_file"]:
            raise ValueError(f"training and test files must differ for {item['language_id']}")
    return data


def _rate(unknown: int, total: int) -> float:
    return unknown / total if total else 0.0


def benchmark_language(entry: dict, base_dir: Path, default_vocab_size: int) -> dict:
    train_path = (base_dir / entry["train_file"]).resolve()
    test_path = (base_dir / entry["test_file"]).resolve()
    if not train_path.is_file() or not test_path.is_file():
        raise ValueError(f"missing train/test file for {entry['language_id']}")
    train_text = train_path.read_text(encoding="utf-8")
    test_text = test_path.read_text(encoding="utf-8")
    if not train_text.strip() or not test_text:
        raise ValueError(f"empty training or test text for {entry['language_id']}")

    vocab, stoi = build_vocabulary(train_text)
    word_ids = word_encode(test_text, stoi)
    word_unknown = sum(token_id == 0 for token_id in word_ids)

    vocab_size = entry.get("bpe_vocab_size", default_vocab_size)
    if not isinstance(vocab_size, int) or isinstance(vocab_size, bool) or vocab_size < 2:
        raise ValueError(f"invalid bpe_vocab_size for {entry['language_id']}")
    bpe = BPETokenizer.train(train_text, vocab_size=vocab_size)
    bpe_ids = bpe.encode(test_text)
    bpe_unknown = sum(token_id == 0 for token_id in bpe_ids)

    return {
        "language_id": entry["language_id"],
        "language_name": entry["language_name"],
        "train_characters": len(train_text),
        "test_characters": len(test_text),
        "word_tokenizer": {
            "vocabulary_size": len(vocab),
            "token_count": len(word_ids),
            "unknown_count": word_unknown,
            "unknown_rate": _rate(word_unknown, len(word_ids)),
            "round_trip_exact": word_decode(word_ids, vocab) == test_text,
        },
        "bpe_tokenizer": {
            "vocabulary_size": len(bpe.vocab),
            "token_count": len(bpe_ids),
            "unknown_count": bpe_unknown,
            "unknown_rate": _rate(bpe_unknown, len(bpe_ids)),
            "round_trip_exact": bpe.decode(bpe_ids) == test_text,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", required=True, help="JSON array of per-language train/test files")
    parser.add_argument("--bpe-vocab-size", type=int, default=512)
    parser.add_argument("--output", help="optional JSON report path")
    args = parser.parse_args()
    if args.bpe_vocab_size < 2:
        parser.error("--bpe-vocab-size must be at least 2")

    manifest_path = Path(args.manifest).resolve()
    entries = _read_manifest(manifest_path)
    results = [
        benchmark_language(entry, manifest_path.parent, args.bpe_vocab_size)
        for entry in entries
    ]
    report = {
        "report_type": "multilingual_tokenizer_coverage",
        "limitations": [
            "Tokenizer coverage is not a measure of language understanding or fluency.",
            "Use genuinely separate, rights-cleared training and held-out test sources.",
            "Results depend on corpus size, domain, script, and vocabulary settings.",
            "This report does not evaluate model loss, factuality, reasoning, or safety.",
        ],
        "languages": results,
    }
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(rendered + "\\n", encoding="utf-8")
    print(rendered)



if __name__ == "__main__":
    main()
