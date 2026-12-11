"""Compare baseline word-token and BPE token counts on a held-out text file."""
import argparse
from pathlib import Path
from tokenizer import encode as baseline_encode, build_vocabulary
from subword_tokenizer import BPETokenizer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--train", required=True, help="training text used only to fit vocabularies")
    parser.add_argument("--test", required=True, help="separate held-out text")
    parser.add_argument("--vocab-size", type=int, default=512)
    args = parser.parse_args()
    train_text = Path(args.train).read_text(encoding="utf-8")
    test_text = Path(args.test).read_text(encoding="utf-8")
    base_vocab, base_stoi = build_vocabulary(train_text)
    bpe = BPETokenizer.train(train_text, vocab_size=args.vocab_size)
    base_ids = baseline_encode(test_text, base_stoi)
    bpe_ids = bpe.encode(test_text)
    base_unk = sum(i == 0 for i in base_ids)
    bpe_unk = sum(i == 0 for i in bpe_ids)
    print("Held-out tokenizer comparison (not a language-quality score)")
    print(f"Test characters: {len(test_text)}")
    print(f"Baseline word tokens: {len(base_ids)} | unknown: {base_unk}")
    print(f"BPE tokens: {len(bpe_ids)} | unknown: {bpe_unk}")
    print(f"BPE vocabulary entries: {len(bpe.vocab)}")
    if len(test_text):
        print(f"Baseline tokens per character: {len(base_ids) / len(test_text):.4f}")
        print(f"BPE tokens per character: {len(bpe_ids) / len(test_text):.4f}")
    print("Note: fewer tokens do not prove better comprehension or accuracy.")


if __name__ == "__main__":
    main()
