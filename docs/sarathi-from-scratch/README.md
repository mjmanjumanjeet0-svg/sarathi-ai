# Sarathi from-scratch model track

For the overall application architecture and project-wide status, see the [repository overview](../../README.md).

This directory contains an early, small decoder-only Transformer research baseline.
It is separate from the production Sarathi web app and does not replace the external
model provider currently used by the app.

## Current components

- `model.py`: compact causal GPT architecture (`SarathiTinyGPT`) with token and
  positional embeddings, pre-normalized Transformer blocks, causal self-attention,
  and a tied input/output embedding matrix.
- `tokenizer.py`: deterministic Unicode word/punctuation tokenizer. Unicode letters,
  combining marks, and numbers stay together so Indic matras are not split off.
- `subword_tokenizer.py`: small Unicode-code-point BPE trainer and encoder.
- `train.py`: reproducible PyTorch training loop with separate train/validation data, gradient clipping, atomic checkpoints, and resume support.
- `benchmark_checkpoints.py`: compares two locally created checkpoints on the same
  held-out text. It is diagnostic only; loss and speed do not prove factuality,
  reasoning, safety, or general language ability.
- `audit_multilingual_splits.py`: checks dataset split structure, global file identity,
  exact-line overlap, and Unicode-normalized line leakage before model evaluation.
- `audit_dataset_provenance.py`: checks source/license metadata, human approval
  records, dataset file hashes, and separate training/evaluation approval scopes.
  Its report includes a human rights-review checklist. The checklist is guidance,
  not an automated legal or copyright decision. `rights_review_status` distinguishes
  a recorded, unverified human assertion from a pending review. The report explicitly
  sets `human_approval_independently_verified` and
  `language_review_independently_verified` to `false`; neither a URL, reviewer name,
  evidence reference, nor manifest field independently proves source rights or reviewer identity.
- `audit_text_quality.py`: flags obvious UTF-8 replacement characters, unexpected control characters, and empty text files without pretending to classify language or judge meaning.
- `validate_dataset_bundle.py`: joins the language split manifest to provenance
  records and blocks inconsistent files, IDs, hashes, within-language split leakage,
  cross-language test/train-validation line overlap, approval scopes, and basic
  text-encoding/formatting defects. The cross-language check compares every language's
  held-out test split against every language's train and validation split using exact
  and Unicode NFC/whitespace-normalized lines. Any match blocks both training and
  evaluation readiness. It cannot detect paraphrases, translations, or semantic
  duplicates. Each split result also carries the unverified human-review status,
  explicit `independent_verification_required` flag, and `eligibility_basis`; a
  passing eligibility flag is not independent legal or reviewer verification.
- `evaluate_test.py`: evaluates a trusted checkpoint on a separately approved,
  untouched test corpus and reports loss, perplexity, and unknown-token rate.
- `inference_chat.py`: runs a local terminal text-generation demo from a trusted checkpoint; it is raw continuation, not an instruction-tuned chat assistant.
- `inference_server.py`: exposes a loopback-only JSON integration API (`/health`, `/generate`) for a trusted local checkpoint; it is not a public or mobile-reachable production service.

## Current status and limitations

The architecture, tokenizer foundations, training script, provenance auditor, and integrated dataset readiness gate exist.
Their static/regression checks and CPU smoke tests run in GitHub Actions.
The CI smoke tests execute a tiny synthetic fixture only: one-step Word and Unicode BPE
training, checkpoint save/resume, local next-token generation, and tokenizer checks.
Synthetic fixtures are not a real training corpus and do not establish model quality.
No reviewed training corpus, versioned real dataset bundle, or real trained model checkpoint has been supplied or produced yet. A loopback-only inference integration prototype now exists, but it has no trained checkpoint and is not a public, production, or mobile-reachable service. The scripts and passing CI runs are not proof that Sarathi has been trained on real-world data.

This is a small research baseline, not a model comparable to large general-purpose
assistants. Building a capable multilingual assistant requires substantial licensed
training data, compute, evaluation, safety work, and iterative training. Do not describe
the prototype as trained, production-ready, or better than existing frontier models.

## Multilingual evaluation

- `aggregate_human_evaluation.py`: validates completed reviewer records and summarizes score distributions by language/task, while keeping critical safety/privacy failures as a separate blocking signal. It does not verify reviewer identity or independently establish model quality.

