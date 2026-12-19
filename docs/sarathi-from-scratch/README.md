# Sarathi From-Scratch Language Model (Prototype 0.1)

This folder contains an educational, randomly initialized, word-token causal Transformer language model. It does **not** download or use pretrained model weights.

## What it does
- Supports the original Unicode-aware word tokenizer and an optional corpus-trained BPE subword tokenizer.
- Preserves whitespace and punctuation; BPE keeps combining marks attached to preceding characters in its educational segmentation scheme.
- Trains a small decoder-style Transformer to predict the next token.
- Saves learned parameters and vocabulary in a checkpoint.
- Generates text from a prompt using the trained checkpoint.

This is a small research prototype, not a ChatGPT-equivalent system. Its output quality is limited by the tiny model, training data, and available compute. It may produce incorrect text.

## Requirements
- Python 3.10+
- PyTorch 2.x

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## Check a training corpus first

Create a provenance manifest using `data_manifest.example.json`, then run:

```bash
python validate_corpus.py --data data.txt --manifest data_manifest.json --language-catalog multilingual_catalog.json
```

The corpus manifest records the exact assembled corpus fingerprint and its human-reviewed source/permission declaration. The source ledger separately records one row per approved source file and its SHA-256. Before normal training, assemble each split locally with `corpus_lineage.py` and retain its lineage manifest. For example:

`bash
python corpus_lineage.py assemble --ledger data_source_ledger.csv --sources-dir approved_sources --split training --corpus train.txt --lineage-manifest train.lineage.json
python corpus_lineage.py assemble --ledger data_source_ledger.csv --sources-dir approved_sources --split validation --corpus validation.txt --lineage-manifest validation.lineage.json
`

`train.py` now requires both the reviewed corpus manifest and source-to-corpus lineage inputs for normal training: `--manifest`, `--source-ledger`, `--sources-dir`, and `--lineage-manifest`. If validation data is supplied, it also requires its separate `--validation-manifest`, `--validation-source-ledger`, `--validation-sources-dir`, and `--validation-lineage-manifest`. The trainer reconstructs the corpus from the approved ledger rows and actual local source bytes, checks split identity and exact output bytes, and stops before training if any input or manifest differs. Checkpoint metadata records training/validation corpus, provenance-manifest, ledger, and lineage-manifest fingerprints; resume rejects changed fingerprints. `--smoke-test-only` remains restricted to the repository fixture and cannot be combined with provenance/lineage inputs. The lineage hashes establish byte identity and reproducible assembly only; they do not establish legal rights, source authenticity, reviewer identity, or content quality. A human must independently verify all source reuse permissions and suitability before any real corpus is used.

## Track and validate data sources

Start with the blank `data_source_ledger.template.csv`. Keep one row per source/document and record its exact origin, language, topic, review status, permission reference, split, and SHA-256 checksum. Do not mark a source approved unless a human has checked the actual reuse terms or documented permission.

Validate the ledger before ingestion:

```bash
python validate_source_ledger.py --ledger data_source_ledger.csv
```

Use `--require-records` when a non-empty ledger is required. The validator checks required fields, approved review status, split names, date format, duplicate source IDs, and exact content hashes. It does not provide legal advice or independently verify licenses, permissions, source authenticity, facts, language, or reviewer expertise. The separate JSONL split audit remains necessary for cross-split source/hash overlap checks.

To register a local source file and calculate its SHA-256 automatically, use:

```bash
python record_source.py --ledger data_source_ledger.csv --file path/to/source.txt --source-id hindi-book-001 --source-name "Book title" --source-url-or-location "Exact source URL or local origin" --license-or-permission "Exact license name or written permission details" --reviewer "Reviewer name" --language-id hi --language-name Hindi --script Devanagari --topic-id language --split training --permission-reference "URL or document reference"
```

The recorder defaults to `pending` and deliberately refuses to mark new records approved. A human must verify the permission and content, then update the review record before the validator accepts it. It refuses duplicate source IDs and exact file hashes. It records a checksum of the file bytes; it does not copy, publish, fetch, or train on the source file.

