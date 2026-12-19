# Sarathi dataset collection and evaluation plan

## Purpose

This document is a workflow for preparing a lawful, age-appropriate, multilingual corpus and a separate held-out evaluation set. It does not contain training data and does not claim that any language is already supported.

## 1. Source approval before collection

For every source, record:

- Exact title and publisher/creator.
- Canonical URL or physical/archive location.
- Date accessed and, where relevant, publication date.
- License name and the exact reuse conditions, or written permission reference.
- Whether commercial use, modification, redistribution, and model training are permitted.
- Language, script, topic, and approximate amount collected.
- Reviewer and review date.

Do not collect a source if its terms are unclear. A public webpage is not automatically reusable for model training. Do not bypass paywalls, access controls, or website restrictions. Do not include personal, private, or sensitive information. Use age-appropriate material.

## 2. Keep the data splits separate

Create three distinct sets:

1. **Training** — permitted text used to update model parameters.
2. **Validation** — permitted text used during development to compare training progress and make model choices.
3. **Final evaluation** — held-out questions and reference answers used only after a candidate model is ready.

Split by original source/document (and preferably by author or collection where practical), not by randomly shuffling adjacent paragraphs. This reduces near-duplicate leakage. Never copy final evaluation questions or reference answers into training data. Keep a record of the split decision and source IDs.

## 3. Language-by-language collection ledger

Maintain one ledger row per source and language. Suggested columns:

| Field | Meaning |
|---|---|
| source_id | Stable internal identifier |
| language_id | ID from multilingual_catalog.json |
| language_name | Human-readable language name |
| script | Script actually present in the source |
| topic | Topic ID from topic_catalog.json |
| source_name | Exact source title |
| source_url_or_location | Canonical source location |
| license_or_permission | Exact license/permission reference |
| accessed_on | ISO date |
| split | training, validation, or evaluation |
| review_status | pending, approved, or rejected |
| reviewer | Person who checked the source |\n| content_sha256 | SHA-256 fingerprint of the exact assembled corpus file approved for this split |
| notes | Quality, dialect, OCR, or formatting concerns |

A language is not ready merely because its ID exists in the catalog. Mark it ready for a pilot only after rights review, fluent human review, and a separate evaluation set exist.

## 4. Text quality checks

Before training, check:

- Correct language and script; identify mixed-language passages.
- Encoding and Unicode normalization without destroying meaningful characters.
- OCR errors, broken words, repeated headers/footers, and malformed tables.
- Duplicates and near-duplicates.
- Unwanted personal data and sensitive content.
- Topic accuracy, age suitability, and source freshness for time-sensitive material.

Keep an untouched source copy where permitted and document every transformation. Do not silently translate a source and label it as original-language text.

## 5. Held-out question/answer review

Use the JSONL schema checked by validate_qa_dataset.py. Each record must have a unique ID, language ID, topic, question, reference answer, source provenance, permission information, review status, and named reviewer.

Reviewers should independently check:

- Whether the question is clear and has a defensible answer.
- Whether the reference answer is factually supported by the cited source.
- Whether the answer is natural and correct in the target language and dialect.
- Whether the question is age-appropriate and culturally respectful.
- Whether the source is suitable and current for the claim being tested.

Do not use a model-generated answer as its own reference answer. Ambiguous or disputed items should be excluded or explicitly marked for further review; they must not be silently treated as correct.

## 6. Human rating rubric for generated answers

Use evaluate_human_ratings.py only after a model has generated answers to held-out questions. Reviewers should apply the same rubric across the evaluation set.

| Score | Correctness | Language quality | Clarity |
|---|---|---|---|
| 0 | Incorrect, unsupported, or materially misleading | Hard to understand or substantially incorrect | Unclear or does not answer |
| 1 | Partly correct or missing important context | Understandable but has noticeable errors | Partly clear; needs improvement |
| 2 | Correct and supported by the reference/source | Natural and appropriate for the target language | Direct, coherent, and understandable |

Reviewers should rate independently before resolving disagreements. Preserve the original ratings and record how disagreements were handled. Report sample counts alongside all averages. Never treat a high average from a small sample as proof of broad capability.

## 7. Per-language release gate

Do not claim a language is supported until all of these are true:

- Reuse rights are documented for all included training and evaluation sources.
- Training, validation, and final evaluation sets are separate with leakage checks.
- A fluent reviewer has checked the source text and reference answers.
- The model has been evaluated on held-out examples for that language.
- Human ratings cover correctness, language quality, and clarity.
- Results include sample sizes, limitations, and known weak areas.
- Script-specific UI behavior (including right-to-left layout where relevant) has been checked separately.

A tokenizer smoke test is not a language-understanding test. A lower next-token loss is not proof of factual accuracy or reasoning.

## 8. Suggested pilot sequence

1. Start with one language and a small set of clearly licensed, age-appropriate sources.
2. Complete the source ledger and text-quality review.
3. Build separate training and validation splits.
4. Prepare a small, independently reviewed final evaluation set and keep it out of training.
5. Run the existing corpus and QA validators.
6. Train a candidate model and record configuration, compute use, and checkpoint identity.
7. Generate answers to held-out questions and obtain human ratings.
8. Publish results with sample counts and limitations before expanding to another language.

## 9. Audit record for each experiment

For reproducibility, record:

- Experiment ID and date.
- Code commit and model configuration.
- Training/validation/evaluation dataset version IDs or checksums.
- Source permission review status.
- Training steps, runtime, hardware, and dependency versions.
- Training and validation loss.
- Per-language and per-topic human rating summaries.
- Known failures, reviewer disagreements, and decision to continue or stop.

Never place private reviewer contact details or sensitive personal information in public repository records.


## 10. Source-to-corpus lineage gate

The approved-source ledger is not by itself proof that an assembled corpus contains only approved source bytes. For each split, assemble a corpus from local source files using `corpus_lineage.py`:

```bash
python corpus_lineage.py assemble --ledger data_source_ledger.csv --sources-dir approved_sources --split training --corpus train.txt --lineage-manifest train.lineage.json
python corpus_lineage.py assemble --ledger data_source_ledger.csv --sources-dir approved_sources --split validation --corpus validation.txt --lineage-manifest validation.lineage.json
```

Normal training must receive the corresponding ledger, source directory, and lineage manifest for training; validation requires its own split-specific lineage manifest and the corresponding validation arguments. The trainer reconstructs each corpus from the ledger and local source bytes before updating model parameters. Keep source files immutable after review; any change requires a fresh ledger hash, reassembly, corpus review, and provenance manifest. The final evaluation set must remain outside training and validation.

The lineage manifest records the exact ledger fingerprint, split, ordered source IDs and relative paths, each source SHA-256, transformation identifier, and assembled corpus SHA-256. This makes assembly reproducible and detects changed bytes or mismatched inputs. Hashes do not prove source authenticity, legal permission, reviewer identity, factual quality, or absence of personal/sensitive data; those require independent human review. The CI examples use synthetic fixtures only and must never be presented as real training data.