Use the [multilingual evaluation plan](MULTILINGUAL_EVALUATION_PLAN.md) and [structured evaluation case template](EVALUATION_CASE_TEMPLATE.json) to prepare human-reviewed Hindi and English evaluations. These are blank process artifacts, not benchmark results or evidence of model capability.

## Dataset intake and review

Use [the dataset intake and language-review template](DATASET_INTAKE_AND_LANGUAGE_REVIEW_TEMPLATE.md) alongside the [dataset collection plan](DATASET_COLLECTION_PLAN.md). These are blank process templates only; they do not approve or provide any training data.

## Check the current foundations

From the repository root:

```bash
python tests/test_multilingual_split_audit.py
python tests/test_sarathi_tokenizers.py
python tests/test_dataset_provenance.py
python tests/test_dataset_bundle.py
python tests/test_text_quality_audit.py
python -m py_compile docs/sarathi-from-scratch/model.py docs/sarathi-from-scratch/tokenizer.py docs/sarathi-from-scratch/subword_tokenizer.py docs/sarathi-from-scratch/audit_dataset_provenance.py docs/sarathi-from-scratch/evaluate_test.py
```

The model and training implementation require PyTorch. The tokenizer, provenance, and
split-audit tests use the Python standard library.


## Run a small local training experiment

Install a compatible PyTorch build for your operating system and hardware, then provide
two separate UTF-8 text files containing data you are authorized to use. Both files must
contain at least `seq-len + 1` tokens after tokenization.

Word-tokenizer example:

```bash
python docs/sarathi-from-scratch/train.py \
  --train /path/to/permissioned-train.txt \
  --validation /path/to/permissioned-validation.txt \
  --provenance-manifest /path/to/provenance.json \
  --train-dataset-id hindi-train-v1 \
  --validation-dataset-id hindi-validation-v1 \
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
  --provenance-manifest /path/to/provenance.json \
  --train-dataset-id hindi-train-v1 \
  --validation-dataset-id hindi-validation-v1 \
  --resume /path/to/sarathi-tiny-checkpoint.pt \
  --max-steps 400 \
  --output /path/to/sarathi-tiny-checkpoint.pt
```

The provenance manifest must contain separately approved `model_training` entries for both exact files; the trainer blocks pending/rejected entries, path mismatches, and hash mismatches. The requested `--max-steps` must be greater than the checkpoint step. Resume also
requires the original seed, learning rate, weight decay, gradient clipping, batch size,
sequence length, and tokenizer settings to match; incompatible settings are rejected
rather than silently changing the training trajectory. Each checkpoint also records
the Python/PyTorch versions, selected device, CUDA version, and device identifier to
help reproduce and diagnose a run. These environment details are recorded, not a
guarantee of bit-for-bit reproducibility across hardware or software versions.
Checkpoints are written
atomically at the configured log interval and at the final step. Resume files use
PyTorch serialization. Both inference and training-resume paths use PyTorch
`weights_only=True` to restrict deserialization to tensors and primitive checkpoint
data; still load only checkpoints you created or otherwise trust.
Use a third, untouched test split for final evaluation. Do not place private, personal,
or unlicensed data in training files.

After a real checkpoint has been trained, try a local prompt:

```bash
python docs/sarathi-from-scratch/inference_chat.py \\
  --checkpoint /path/to/sarathi-tiny-checkpoint.pt \\
  --prompt "नमस्ते, भारत के बारे में बताओ" \\
  --max-new-tokens 80
```

Omit `--prompt` for an interactive terminal loop; enter `/exit` to stop. A raw
next-token model may continue text without following instructions or maintaining a
useful conversation. Do not treat random or untrained output as a working assistant.

GitHub Actions installs CPU-only PyTorch and runs small synthetic-fixture smoke
tests for model forward/backward behavior, one-step training, checkpoint resume,
and local generation through both the word and Unicode BPE tokenizer paths. These
tests verify execution plumbing only: the fixtures are not Sarathi training data,
and the resulting temporary checkpoints are discarded. No real-corpus training
run or model-quality evaluation has been completed.

## Semantic/translation candidate inventory and fail-closed gate

Before human contamination review, maintain a candidate-pair inventory using
[the candidate inventory template](TEST_CONTAMINATION_CANDIDATE_INVENTORY_TEMPLATE.json).
Each candidate pair gets a stable unique `review_id` and identifies the exact test
case, source example, languages, source split, and review type. The inventory must
record exact test/source revisions and the reproducible discovery procedure. It must
also set `inventory_completeness: partial_methods_only` and provide non-empty
`discovery_limitations`. `status: complete` means only that the declared methods
finished; it never means that the contamination search is exhaustive.

