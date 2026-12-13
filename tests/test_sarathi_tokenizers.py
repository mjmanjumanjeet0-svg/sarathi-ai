"""Regression tests for Sarathi's from-scratch tokenizers."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

MODULE_DIR = Path(__file__).resolve().parents[1] / "docs" / "sarathi-from-scratch"
sys.path.insert(0, str(MODULE_DIR))

from tokenizer import UNK_TOKEN, build_vocab, decode, encode, tokenize  # noqa: E402
from subword_tokenizer import BPETokenizer, train_bpe  # noqa: E402


class WordTokenizerTests(unittest.TestCase):
    def test_unicode_hindi_and_punctuation_are_tokenized(self) -> None:
        self.assertEqual(tokenize("नमस्ते, भारत!"), ["नमस्ते", ",", "भारत", "!"])

    def test_vocab_is_deterministic_and_reserves_unknown_id(self) -> None:
        first = build_vocab("भारत भारत भाषा")
        second = build_vocab("भारत भारत भाषा")
        self.assertEqual(first, second)
        self.assertEqual(first[0], UNK_TOKEN)

    def test_unknown_words_map_to_zero(self) -> None:
        vocab = build_vocab("भारत भाषा")
        stoi = {token: index for index, token in enumerate(vocab)}
        self.assertEqual(encode("भारत अज्ञात", stoi)[1], 0)

    def test_word_decode_keeps_common_punctuation_attached(self) -> None:
        vocab = [UNK_TOKEN, "नमस्ते", ",", "भारत", "!"]
        self.assertEqual(decode([1, 2, 3, 4], vocab), "नमस्ते, भारत!")


class BPETokenizerTests(unittest.TestCase):
    def test_bpe_training_and_encoding_are_deterministic(self) -> None:
        merges_a, vocab_a = train_bpe("hello hello help", num_merges=20)
        merges_b, vocab_b = train_bpe("hello hello help", num_merges=20)
        self.assertEqual(merges_a, merges_b)
        self.assertEqual(vocab_a, vocab_b)
        tokenizer = BPETokenizer(merges_a, vocab_a)
        self.assertTrue(tokenizer.encode("hello"))
        self.assertEqual(tokenizer.encode("hello"), tokenizer.encode("hello"))

    def test_bpe_round_trip_preserves_word_content(self) -> None:
        text = "नमस्ते भारत"
        merges, vocab = train_bpe(text, num_merges=100)
        tokenizer = BPETokenizer(merges, vocab)
        self.assertEqual(tokenizer.decode(tokenizer.encode(text)), text)

    def test_bpe_unknown_codepoint_uses_reserved_unknown_id(self) -> None:
        merges, vocab = train_bpe("hello world", num_merges=10)
        tokenizer = BPETokenizer(merges, vocab)
        self.assertIn(0, tokenizer.encode("hello 🧪"))

    def test_invalid_bpe_merge_and_vocab_are_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly two"):
            BPETokenizer([["only-one"]], [UNK_TOKEN])
        with self.assertRaisesRegex(ValueError, "reserve ID 0"):
            BPETokenizer([], ["not-unknown"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
