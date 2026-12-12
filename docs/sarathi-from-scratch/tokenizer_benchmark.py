"""Compare tokenizer coverage, token counts, and encode throughput on held-out text."""
import argparse
import time
from pathlib import Path
from tokenizer import encode as baseline_encode, build_vocabulary
from subword_tokenizer import BPETokenizer


def measure(encode, text, repeats):
    start = time.perf_counter()
    token_count = 0
    for _ in range(repeats):
        token_count = len(encode(text))
    elapsed = time.perf_counter() - start
    return token_count, elapsed, (len(text) * repeats / elapsed if elapsed else 0.0)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", required=True, help="training text used only to fit vocabularies")
    parser.add_argument("--test", required=True, help="separate held-out text")
    parser.add_argument("--vocab-size", type=int, default=512)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be at least 1")
    train_text = Path(args.train).read_text(encoding="utf-8")
    test_text = Path(args.test).read_text(encoding="utf-8")
    base_vocab, base_stoi = build_vocabulary(train_text)
    bpe = BPETokenizer.train(train_text, vocab_size=args.vocab_size)
    base_encode_test = lambda text: baseline_encode(text, base_stoi)
    base_ids = base_encode_test(test_text)
    bpe_ids = bpe.encode(test_text)
    base_count, base_seconds, base_chars_sec = measure(base_encode_test, test_text, args.repeats)
    bpe_count, bpe_seconds, bpe_chars_sec = measure(bpe.encode, test_text, args.repeats)
    base_unk = sum(i == 0 for i in base_ids)
    bpe_unk = sum(i == 0 for i in bpe_ids)
    print("Held-out tokenizer comparison (not a language-quality score)")
    print(f"Test characters: {len(test_text)} | repeats: {args.repeats}")
    print(f"Baseline word tokens: {len(base_ids)} | unknown: {base_unk}")
    print(f"BPE tokens: {len(bpe_ids)} | unknown: {bpe_unk}")
    print(f"Baseline vocabulary entries: {len(base_vocab)}")
    print(f"BPE vocabulary entries: {len(bpe.vocab)}")
    if base_ids:
        print(f"Baseline unknown-token rate: {base_unk / len(base_ids):.2%}")
    if bpe_ids:
        print(f"BPE unknown-token rate: {bpe_unk / len(bpe_ids):.2%}")
    if len(test_text):
        print(f"Baseline tokens per character: {len(base_ids) / len(test_text):.4f}")
        print(f"BPE tokens per character: {len(bpe_ids) / len(test_text):.4f}")
    print(f"Baseline encode time: {base_seconds:.6f}s | characters/second: {base_chars_sec:.1f}")
    print(f"BPE encode time: {bpe_seconds:.6f}s | characters/second: {bpe_chars_sec:.1f}")
    print("Timing is a local microbenchmark; compare on the same machine and corpus.")
    print("Fewer tokens or faster encoding do not prove better comprehension or accuracy.")


if __name__ == "__main__":
    main()
