"""Small dependency-free BPE tokenizer experiment; not wired into the model."""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path

UNK_TOKEN = "<unk>"


def _graphemes(word: str) -> list[str]:
    """Keep Unicode combining marks attached to the preceding code point."""
    out: list[str] = []
    for char in word:
        if out and unicodedata.category(char).startswith("M"):
            out[-1] += char
        else:
            out.append(char)
    return out


def _segments(text: str) -> list[tuple[str, str]]:
    """Return (kind, value) segments while preserving every source character."""
    from tokenizer import tokenize
    result = []
    for token in tokenize(text):
        if token.isspace():
            kind = "space"
        elif token and (unicodedata.category(token[0]).startswith(("L", "M", "N"))):
            kind = "word"
        else:
            kind = "other"
        result.append((kind, token))
    return result


class BPETokenizer:
    def __init__(self, merges: list[tuple[str, str]], vocab: list[str]):
        self.merges = [tuple(pair) for pair in merges]
        self.vocab = list(vocab)
        self.stoi = {piece: i for i, piece in enumerate(self.vocab)}
        self.ranks = {pair: rank for rank, pair in enumerate(self.merges)}

    @classmethod
    def train(cls, text: str, vocab_size: int = 512) -> "BPETokenizer":
        if vocab_size < 2:
            raise ValueError("vocab_size must be at least 2")
        words = []
        alphabet = set()
        fixed_tokens = set()
        for kind, token in _segments(text):
            if kind == "word":
                units = _graphemes(token)
                if units:
                    words.append(units)
                    alphabet.update(units)
            else:
                fixed_tokens.add(token)
        if not alphabet:
            raise ValueError("training text must contain at least one word character")
        minimum_vocab = 1 + len(alphabet) + len(fixed_tokens)
        if minimum_vocab > vocab_size:
            raise ValueError(f"vocab_size must be at least {minimum_vocab} for this corpus")
        merges: list[tuple[str, str]] = []
        target_merges = vocab_size - minimum_vocab
        for _ in range(target_merges):
            counts: dict[tuple[str, str], int] = {}
            for units in words:
                for pair in zip(units, units[1:]):
                    counts[pair] = counts.get(pair, 0) + 1
            if not counts:
                break
            best = min(counts, key=lambda pair: (-counts[pair], pair))
            if counts[best] < 2:
                break
            merges.append(best)
            merged = best[0] + best[1]
            new_words = []
            for units in words:
                row = []
                i = 0
                while i < len(units):
                    if i + 1 < len(units) and (units[i], units[i + 1]) == best:
                        row.append(merged)
                        i += 2
                    else:
                        row.append(units[i])
                        i += 1
                new_words.append(row)
            words = new_words
        pieces = sorted(alphabet)
        pieces.extend(sorted(fixed_tokens))
        pieces.extend(sorted({a + b for a, b in merges}))
        # Stable unique vocabulary; index zero is reserved for unknown input.
        vocab = [UNK_TOKEN] + list(dict.fromkeys(pieces))
        return cls(merges, vocab)

    def encode(self, text: str) -> list[int]:
        ids = []
        for kind, token in _segments(text):
            if kind != "word":
                ids.append(self.stoi.get(token, 0))
                continue
            units = _graphemes(token)
            for pair in self.merges:
                merged = pair[0] + pair[1]
                row = []
                i = 0
                while i < len(units):
                    if i + 1 < len(units) and (units[i], units[i + 1]) == pair:
                        row.append(merged)
                        i += 2
                    else:
                        row.append(units[i])
                        i += 1
                units = row
            ids.extend(self.stoi.get(unit, 0) for unit in units)
        return ids

    def decode(self, token_ids: list[int]) -> str:
        return "".join(self.vocab[index] for index in token_ids)

    def to_dict(self) -> dict:
        return {"format": "sarathi-bpe-v1", "merges": [list(p) for p in self.merges],
                "vocab": self.vocab}

    def save(self, path: str | Path) -> None:
        Path(path).write_text(json.dumps(self.to_dict(), ensure_ascii=False, indent=2),
                              encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "BPETokenizer":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("format") != "sarathi-bpe-v1" or not isinstance(data.get("merges"), list):
            raise ValueError("unsupported tokenizer file")
        return cls(data["merges"], data["vocab"])