Validate the inventory against the human review register:

```bash
python docs/sarathi-from-scratch/validate_test_contamination_review.py \\
  --candidate-inventory /path/to/candidate-inventory.json \\
  --register /path/to/contamination-review.json
```

The validator blocks missing, unexpected, or mismatched review records. The same
inventory-coverage check is integrated into both the dataset bundle readiness gate
and the training entry gate. Every declared inventory pair must have a matching
human review record before training or evaluation readiness can pass. This verifies
consistency between supplied files only: it does **not** independently discover
semantic/translation candidates, verify the discovery run, or prove the inventory
is exhaustive. Keep real training blocked until the discovery protocol and
inventory completeness receive independent human verification. Synthetic CI tests
only verify code behavior.

## Dataset provenance audit

Before a dataset can be considered eligible, create a JSON manifest containing its
source, publisher, license, collection date, content SHA-256, and a human approval
record. The approval record must include reviewer, review date, evidence reference,
and a `model_training` or `model_evaluation` scope. Training/validation data require `model_training`; the untouched test set requires `model_evaluation`. Example entry:

```json
{
  "schema_version": 1,
  "datasets": [{
    "dataset_id": "hindi-corpus-v1",
    "language_id": "hi",
    "language_name": "Hindi",
    "source_title": "Name of the corpus",
    "publisher": "Publisher or rights holder",
    "source_url": "https://example.org/dataset",
    "license_id": "Exact license identifier",
    "license_url": "https://example.org/license",
    "rights_basis": "open_license",
    "collected_on": "2026-12-01",
    "file": "data/hi.txt",
    "sha256": "REPLACE_WITH_64_CHARACTER_SHA256",
    "approval": {
      "status": "pending",
      "reviewer": "",
      "reviewed_on": "",
      "evidence_reference": "",
      "scope": "model_training"
    }
  }]
}
```

Create a split manifest that links every language split to its exact provenance ID, then run the integrated readiness gate:

```bash
python docs/sarathi-from-scratch/validate_dataset_bundle.py \\
  --splits-manifest /path/to/splits.json \\
  --provenance-manifest /path/to/provenance.json \\
  --contamination-review-register /path/to/contamination-review.json \\
  --contamination-candidate-inventory /path/to/candidate-inventory.json \\
  --output /path/to/readiness-report.json \\
  --require-ready
```

Each language entry must include `train_dataset_id`, `validation_dataset_id`, and
`test_dataset_id` alongside its three file paths. Training and validation records
must be approved for `model_training`; the untouched test record must be approved
for `model_evaluation`. The gate checks manifest consistency and split structure;
it cannot grant rights or replace human review.

Run `python docs/sarathi-from-scratch/audit_dataset_provenance.py --manifest
/path/to/manifest.json`. Add `--require-all-approved` to fail closed if any entry is
pending, rejected, or has a mismatching file hash. A human must verify the actual
license terms and permission; a URL or an `approved` field alone does not prove rights.
The provenance audit report prints a checklist covering source authority, exact license
terms, intended model use, attribution/redistribution conditions, restricted information,
and the reviewer evidence. Treat `human_approval_recorded_unverified` as a recorded assertion, not independent
verification of reviewer identity, evidence contents, or legal rights; pending entries
remain blocked from training.

Evaluate an untouched test corpus only after training:

```bash
python docs/sarathi-from-scratch/evaluate_test.py \\
  --checkpoint /path/to/sarathi-tiny-checkpoint.pt \\
  --manifest /path/to/provenance.json \\
  --splits-manifest /path/to/splits.json \\
  --test-dataset-id hindi-test-v1 \\
  --test /path/to/permissioned-test.txt
```

The test manifest entry must be approved with `model_evaluation` scope. The
evaluator also requires the integrated split/provenance readiness gate to pass for
that language, checks the exact test dataset ID and file against the split manifest,
and blocks evaluation when split leakage or basic text-quality issues remain.
It performs inference only and does not update model weights or fit a tokenizer.

## Dataset collection plan

See [DATASET_COLLECTION_PLAN.md](DATASET_COLLECTION_PLAN.md) for the phased multilingual intake, rights/privacy review, language-quality review, readiness gates, and release policy. It is a process plan, not evidence that any corpus has been approved or collected.


