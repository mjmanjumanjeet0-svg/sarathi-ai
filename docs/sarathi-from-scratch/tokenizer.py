"""Unicode-aware, whitespace-preserving tokenizer for the Sarathi prototype."""
from __future__ import annotations

import unicodedata


UNK_TOKEN = "<unk>"


def tokenize(text: str) -> list[str]:
    """Group letters with combining marks; keep whitespace and punctuation."""
    tokens: list[str] = []
    current = ""
    current_kind = None

    for character in text:
        category = unicodedata.category(character)
        if character.isspace():
            kind = "space"
        elif category.startswith("L") or category.startswith("M"):
            kind = "word"
        elif category.startswith("N"):
            kind = "number"
        else:
            kind = "punct"

        if kind == "punct":
            if current:
                tokens.append(current)
                current = ""
                current_kind = None
            tokens.append(character)
        elif kind == current_kind and kind in {"space", "word", "number"}:
            current += character
        else:
            if current:
                tokens.append(current)
            current = character
            current_kind = kind

    if current:
        tokens.append(current)
    return tokens


def build_vocabulary(text: str) -> tuple[list[str], dict[str, int]]:
    vocab = [UNK_TOKEN] + sorted(set(tokenize(text)))
    return vocab, {token: index for index, token in enumerate(vocab)}


def encode(text: str, stoi: dict[str, int]) -> list[int]:
    return [stoi.get(token, 0) for token in tokenize(text)]


def decode(token_ids: list[int], vocab: list[str]) -> str:
    return "".join(vocab[index] for index in token_ids if index != 0)
