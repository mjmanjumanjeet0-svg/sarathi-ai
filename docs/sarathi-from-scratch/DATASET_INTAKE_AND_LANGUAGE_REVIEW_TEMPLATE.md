# Dataset intake and language-review template

## Status and safety rule

This is an **empty working template**, not a dataset, permission record, approval, or
language-quality certificate. It creates no training eligibility. Keep every candidate
out of training and evaluation until the rights review, fluent language review, file
hash checks, split checks, and integrated readiness gate have all passed.

Never replace unknown facts with estimates. Use `pending` or `not_checked` and
record the evidence still needed. A public URL or a license name alone is not proof
that the exact material may be used for model training.

## A. Candidate source intake

Copy this section once for each candidate source.

| Field | Record |
|---|---|
| Candidate ID | `pending` |
| Exact corpus / work title | `pending` |
| Publisher / rightsholder | `pending` |
| Canonical source URL | `pending` |
| Exact license name and version | `pending` |
| License URL or written-permission evidence reference | `pending` |
| Rights basis | `pending` (open_license / explicit_permission / public_domain / other_reviewed) |
| Retrieval date (YYYY-MM-DD) | `pending` |
| Exact files / portions proposed | `pending` |
| Intended scope | `pending` (model_training / model_evaluation / neither) |
| Attribution obligations | `not_checked` |
| Redistribution / commercial-use / derivative restrictions | `not_checked` |
| Personal, confidential, sensitive or restricted data screening | `not_checked` |
| Intake decision | `pending` (pending / accept_for_review / reject) |
| Intake reviewer and date | `pending` |

### Evidence checklist

- [ ] Publisher/rightsholder identity is established for this exact material.
- [ ] Exact license text/version or written permission has been retained.
- [ ] The terms explicitly cover the intended model-training or evaluation use.
- [ ] Attribution and downstream obligations are documented.
- [ ] Privacy and restricted-content screening is documented.
- [ ] Any uncertainty is escalated; uncertain material remains excluded.

## B. Fluent language review record

Create one record per dataset version and language. The reviewer should be fluent in
the language and familiar with the relevant script and regional variety. Machine
translation or an automated score cannot substitute for this review.

| Field | Record |
|---|---|
| Dataset ID / version | `pending` |
| Language ID and name | `pending` |
| Script(s) and regional variety | `pending` |
| Reviewer name / role | `pending` |
| Review date (YYYY-MM-DD) | `pending` |
| Sample selection method and sample size | `pending` |
| Evidence location (private/internal reference; no sensitive sample pasted here) | `pending` |
| Overall decision | `pending` (pending / approved_for_reviewed_scope / rejected) |

### Review rubric

Rate each item as `pass`, `needs_remediation`, `fail`, or `not_applicable`.
For each non-pass result, record representative internal sample IDs, the issue,
severity, and remediation decision. Avoid copying personal or sensitive text into
the review report.

1. **Language identity:** content is genuinely in the declared language; code-switching
   and mixed-language sections are identified rather than mislabelled.
2. **Script integrity:** characters, combining marks, matras, punctuation, and
   Unicode normalization have not damaged meaning.
3. **Naturalness and fluency:** spelling, grammar, idiom, and sentence construction
   are appropriate for the declared variety.
4. **Meaning and coherence:** samples are intelligible and not dominated by
   truncation, corruption, boilerplate, or nonsensical sequences.
5. **Coverage:** topics, registers, and formats are described; gaps and overrepresented
   sources are recorded without claiming universal coverage.
6. **Duplication and contamination:** repeated documents, near-duplicates, and
   train/validation/test leakage have been investigated.
7. **Machine-generated or translated content:** suspected synthetic or translated
   material is identified and its provenance and intended use are documented.
8. **Safety and privacy:** personal, confidential, sensitive, or harmful material
   is handled under the documented policy and rights restrictions.

### Findings and remediation

| Finding ID | Severity | Internal sample IDs | Description | Action | Status |
|---|---|---|---|---|---|
| `pending` | `pending` | `pending` | `pending` | `pending` | `pending` |

Reviewer conclusion: `pending`

Permitted review scope (only after rights review): `pending`
Reviewer sign-off reference: `pending`

## C. Machine-readable provenance record

For each dataset entry in `provenance.json`, record a separate `language_review` object. The review must be approved for exactly the same scope as the rights approval; a missing, pending, rejected, incomplete, or mismatched review blocks both training and evaluation. Example structure (replace every illustrative value with a real reviewed record):

```json
{
  "language_review": {
    "status": "approved",
    "reviewer": "reviewer-id-or-role",
    "reviewed_on": "YYYY-MM-DD",
    "evidence_reference": "internal-language-review-record-id",
    "scope": "model_training"
  }
}
```

Use `model_evaluation` for a test-only dataset. Never copy this example as proof of an actual review. The provenance auditor and training entry point both require the recorded review to be approved for the same scope as the rights approval.

## D. Versioned dataset handoff

Before creating or changing a provenance manifest, record:

- Dataset ID, language ID, version, and exact relative file path.
- SHA-256 of the final UTF-8 file (recompute after every transformation).
- Source record ID and exact license/permission evidence reference.
- Separate approval scopes: training data must be approved for `model_training`;
  held-out test data must be approved for `model_evaluation`.
- Rights reviewer and fluent language reviewer records, with dates and evidence refs.
- Split assignment and deduplication/normalization transformation log.
- Any rejected, excluded, or quarantined portions and the reason.

Do not put reviewer personal contact details or sensitive source content in public
repository files. Store private evidence in an access-controlled location and put
only a stable, non-sensitive evidence reference in the manifest.

## E. Release gate

- [ ] Rights review is explicitly recorded as approved for the exact intended scope.
- [ ] Fluent language review is explicitly recorded and all blocking findings are closed.
- [ ] Provenance manifest validates and hashes match the final files.
- [ ] Split audit reports no prohibited overlap or leakage.
- [ ] Text-quality audit passes or documented exceptions are resolved.
- [ ] Integrated readiness report shows the required per-language and aggregate flags.
- [ ] A human owner has reviewed the complete evidence bundle.

A passing mechanical report does not prove legal permission, language excellence,
factual correctness, safety, or model capability. Training must remain blocked if
any evidence is missing, ambiguous, or rejected.
