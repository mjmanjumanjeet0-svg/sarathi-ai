# Sarathi evaluation dataset schema

Status: specification only. This document does not claim that a verified question bank exists.

## Purpose

Define a reviewable record format for evaluation examples across the seven catalogued subjects. Evaluation data must remain separate from training data.

## Required record fields

| Field | Type | Rule |
|---|---|---|
| `id` | string | Stable, unique identifier; never recycle an ID. |
| `subject_id` | enum | One of the repository's explicitly declared subject IDs. |
| `language` | string | BCP 47 language tag, such as `hi` or `bn`. |
| `difficulty` | enum | Exactly `easy`, `medium`, or `hard`. |
| `prompt` | string | Non-empty question, normalized before duplicate checks. |
| `reference_answer` | string | Human-checked answer; non-empty and appropriate to the prompt. |
| `source_title` | string | Human-readable source title. |
| `source_url` | string | Canonical source URL; must be retrievable by a reviewer. |
| `rights_basis` | string | License name or explicit permission basis; unknown rights means reject. |
| `author_id` | string | Person or organization that prepared the item. |
| `reviewer_id` | string | Independent reviewer; must differ from `author_id`. |
| `review_status` | enum | Exactly `pending`, `approved`, or `rejected`. |
| `review_note` | string | Evidence-based review note; required for approval or rejection. |
| `split` | enum | Exactly `evaluation`; do not silently mix with training/validation. |

## Acceptance rules

1. Reject missing, blank, malformed, or unknown required values.
2. Reject unknown subject IDs and difficulty values.
3. Reject duplicate IDs and duplicate prompts after Unicode normalization, whitespace normalization, and case-folding where applicable.
4. Reject an item when author and reviewer are the same.
5. Reject an item unless the reviewer explicitly marks it `approved` and supplies a review note.
6. Reject inaccessible, unrelated, or rights-unclear sources. A URL alone is not proof of permission.
7. Keep evaluation records in a dedicated evaluation-only location. Compare source URLs and content fingerprints against training and validation manifests; reject overlap.
8. Preserve the original prompt and source metadata for audit. Normalization is for duplicate detection, not for rewriting the user's question.
9. Do not infer a subject's model capability from the existence or count of catalog entries.
10. Do not publish aggregate accuracy until actual model outputs have been scored against reviewed references using a documented rubric.

## Suggested JSONL example (fixture only)

```json
{"id":"fixture-hi-math-easy-0001","subject_id":"mathematics","language":"hi","difficulty":"easy","prompt":"FIXTURE ONLY: replace with a reviewed question.","reference_answer":"FIXTURE ONLY: replace with a verified reference answer.","source_title":"Fixture placeholder","source_url":"https://example.invalid/fixture","rights_basis":"not-approved-fixture","author_id":"fixture-author","reviewer_id":"fixture-reviewer","review_status":"pending","review_note":"Placeholder only; not approved for evaluation.","split":"evaluation"}
```

The example above is deliberately pending and uses a reserved invalid domain. It must fail production-dataset acceptance checks and must never be counted as a real evaluation item.

## Minimum reporting

Every report must show counts by subject, language, and difficulty; approved/rejected/pending counts; duplicate and provenance rejection counts; and the exact dataset version or content hash. Empty groups must be reported as zero, not omitted. If there are no approved real examples, report "insufficient data" rather than an accuracy percentage.