## Train
Place UTF-8 training text in `data.txt` (more clean, licensed, high-quality text generally helps). The file should contain substantially more text than a few example sentences.

```bash
python train.py --data data.txt --manifest data_manifest.json --source-ledger data_source_ledger.csv --sources-dir approved_sources --lineage-manifest train.lineage.json --steps 1000
```

To train a fresh model with the optional BPE subword tokenizer instead of the default word tokenizer:

```bash
python train.py --data data.txt --manifest data_manifest.json --source-ledger data_source_ledger.csv --sources-dir approved_sources --lineage-manifest train.lineage.json --tokenizer bpe --bpe-vocab-size 512 --steps 1000
```

The BPE vocabulary and merge rules are stored in the checkpoint and reused by generation and evaluation. Resuming requires the same tokenizer mode, BPE vocabulary settings, training text, and model configuration. The default remains `--tokenizer word` so existing checkpoints and workflows continue to work. BPE changes the token IDs and model vocabulary, so a BPE model must be trained from scratch; do not reuse word-tokenizer weights with it.

For periodic validation during training, provide a **separate** UTF-8 file that is not present in the training corpus:

```bash
python train.py --data train.txt --manifest train_manifest.json --source-ledger data_source_ledger.csv --sources-dir approved_sources --lineage-manifest train.lineage.json --validation-data validation.txt --validation-manifest validation_manifest.json --validation-source-ledger data_source_ledger.csv --validation-sources-dir approved_sources --validation-lineage-manifest validation.lineage.json --steps 1000 --eval-interval 100
```

The trainer reports `train_loss` and (when enabled) `val_loss` at the chosen interval. Keep validation text genuinely held out; do not copy passages from the training file into it. Validation loss measures next-token prediction on that file only—it is not a score for factual accuracy, reasoning, or general intelligence.

At the end of each run, the trainer also reports and saves:
- Elapsed time for the training phase, including periodic validation but excluding model/data setup.
- Completed optimizer steps and an estimated token count / tokens per second. The estimate is `batch_size × sequence_length × steps`; it is a useful run-to-run indicator, not an exact count of non-padding or unique tokens; its elapsed-time denominator includes periodic validation.
- Final training loss and the last measured held-out validation loss.
- Peak CUDA tensor memory allocated, when running on CUDA. This field is `null` on CPU; it is not a measurement of total system RAM or all GPU memory.
These metrics describe the current run only. When resuming, they describe the newly completed segment, while the checkpoint's saved step remains the total step count.

For a quick smoke test only:

```bash
python train.py --data sample_data.txt --smoke-test-only --steps 20 --batch-size 4 --seq-len 32
```

A checkpoint is written to `sarathi_tiny.pt`. It stores model weights, optimizer state, training step, vocabulary/configuration, random-number-generator state, experiment metadata, and metrics for the latest training run.

Export the latest checkpoint metadata and metrics as a portable, human-readable JSON experiment record:

```bash
python export_experiment_record.py --checkpoint sarathi_tiny.pt --output experiment_record.json
```

The record includes a SHA-256 fingerprint of the checkpoint, model configuration, tokenizer type, data fingerprints, runtime metadata, and the metrics for the latest run. Re-export after each training/resume run because the checkpoint and its latest-run metrics change. The exporter atomically replaces the chosen JSON output file; keep a separate output filename for each run if you want an archive. It loads a PyTorch checkpoint, so use only checkpoints created locally by this project's `train.py`; never process untrusted checkpoint files. The JSON record improves experiment traceability but does not certify data rights, training quality, factuality, or model capability.

## Local experimental model registry

After exporting a checkpoint record, register it in a local JSON catalogue. The registry checks that the checkpoint's actual SHA-256 matches the exported record, rejects malformed step metadata and duplicate model IDs, and stores each entry with an explicit `experimental` status:

```bash
python model_registry.py register --registry model_registry.json --record experiment_record.json --checkpoint sarathi_tiny.pt
python model_registry.py list --registry model_registry.json
```

The registry is an append-only-by-command local experiment index; it does not copy model weights, host a model, select a production model, or promote entries. Back up the JSON registry and checkpoint files together. Do not edit status to imply approval: any future release process must add independent held-out evaluation, human review, safety checks, and an explicit release decision. The registry is not integrated with the existing Sarathi app or Worker.

