"""Correctness tests for the isolated BPE tokenizer experiment."""
import json
import tempfile
from pathlib import Path
from subword_tokenizer import BPETokenizer, UNK_TOKEN


def main():
    corpus = ("नमस्ते भारत। भारत महान है। हिन्दी भाषा। भोजपुरी भाषा प्यारी बा। "
              "मैथिली भाषा सुन्दर अछि। বাংলা தமிழ் ਪੰਜਾਬੀ اردو English 123!\n"
              "क़लम और फ़सल 🙂 — ✓ - " * 8)
    tokenizer = BPETokenizer.train(corpus, vocab_size=128)
    samples = [
        "नमस्ते भारत।",
        "हिन्दी भाषा।",
        "भोजपुरी भाषा प्यारी बा।",
        "मैथिली भाषा सुन्दर अछि।",
        "हिन्दी-English 123!\n",
        "क़लम और फ़सल 🙂",
        "বাংলা தமிழ் ਪੰਜਾਬੀ اردو",
    ]
    for sample in samples:
        decoded = tokenizer.decode(tokenizer.encode(sample))
        if decoded != sample:
            raise AssertionError(f"Round trip mismatch: {sample!r} -> {decoded!r}")
    unknown_ids = tokenizer.encode("Ω")
    if tokenizer.decode(unknown_ids) != UNK_TOKEN:
        raise AssertionError("Out-of-vocabulary characters must remain visible as <unk>")
    if len(tokenizer.vocab) > 128:
        raise AssertionError("Vocabulary exceeded configured limit")
    if tokenizer.vocab[0] != UNK_TOKEN:
        raise AssertionError("Unknown token must be reserved at index zero")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "tokenizer.json"
        tokenizer.save(path)
        restored = BPETokenizer.load(path)
        for sample in samples:
            if restored.encode(sample) != tokenizer.encode(sample):
                raise AssertionError("Save/load changed tokenization")
        malformed = Path(tmp) / "malformed.json"
        malformed.write_text(json.dumps({
            "format": "sarathi-bpe-v1", "merges": [["x", "y"]],
            "vocab": ["<unk>", "x"],
        }), encoding="utf-8")
        try:
            BPETokenizer.load(malformed)
        except ValueError:
            pass
        else:
            raise AssertionError("Malformed merge data should be rejected")
    for invalid_ids in ([-1], [len(tokenizer.vocab)], [True], ["0"]):
        try:
            tokenizer.decode(invalid_ids)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Invalid token IDs should be rejected: {invalid_ids!r}")
    try:
        BPETokenizer.train("   !!!", vocab_size=64)
    except ValueError:
        pass
    else:
        raise AssertionError("Empty word corpus should be rejected")
    print("Sarathi BPE tokenizer tests passed.")


if __name__ == "__main__":
    main()
