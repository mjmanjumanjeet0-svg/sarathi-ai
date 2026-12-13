# Sarathi multilingual dataset collection plan

## Purpose and current status

This document defines a repeatable intake process for permissioned text corpora.
It is a plan, not a dataset inventory: no source is approved by appearing here,
and no training corpus is claimed to exist. Do not start model training until the
required manifests, source reviews, language reviews, and readiness checks pass.

## Collection phases

### Phase 0 — define the language scope

- Start with a small pilot for Hindi and English so the complete pipeline can be
  tested before expanding.
- Add other Indian languages in separately tracked batches, using language IDs
  consistently across filenames, manifests, evaluation reports, and model cards.
- For every language, record the script(s), expected regional variants, collection
  period, intended use, and the fluent reviewer responsible for quality review.
- Do not treat machine translation as a substitute for native-language material
  or fluent human review.

### Phase 1 — identify candidate sources

For each candidate, record its exact title, publisher/rightsholder, canonical source
URL, exact license or written permission URL/reference, retrieval date, and the
specific files or portions proposed for use.

Prefer sources whose terms clearly permit the intended use, such as explicitly
licensed public corpora, public-domain material after jurisdiction-specific review,
or material supplied with documented permission. A website being publicly readable,
search-indexed, or downloadable does not by itself grant model-training rights.

Do not ingest material when ownership, license scope, attribution obligations,
personal-data status, or permission is unclear. Keep rejected and pending candidates
out of training and evaluation manifests.

### Phase 2 — rights and privacy review

A human reviewer must check each candidate and record:

- whether the publisher/rightsholder is authoritative for the material;
- the exact license version or signed permission and whether it covers model training;
- attribution, redistribution, commercial-use, and derivative-work obligations;
- restrictions on automated processing, redistribution, or downstream model use;
- personal, confidential, sensitive, or otherwise restricted information;
- reviewer identity, review date, evidence reference, and permitted scope.

The provenance auditor checks recorded metadata and file hashes. It does not
independently validate the legal conclusion. Never mark an entry approved merely
to make the readiness gate pass.

### Phase 3 — prepare language-specific data

- Preserve source attribution and a traceable mapping from each prepared file to
  its source record.
- Normalize encoding to UTF-8 without silently changing meaning or removing
  meaningful script characters.
- Remove only content that the permission and documented processing policy allow
  you to remove; keep a transformation log.
- Deduplicate exact and Unicode-normalized overlaps before splitting.
- Split by source/document or another leakage-resistant unit, not by randomly
  scattering adjacent lines from the same document across train and test.
- Keep validation and test files separate; never train on the held-out test set.
- Have a fluent reviewer assess spelling, grammar, script integrity, naturalness,
  topic coverage, and obvious machine-generated or corrupted text.

### Phase 4 — readiness gates

For each language, require all of the following before training:

1. A unique train, validation, and test dataset ID.
2. Matching provenance records, exact file paths, and matching SHA-256 hashes.
3. Train and validation approval scoped to `model_training`.
4. Test approval scoped to `model_evaluation`.
5. Passing split-leakage and basic text-quality checks.
6. Recorded human rights review and fluent language review.
7. A versioned review record that can be audited later.

Run:

```bash
python docs/sarathi-from-scratch/validate_dataset_bundle.py \
  --splits-manifest /path/to/splits.json \
  --provenance-manifest /path/to/provenance.json \
  --output /path/to/readiness-report.json
```

Use `--require-ready` in automated training workflows so a blocked bundle exits
with a failure. The report's `training_ready` and `evaluation_ready` flags are
technical gates based on manifest records and checks; they are not legal advice,
fluency certification, or proof of model quality.

## Pilot acceptance record

Do not fill these fields with estimates. Create one record per language and attach
review evidence before declaring that language ready.

| Field | Required evidence |
|---|---|
| Language ID and name | Agreed language code and human-readable name |
| Train / validation / test IDs | Three unique, versioned dataset IDs |
| Source and rightsholder | Canonical source record and responsible publisher |
| License / permission | Exact terms and evidence that model use is permitted |
| Privacy review | Recorded outcome and remediation/rejection decision |
| Fluent review | Reviewer, date, rubric, sample coverage, findings |
| Split audit | Machine-readable report and no unresolved leakage |
| Provenance audit | Machine-readable report and matching hashes |
| Readiness | Separate training and evaluation results |

## Release policy

- Publish a per-language data card describing sources, license basis, processing,
  known gaps, and review date without exposing restricted source material.
- Keep test data access restricted to evaluation.
- Track dataset versions and hashes; any content change requires a new hash and
  rerunning the relevant audits.
- Report language-specific metrics and reviewed examples. Aggregate scores must
  not hide weak performance in an individual language.
- Before public deployment, separately evaluate factuality, safety, privacy,
  memorization, robustness, latency, and operating cost.

## Current milestone

The repository currently contains the audit and training code foundations. This
plan does not mean that a permissioned corpus, completed human review, trained
checkpoint, or standalone inference service exists. The next real milestone is
to assemble and review the first small Hindi/English pilot corpus, then run the
readiness gate on those actual files.