## Append-only experiment history index

After exporting a checkpoint record, add it to a separate local experiment history. Optionally attach a JSON evaluation report produced by the project's evaluation tools:

```bash
python experiment_history.py append --history experiment_history.json --record experiment_record.json --evaluation-report answer_quality_report.json
python experiment_history.py list --history experiment_history.json
python experiment_history.py verify --history experiment_history.json
```

Each entry records a stable experiment ID, checkpoint fingerprint, training-data fingerprint, model configuration, training metrics, exported-record fingerprint, and optional evaluation-report fingerprint. Duplicate checkpoint/step IDs are rejected. The history file is written atomically. Keep the referenced JSON files alongside the history file if you want the verify command to check their current bytes; this index does not archive checkpoint weights. Hashes detect file changes but do not prove data permissions, evaluation correctness, or metric truth. Entries remain experimental and are not connected to the existing Sarathi app.

Run its focused tests with:

```bash
python test_experiment_history.py
```
## Audit multilingual dataset splits

Prepare a JSON manifest with one entry per language, each pointing to separate UTF-8 training, validation, and test files:

```json
[
  {
    "language_id": "hi",
    "language_name": "Hindi",
    "train_file": "hi_train.txt",
    "validation_file": "hi_validation.txt",
    "test_file": "hi_test.txt"
  }
]
```

Run the structural audit before model evaluation:

```bash
python audit_multilingual_splits.py --manifest multilingual_splits.json --output split_audit.json
```

The audit checks that file paths remain inside the manifest directory, files are distinct, UTF-8 text is readable, SHA-256 hashes differ, and exact non-empty lines do not overlap across train/validation/test. Any exact-line overlap is flagged for review. It cannot detect paraphrase leakage, identify the actual language, verify licensing, or judge content quality. A fluent human reviewer and documented source permissions remain required for every language.

## Compare two local checkpoints

Use the same held-out UTF-8 text to measure two trusted checkpoints:

```bash
python benchmark_checkpoints.py --checkpoint-a older.pt --checkpoint-b newer.pt --data heldout.txt --repeats 3 --output comparison.json
```

The report records each checkpoint's step, tokenizer, parameter count, vocabulary size, unknown-token count, next-token loss, evaluation throughput, and CUDA allocated memory when available. It also records the device and interpretation limits. Use the same machine, software environment, and held-out corpus for repeatable comparisons. Loss and tokens/second should not be directly compared across different tokenizers or vocabularies. This is a local diagnostic benchmark, not an assessment of factuality, reasoning, safety, or general intelligence. Only load checkpoints created by this trusted local training project.




To continue training from that checkpoint, keep the same training corpus, vocabulary, and sequence length, then set a larger **total target** step count:

```bash
python train.py --data train.txt --manifest train_manifest.json --source-ledger data_source_ledger.csv --sources-dir approved_sources --lineage-manifest train.lineage.json --validation-data validation.txt --validation-manifest validation_manifest.json --validation-source-ledger data_source_ledger.csv --validation-sources-dir approved_sources --validation-lineage-manifest validation.lineage.json --steps 2000 --checkpoint sarathi_tiny.pt --resume
```

For example, if the checkpoint is at step 1000, `--steps 2000` performs the next 1000 steps. The resume option rejects a missing checkpoint, a changed vocabulary/configuration, or a target step count that is not greater than the saved step. Keep checkpoints private and load only files created by this project's own training script; PyTorch checkpoint loading is not safe for untrusted files. Resuming on different hardware may not be bit-for-bit identical.

## Generate
```bash
python generate.py --checkpoint sarathi_tiny.pt --prompt "नमस्ते" --tokens 120
```

The prompt is split with the same Unicode-aware tokenizer; unseen tokens map to an unknown token.

## Evaluate

Use a separate UTF-8 text file that was not used for training:

```bash
python evaluate.py --checkpoint sarathi_tiny.pt --data heldout.txt
```

The evaluator reports the unknown-token rate and mean next-token loss. Keep evaluation text separate from training text to make the measurement more meaningful. Loss is only a narrow language-model metric; it does not establish factual accuracy, reasoning, or safety.

