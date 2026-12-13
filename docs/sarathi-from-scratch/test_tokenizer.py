"""Focused correctness tests for the baseline Unicode tokenizer."""
from tokenizer import UNK_TOKEN, build_vocabulary, decode, encode, tokenize


def main() -> None:
    samples = [
        "",
        "नमस्ते सारथी।",
        "किताबें पढ़ना",
        "हिन्दी-English 123!",
        "क़लम और फ़सल",
        "বাংলা தமிழ் ਪੰਜਾਬੀ اردو",
        "line one\nline two\t",
        "emoji 🙂 and symbols — ✓",
    ]
    for sample in samples:
        tokens = tokenize(sample)
        if "".join(tokens) != sample:
            raise AssertionError(f"Tokenizer changed source text: {sample!r} -> {tokens!r}")

    expected = ["किताबें", " ", "पढ़ना"]
    if tokenize("किताबें पढ़ना") != expected:
        raise AssertionError("Hindi word and whitespace boundaries changed.")

    text = "नमस्ते सारथी। हिन्दी-English 123!"
    vocab, stoi = build_vocabulary(text)
    ids = encode(text, stoi)
    if decode(ids, vocab) != text:
        raise AssertionError("Known-token encode/decode round trip failed.")

    unknown_ids = encode("यह नया शब्द है", stoi)
    if 0 not in unknown_ids:
        raise AssertionError("Out-of-vocabulary text did not use UNK_TOKEN.")
    if UNK_TOKEN not in decode(unknown_ids, vocab):
        raise AssertionError("Decoding silently discarded unknown-token markers.")

    print("Sarathi tokenizer tests passed.")


if __name__ == "__main__":
    main()
