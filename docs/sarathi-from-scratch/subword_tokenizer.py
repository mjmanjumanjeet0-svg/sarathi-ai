"""Small deterministic byte-independent BPE tokenizer for Unicode text.

This implementation operates on Unicode code points, not UTF-8 bytes. It is a
compact research baseline; production tokenizers need broader normalization and
coverage tests.
"""
from __future__ import annotations

from collections import Counter
from typing import Iterable

from tokenizer import TOKEN_PATTERN, UNK_TOKEN


END_OF_WORD = "</w>"


def _merge_sequence(sequence: tuple[str, ...], pair: tuple[str, str]) -> tuple[str, ...]:
    merged: list[str] = []
    index = 0
    while index < len(sequence):
        if index + 1 < len(sequence) and sequence[index] == pair[0] and sequence[index + 1] == pair[1]:
            merged.append(pair[0] + pair[1])
            index += 2
        else:
            merged.append(sequence[index])
            index += 1
    return tuple(merged)


def train_bpe(text: str, num_merges: int = 1000) -> tuple[list[list[str]], list[str]]:
    """Learn frequency-weighted adjacent-symbol merges from the supplied training text."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if num_merges < 0:
        raise ValueError("num_merges cannot be negative")

    words = Counter(tuple(list(token) + [END_OF_WORD]) for token in TOKEN_PATTERN.findall(text))
    merges: list[list[str]] = []
    for _ in range(num_merges):
        pair_counts: Counter[tuple[str, str]] = Counter()
        for sequence, frequency in words.items():
            for index in range(len(sequence) - 1):
                pair_counts[(sequence[index], sequence[index + 1])] += frequency
        if not pair_counts:
            break
        best_pair = min(pair_counts, key=lambda pair: (-pair_counts[pair], pair))
        merged_words: Counter[tuple[str, ...]] = Counter()
        for sequence, frequency in words.items():
            merged_words[_merge_sequence(sequence, best_pair)] += frequency
        words = merged_words
        merges.append([best_pair[0], best_pair[1]])

    learned_symbols = {symbol for sequence in words for symbol in sequence}
    vocab = [UNK_TOKEN, *sorted(learned_symbols - {UNK_TOKEN})]
    return merges, vocab


class BPETokenizer:
    def __init__(self, merges: Iterable[Iterable[str]], vocab: list[str] | dict[str, int]):
        normalized_merges = []
        for merge in merges:
            pair = tuple(merge)
            if len(pair) != 2 or not all(isinstance(part, str) and part for part in pair):
                raise ValueError("each BPE merge must contain exactly two non-empty strings")
            normalized_merges.append((pair[0], pair[1]))
        self.merges = normalized_merges

        if isinstance(vocab, dict):
            ordered = sorted(vocab.items(), key=lambda item: item[1])
            self.vocab = [token for token, _ in ordered]
            if [index for _, index in ordered] != list(range(len(ordered))):
                raise ValueError("vocabulary IDs must be contiguous and start at zero")
        else:
            self.vocab = list(vocab)
        if not self.vocab or self.vocab[0] != UNK_TOKEN:
            raise ValueError("vocabulary must reserve ID 0 for <unk>")
        if len(set(self.vocab)) != len(self.vocab):
            raise ValueError("vocabulary tokens must be unique")
        self.stoi = {token: index for index, token in enumerate(self.vocab)}

    def _encode_word(self, word: str) -> list[str]:
        symbols = list(word) + [END_OF_WORD]
        for pair in self.merges:
            symbols = list(_merge_sequence(tuple(symbols), pair))
        return symbols

    def encode(self, text: str) -> list[int]:
        if not isinstance(text, str):
            raise TypeError("text must be a string")
        ids: list[int] = []
        for word in TOKEN_PATTERN.findall(text):
            ids.extend(self.stoi.get(symbol, 0) for symbol in self._encode_word(word))
        return ids

    def decode(self, token_ids: Iterable[int]) -> str:
        pieces: list[str] = []
        current = ""
        for token_id in token_ids:
            if not isinstance(token_id, int) or token_id < 0 or token_id >= len(self.vocab):
                token = UNK_TOKEN
            else:
                token = self.vocab[token_id]
            current += token.replace(END_OF_WORD, "")
            if END_OF_WORD in token:
                pieces.append(current)
                current = ""
        if current:
            pieces.append(current)
        return " ".join(pieces)