## Build a held-out Hindi question/answer evaluation set

Keep question/answer evaluation records in a separate UTF-8 JSONL file. Do not add this file to the training corpus. Each non-empty line must be one JSON object with these string fields:

- `id`: unique record identifier
- `topic`: subject area
- `difficulty`: `easy`, `medium`, or `hard`; the validator reports counts by every catalog topic and difficulty, including zero-count topic/level combinations
- `language`: language name matching the catalog entry
- `language_id`: stable ID from `multilingual_catalog.json` (for example, `hi`)
- `review_status`: must be `reviewed` before evaluation
- `reviewer`: name or identifier of the human reviewer
- `question`: evaluation question
- `reference_answer`: human-reviewed expected answer
- `source_name`, `source_url_or_location`, `license_or_permission`: provenance and rights information

Validate its structure and check for exact question/answer leakage into the training text:

```bash
python validate_qa_dataset.py --data qa_eval.jsonl --training-data train.txt --topic-catalog topic_catalog.json --language-catalog multilingual_catalog.json
```

The topic and language registries are planning aids, not factual datasets. Each evaluation record must include an author, a different named human reviewer, `review_status: "reviewed"`, non-empty `review_notes`, and `review_evidence`; pending or rejected records are blocked. The language-catalog check additionally requires a valid language ID and matching language name. The validator also checks required fields, duplicate IDs/questions, topic IDs against the registry, and simple verbatim overlap. When `--training-data` is supplied, it additionally flags any shared contiguous 8-token sequence in a question or reference answer as possible near-verbatim leakage. This conservative check is not semantic paraphrase detection; review flagged cases manually and do not treat an unflagged set as proven leakage-free. These review fields are auditable declarations, not proof that the reviewer is qualified or that evidence is genuine. It cannot confirm factual truth, legal sufficiency of permissions, or model answer quality. Have a knowledgeable person inspect every reference answer and source, and keep evaluation questions and answers held out from training.

## Question authoring and human review

Before creating held-out questions, follow [QA_AUTHORING_RUBRIC.md](QA_AUTHORING_RUBRIC.md). It defines source-rights checks, question clarity, difficulty labels, reference-answer verification, independent review, and the checklist for marking an item `reviewed`. Automated validation is not a substitute for these human checks.

## Human-rated answer quality report

Each rating record needs a unique `id`, a shared `answer_id` for the answer being reviewed, `topic`, `language`, `language_id`, `question`, the human-reviewed `reference_answer`, `generated_answer`, `source_name`, `source_url_or_location`, `license_or_permission`, `review_status: reviewed`, `reviewer`, and integer scores from 0 to 2 for `correctness_score`, `language_quality_score`, and `clarity_score`. Multiple reviewers may submit separate records with the same `answer_id`; a reviewer cannot rate the same answer twice, and the question/answer metadata must match across those records.

- 0 = not acceptable
- 1 = partly acceptable / needs improvement
- 2 = acceptable

Generate a report grouped by language and topic:

```bash
python evaluate_human_ratings.py --data answer_ratings.jsonl --output answer_quality_report.json

```

The report includes rating counts, distinct answer counts, mean scores for each dimension, the percentage of ratings at least 1 in all dimensions, and pairwise exact reviewer-agreement rates for each score dimension when at least two reviewers rated the same answer. Agreement is a consistency measure, not proof that a rating is correct; the report marks agreement unavailable when there are no reviewer pairs. It does not automatically grade answers or verify truth. Use qualified fluent reviewers, a shared rubric, and enough held-out examples; never interpret a small sample as proof of broad language capability.

## Compare human-rated model versions

To compare a candidate model version with a baseline, collect separate human-rating JSONL files for both versions. Keep the same held-out questions, `answer_id`, reference answers, topic/language metadata, reviewer identities, and rubric. The generated answer may differ, but the shared metadata must match.

```bash
python compare_model_evaluations.py --baseline v1_ratings.jsonl --candidate v2_ratings.jsonl --baseline-name sarathi-v1 --candidate-name sarathi-v2 --output v1_vs_v2.json
```