## Non-approving local dataset inventory

Before preparing manifests, use `inventory_dataset_files.py` to create a mechanical inventory of local UTF-8 `.txt` and `.jsonl` candidate files. It records relative paths, SHA-256 hashes, byte/line counts, and basic UTF-8 status. It does not download files, approve licenses, inspect personal-data risk, certify language quality, or mark anything eligible for training.

Example:

```bash
python docs/sarathi-from-scratch/inventory_dataset_files.py \\
  --root /path/to/candidate-data \\
  --output /path/to/reports/dataset-inventory.json
```

Keep the report outside the scanned data directory. Every usable candidate remains `pending_human_review` until the separate rights/privacy and fluent-language reviews are completed and the provenance/split readiness gate passes. The inventory deliberately marks training approval as false.

See [DATASET_CANDIDATE_REGISTER.md](DATASET_CANDIDATE_REGISTER.md) for the current research shortlist; it is not a list of approved corpora.

## Local inference HTTP API (integration prototype)

A loopback-only JSON interface is available in `inference_server.py`. It loads one
trusted checkpoint at startup and exposes `GET /health` and `POST /generate`.
It binds only to `127.0.0.1`; the server rejects other bind addresses and is not
designed for public-network exposure.

After creating a real checkpoint, start it with:

```bash
python docs/sarathi-from-scratch/inference_server.py \
  --checkpoint /path/to/sarathi-tiny-checkpoint.pt \
  --host 127.0.0.1 --port 8765 --device cpu
```

Example request from the same computer:

```bash
curl -X POST http://127.0.0.1:8765/generate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"नमस्ते","max_new_tokens":40}'
```

The API validates request size, prompt length, generation count, temperature, and
top-k settings. It serializes generation calls and does not log prompt text. This is
a local integration prototype, not an authenticated multi-user service; do not expose
it through a public interface or reverse proxy. Its output is raw next-token
continuation, not an instruction-tuned assistant. No real trained checkpoint is
currently included, so this interface cannot yet provide meaningful Sarathi answers.
CI tests the HTTP contract with a fake runtime and does not claim a trained model works.

## Required next stages

1. Create versioned split and provenance manifests, run the integrated readiness gate, and have a human review every source and its
   model-training rights before approving it.
2. Use only permitted data. Keep train, validation, and untouched test splits separate;
   run the split auditor and provenance auditor before training.
3. Add evaluation reporting held-out loss/perplexity per language, unknown-token rates,
   and reviewed sample quality without treating metrics as proof of factual accuracy.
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
or obtained from a trusted source. The inference and resume loaders use `weights_only=True`; do not weaken this restriction for untrusted checkpoint files.


## Human review of semantic and translated test contamination

The line-based split audit cannot detect paraphrases, translated equivalents, or same-meaning examples. Use `TEST_CONTAMINATION_REVIEW_TEMPLATE.json` to record each manually identified candidate comparing a held-out test case with a train/validation source. Keep actual prompts and evidence in a private, access-controlled store; put only opaque references in the repository.

Run the fail-closed record validator with:

```sh
python docs/sarathi-from-scratch/validate_test_contamination_review.py --candidate-inventory path/to/candidate-inventory.json --register path/to/private-review-register.json
```

A register passes only when it is marked `completed` and every record has two distinct reviewers fluent in both languages, a review date, rationale, evidence reference, and independent adjudication reference. `pending`, `uncertain`, and `confirmed_overlap` decisions block the report. A `not_duplicate` decision is not accepted without the required reviewer and adjudication evidence. The validator checks records supplied by humans; it does not discover candidate duplicates. A passing register does not prove that no unreviewed contamination exists.

The candidate inventory and human review register are both mandatory inputs to the integrated dataset bundle gate (`--contamination-review-register` and `--contamination-candidate-inventory`) and to the training entry gate. Both `training_ready` and `evaluation_ready` remain blocked unless the inventory is marked complete, every inventory item has exactly matching review metadata, and every review is cleared by the required two-reviewer/adjudication process. The training CLI performs these checks before the first optimizer step. This is inventory-to-review consistency validation, not candidate discovery: no automated semantic/translation discovery or independent verification that the inventory is exhaustive is claimed. A passing gate is not dataset approval or permission to train; rights, provenance, language review, and independent discovery review remain mandatory.

## Deterministic contamination candidate discovery

Run the deterministic candidate screen against the same multilingual split manifest used by the split auditor:

```bash
python docs/sarathi-from-scratch/discover_contamination_candidates.py \
  --manifest /path/to/multilingual-splits.json \
  --output /path/to/private-candidate-inventory.json \
  --jaccard-threshold 0.8
```

The scanner compares each held-out test line with every train/validation line. It records exact matches, Unicode NFC/whitespace-normalized matches, and same-language token-Jaccard near-duplicates. Reports contain opaque dataset/line references and scores, not source text. Candidate IDs are deterministic for the same manifest and line positions.

Important limits: this first discovery engine does **not** identify cross-language translations, semantic equivalents, or paraphrases with low lexical overlap. Its inventory must not be represented as exhaustive. The report keeps `status: complete` only to mean that this run finished all declared lexical methods; the separate `inventory_completeness: partial_methods_only` field explicitly prevents interpreting it as a complete contamination inventory. `discovery_scope.completeness_scope` records the same boundary. A complete run over supported lexical methods is not independent proof that no contamination exists. Every candidate must go through the separate human review register. Do not train on a dataset whose candidate inventory or human review remains pending. CI tests use synthetic examples only.



## External embedding contamination candidate screen

For an additional semantic/translation *candidate* screen, an independently prepared
embedding file can be passed to
`discover_embedding_contamination_candidates.py`. The tool does not download or run
an embedding model. The embedding producer must be separately reviewed for permitted
use, model/version, supported languages, and reproducibility.

The JSON input must contain the exact `test_set_revision` and
`source_set_revision` emitted by the lexical scanner, an
`embedding_model` object with `name`, `version`, and a private
`provenance_reference`, `embedding_dimension`, and a `records` array.
Each record contains `dataset_id`, `split` (`test`, `train`, or
`validation`), `language_id`, one-based `line`, and a numeric
`vector` of the declared dimension. Do not put source text or private prompts in
this file or in the output inventory. Example structure:

```json
{
  "schema_version": 1,
  "test_set_revision": "COPY_FROM_LEXICAL_INVENTORY",
  "source_set_revision": "COPY_FROM_LEXICAL_INVENTORY",
  "embedding_model": {
    "name": "reviewed-multilingual-encoder",
    "version": "exact-version",
    "provenance_reference": "private-model-card-and-run-review"
  },
  "embedding_dimension": 3,
  "records": [
    {"dataset_id": "hi-test-v1", "split": "test", "language_id": "hi", "line": 1, "vector": [0.1, 0.2, 0.3]},
    {"dataset_id": "en-train-v1", "split": "train", "language_id": "en", "line": 8, "vector": [0.11, 0.19, 0.31]}
  ]
}
```

Run the lexical scanner first, then augment its inventory:

```bash
python docs/sarathi-from-scratch/discover_embedding_contamination_candidates.py \\
  --lexical-inventory /path/to/private-candidate-inventory.json \\
  --embeddings /path/to/private-embeddings.json \\
  --output /path/to/private-augmented-inventory.json \\
  --cosine-threshold 0.82 --max-comparisons 2000000
```

The script checks that both split revisions match, vectors have one consistent
dimension, values are finite, rows are unique, and vectors are non-zero. It emits
same-language `semantic` and cross-language `translation` review candidates
using cosine similarity. Thresholds are screening parameters, not calibrated
probabilities. The inventory remains `partial_methods_only`: the script cannot
verify that vectors correspond to the stated text, that the embedding model is
accurate for every language pair, or that all candidates were found. Every candidate
must pass the existing two-reviewer and independent-adjudication process. Never use
the embedding score as an automatic approve/reject decision or as proof of a clean
test set.


## Component-level dataset rights review

Before considering a candidate corpus for intake, create a separate
`DATASET_COMPONENT_RIGHTS_REVIEW_TEMPLATE.json` record for each exact release,
language, and independently licensed component. Record the exact revision and
file manifest, whether the license evidence actually applies to that component,
source-level provenance availability, training/evaluation scope, attribution and
redistribution obligations, privacy screening, and an independent review outcome.

The template intentionally starts with every decision pending or unchecked. It is
not an automated legal validator and does not approve a dataset. In particular,
a dataset-card license tag, packaging license, public download link, or completed
checklist is not by itself proof of rights to underlying source documents. Any
unknown, ambiguous, untraceable, or rejected material remains excluded. Keep
private evidence and personal reviewer details outside the public repository; put
only stable non-sensitive evidence references in review records.
