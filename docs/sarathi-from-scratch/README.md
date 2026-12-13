# Sarathi from-scratch model track

This directory contains an early, small decoder-only Transformer research baseline.
It is separate from the production Sarathi web app and does not replace the external
model provider currently used by the app.

## Current components

- `model.py`: compact causal GPT architecture (`SarathiTinyGPT`) with token and
  positional embeddings, pre-normalized Transformer blocks, causal self-attention,
  and a tied input/output embedding matrix.
- `tokenizer.py`: deterministic Unicode word/punctuation tokenizer. Unicode letters,
  combining marks, and numbers stay together so Indic matras are not split off.
- `subword_tokenizer.py`: small Unicode-code-point BPE trainer and encoder.\n- `train.py`: reproducible PyTorch training loop with separate train/validation data, gradient clipping, atomic checkpoints, and resume support.\n- `benchmark_checkpoints.py`: compares two locally created checkpoints on the same
  held-out text. It is diagnostic only; loss and speed do not prove factuality,
  reasoning, safety, or general language ability.
- `audit_multilingual_splits.py`: checks dataset split structure, file identity,
  and normalized exact-line overlap before model evaluation.

## Current status and limitations

The architecture and tokenizer foundations exist, and their current static/regression
checks run in GitHub Actions. A complete training pipeline, checked-in dataset manifest,
verified training corpus, model checkpoint, and standalone inference service are not
yet present. The benchmark script therefore cannot be treated as proof that a trained
Sarathi model already exists.

This is a small research baseline, not a model comparable to large general-purpose
assistants. Building a capable multilingual assistant requires substantial licensed
training data, compute, evaluation, safety work, and iterative training. Do not describe
the prototype as trained, production-ready, or better than existing frontier models.

## Check the current foundations

From the repository root:

```bash
python tests/test_multilingual_split_audit.py
python tests/test_sarathi_tokenizers.py
python -m py_compile docs/sarathi-from-scratch/model.py docs/sarathi-from-scratch/tokenizer.py docs/sarathi-from-scratch/subword_tokenizer.py
```

The model implementation requires PyTorch. The tokenizer tests and dataset-audit tests
use the Python standard library.


## Run a small local training experiment

Install a compatible PyTorch build for your operating system and hardware, then provide
two separate UTF-8 text files containing data you are authorized to use. Both files must
contain at least `seq-len + 1` tokens after tokenization.

Word-tokenizer example:

```bash
python docs/sarathi-from-scratch/train.py \
  --train /path/to/permissioned-train.txt \
  --validation /path/to/permissioned-validation.txt \
  --tokenizer word \
  --seq-len 64 --batch-size 4 --max-steps 200 \
  --output /path/to/sarathi-tiny-checkpoint.pt
```

BPE experiment: add `--tokenizer bpe --bpe-merges 300`. The vocabulary and BPE
merges are fitted only on the training text. Validation text is encoded with that
fitted tokenizer and is used only for loss estimation.

Resume from a checkpoint created by this script, keeping the same training data,
tokenizer, and model dimensions:

```bash
python docs/sarathi-from-scratch/train.py \
  --train /path/to/permissioned-train.txt \
  --validation /path/to/permissioned-validation.txt \
  --resume /path/to/sarathi-tiny-checkpoint.pt \
  --max-steps 400 \
  --output /path/to/sarathi-tiny-checkpoint.pt
```

The requested `--max-steps` must be greater than the checkpoint step. Checkpoints
are written atomically at the configured log interval and at the final step. Resume
files use PyTorch serialization; load only checkpoints you created or otherwise trust.
Use a third, untouched test split for final evaluation. Do not place private, personal,
or unlicensed data in training files.

The training engine is not run by CI because PyTorch installation and hardware vary.
CI checks its Python syntax and static training contracts; an actual training run and
model-quality evaluation remain outstanding.

## Required next stages

1. Add a reproducible `train.py` with deterministic seeds, train/validation separation,
   gradient clipping, checkpoint resume, and clear CPU/GPU selection.
2. Add a versioned dataset manifest recording language, source URL/name, license or
   permission basis, collection date, split paths, and content hashes.
3. Use only data with documented permission or a suitable open license. Keep test data
   held out from training and vocabulary fitting.
4. Add evaluation that reports held-out loss/perplexity per language, unknown-token
   rates, and sample quality checks without presenting these metrics as proof of
   factual accuracy or reasoning.
4. Add safety, privacy, memorization, and factuality evaluations before any public
   deployment or connection to the Sarathi app.
5. Only after those gates pass, design an inference API and compare it against the
   current provider-backed app using measured quality, latency, and operating cost.

## Checkpoint compatibility

The benchmark expects a trusted local PyTorch checkpoint containing at least:

- `config`: constructor arguments accepted by `SarathiTinyGPT`
- `vocab`: token list with `<unk>` at ID zero
- `model_state`: model state dictionary

For BPE checkpoints it additionally expects `tokenizer_type: "bpe"` and
`tokenizer_data` containing `merges` and `vocab`. Only load checkpoints created
or obtained from a trusted source; PyTorch checkpoint loading can execute code.