The report compares paired ratings from the same reviewer on the same answer ID, shows baseline/candidate means and improved/unchanged/declined pair counts, and breaks results down by language and topic. Unpaired ratings and metadata mismatches are excluded and counted. It also provides reviewer-level and answer-level breakdowns so systematic reviewer differences and individual answer regressions are easier to inspect. A positive mean change means higher recorded human ratings for the candidate; it is not proof of statistical significance or general capability. Use qualified, preferably blinded reviewers and inspect disagreements and sample sizes before drawing conclusions.

Run its focused tests with:

```bash
python test_compare_model_evaluations.py
```
## Per-language answer quality report

The human-rating evaluator reports aggregate scores by language and topic. Its `by_language` section also gives each language's rating count, mean correctness/language-quality/clarity scores, share of answers rated at least 1 in all dimensions, unique answers, reviewers, topic coverage, and exact reviewer agreement per dimension.

Use the same command:

```bash
python evaluate_human_ratings.py --data answer_ratings.jsonl --output answer_quality_report.json
```

Interpret these as summaries of recorded human ratings, not automatic fact checking. Always inspect sample counts, reviewer qualifications, topic coverage, disagreement, and the original evidence. A high mean from a small sample is not a language-capability guarantee.
## Per-language evaluation sample coverage audit

After creating and validating human answer ratings, check whether each language has enough distinct reviewed samples, reviewers, topic coverage, and independently multi-reviewed answers:

```bash
python evaluate_language_readiness.py --data answer_ratings.jsonl --language-catalog multilingual_catalog.json --min-answers 30 --min-reviewers 2 --min-topics 3 --min-multi-reviewed-answers 10 --output language_sample_coverage.json
```

The defaults are configurable minimum sample-count thresholds, not scientific proof that a particular sample size is sufficient. With `--language-catalog`, the report includes every catalog language, even those with zero ratings, and labels them `no_evaluation_samples`, `sample_coverage_thresholds_met`, or `insufficient_sample_coverage`. It also reports which catalog languages have no ratings yet. It does not score model quality or certify language capability. Even when thresholds are met, fluent human review, correctness checks, topic-level inspection, safety review, rights checks, and held-out evaluation remain necessary.

Run the focused tests with:

```bash
python test_language_readiness.py
```

## Multilingual coverage plan

The planned language/script inventory is in `multilingual_catalog.json`. It includes Indian and international languages and marks each entry as either a basic tokenizer smoke-test target or planned work.

The smoke test checks that the tokenizer can preserve sample text from Devanagari, Latin, Bengali, Tamil, Gurmukhi, and Arabic-derived Urdu script. This is only a Unicode/token-boundary check. It does **not** prove that the model understands, translates, reads, or writes those languages well. In particular, right-to-left display must also be tested in the eventual app UI.

The focused tokenizer tests also check exact text round-trips (including whitespace and punctuation), Hindi word boundaries, mixed-script text, combining marks, and visible handling of out-of-vocabulary tokens. Run them directly with:

```bash
python test_tokenizer.py
```

Unknown tokens are represented visibly as `<unk>` when decoded; they are not silently dropped. These tests check tokenizer behavior only, not linguistic quality.

Before claiming support for any language:
1. Obtain age-appropriate, rights-cleared training text for that language.
2. Create a separate held-out evaluation set and human-reviewed questions.
3. Have fluent reviewers assess grammar, meaning, spelling, and cultural context.
4. Measure results independently for each language and disclose weak areas.

## Architecture
- Unicode-aware word/whitespace/punctuation tokenizer with an unknown token
- Token embedding + learned positional embedding
- 2 causal Transformer blocks by default
- Linear language-model head
- Next-token cross-entropy objective
- AdamW optimizer

The default model has a small number of parameters (not billions). Increasing parameter count alone does not create intelligence; useful capability requires suitable data, training, evaluation, and compute.

## Safety and integration
This prototype is isolated under `docs/sarathi-from-scratch/`. It does not modify the existing Sarathi web app, Worker, Android app, deployment settings, login, chat history, or news verification. Do not connect it to production until it has been reviewed, tested, and its resource requirements are understood.

