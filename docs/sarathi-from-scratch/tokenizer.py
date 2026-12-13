"""Deterministic Unicode-aware word/punctuation tokenizer for the tiny GPT baseline."""
from __future__ import annotations

import unicodedata
from collections import Counter
from typing import Iterable

UNK_TOKEN = "<unk>"


def tokenize(text: str) -> list[str]:
    """Split on Unicode letter/mark/number boundaries without breaking Indic matras."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    tokens: list[str] = []
    current: list[str] = []

    def flush() -> None:
        if current:
            tokens.append("".join(current))
            current.clear()

    for character in text:
        category = unicodedata.category(character)
        if category[0] in {"L", "M", "N"} or category == "Pc":
            current.append(character)
        else:
            flush()
            if not character.isspace():
                tokens.append(character)
    flush()
    return tokens


def build_vocab(text: str | Iterable[str], min_frequency: int = 1) -> list[str]:
    """Build a stable vocabulary; ID 0 is always reserved for unknown tokens."""
    if min_frequency < 1:
        raise ValueError("min_frequency must be at least 1")
    source = text if isinstance(text, str) else "\n".join(text)
    counts = Counter(tokenize(source))
    tokens = sorted(token for token, count in counts.items() if count >= min_frequency and token != UNK_TOKEN)
    return [UNK_TOKEN, *tokens]


def encode(text: str, stoi: dict[str, int]) -> list[int]:
    if not isinstance(stoi, dict) or UNK_TOKEN not in stoi:
        raise ValueError("stoi must be a token-to-id mapping containing <unk> at ID 0")
    if stoi[UNK_TOKEN] != 0:
        raise ValueError("<unk> must have token ID 0")
    return [stoi.get(token, 0) for token in tokenize(text)]


def decode(token_ids: Iterable[int], vocab: list[str]) -> str:
    if not vocab or vocab[0] != UNK_TOKEN:
        raise ValueError("vocabulary must reserve ID 0 for <unk>")
    tokens = []
    for token_id in token_ids:
        if not isinstance(token_id, int) or token_id < 0 or token_id >= len(vocab):
            tokens.append(UNK_TOKEN)
        else:
            tokens.append(vocab[token_id])
    output = ""
    for token in tokens:
        if token in {".", ",", "!", "?", ":", ";", "%", ")", "]", "}"}:
            output += token
        elif token in {"(", "[", "{"}:
            output += (" " if output else "") + token
        else:
            output += (" " if output else "") + token
    return output