For any real deployment, add dataset provenance/licensing checks, evaluation, abuse/safety tests, rate limits, and clear uncertainty handling. Never use generated text as verified news or factual evidence.

## Hindi topic-wise knowledge plan

A starter topic registry is provided in `topic_catalog.json`. It lists broad school-level areas (Hindi, mathematics, science, history, geography, civics, and general knowledge) and explicitly separates training, validation, and question/answer evaluation data.

Use `qa_eval.example.jsonl` as a format example only. It is a tiny project-authored demonstration, not a meaningful benchmark or knowledge corpus. Replace or extend it only with human-reviewed questions and answers whose sources and reuse permissions have been checked.

Recommended workflow for each topic:

1. Collect only age-appropriate material whose reuse terms or written permission have been checked.
2. Record the exact source, collection date, language, topic, and permission in its manifest.
3. Remove duplicates and keep near-duplicates under review.
4. Split source material into training and genuinely separate validation sets before training.
5. Prepare a separate human-reviewed question/answer set for evaluation; do not train on it.
6. Review factual correctness, clarity, ambiguity, and source freshness before accepting results.

The current topic registry is a planning aid. It does not add factual knowledge to the model and does not automatically fetch or approve any source.

## Architecture invariant tests

Run the model-specific checks directly:

```bash
python test_model_invariants.py
```

These tests check that future input tokens cannot affect earlier-position logits, output tensor dimensions are correct, invalid input shapes and overlong contexts are rejected, and a saved/reloaded state dictionary preserves evaluation logits. They are engineering invariants, not evidence of language understanding or assistant quality. The end-to-end smoke test also runs them:

```bash
python test_smoke.py
```


## BPE tokenizer

The dependency-free byte-pair-encoding (BPE) tokenizer in `subword_tokenizer.py` can now be selected for actual model training with `--tokenizer bpe`. The default word tokenizer remains unchanged. BPE is an educational baseline, not a complete linguistic tokenizer; its Unicode segmentation is not a complete grapheme-cluster implementation, and it does not establish language understanding or support.

Run the focused checks:

```bash
python test_subword_tokenizer.py
```

Compare the existing word tokenizer with BPE using a genuinely separate held-out text file:

```bash
python tokenizer_benchmark.py --train train.txt --test heldout.txt --vocab-size 512 --repeats 5
```

The benchmark reports token counts, unknown-token rates, tokens per character, and a repeated local encode-throughput measurement in characters per second. Run both tokenizers on the same machine and held-out file; timing is a microbenchmark, not a universal speed claim. It is not a language-understanding score. The BPE prototype keeps combining marks attached to preceding characters and preserves whitespace and punctuation in round-trip tests. Its simple Unicode segmentation is an educational baseline, not a complete linguistic grapheme-cluster implementation. Do not replace the baseline tokenizer or claim Bhojpuri/Maithili support until larger rights-cleared corpora and fluent human evaluations show an improvement.

## Compare tokenizer coverage across languages

Prepare separate UTF-8 training and held-out test text files for each language. Use only text whose reuse permissions have been checked. Create a JSON manifest beside those files:

```json
[
  {
    "language_id": "hi",
    "language_name": "Hindi",
    "train_file": "hindi_train.txt",
    "test_file": "hindi_heldout.txt",
    "bpe_vocab_size": 512
  },
  {
    "language_id": "en",
    "language_name": "English",
    "train_file": "english_train.txt",
    "test_file": "english_heldout.txt",
    "bpe_vocab_size": 512
  }
]
```

Run:

```bash
python multilingual_tokenizer_report.py --manifest multilingual_eval_manifest.json --output tokenizer_coverage_report.json
```

The report compares word-tokenizer and BPE vocabulary size, token count, unknown-token rate, and exact text round-trip for each language. Each language is fitted only on its own training file and measured on its separate held-out file. The script does not detect semantic overlap or verify source rights; keep the data-source ledger and split audit up to date. Unknown-token rate and exact reconstruction are tokenizer diagnostics only, not evidence of understanding, fluency, factuality, or model quality. Do not compare languages as if their corpora were equally representative unless their data sizes and domains are suitably controlled.
