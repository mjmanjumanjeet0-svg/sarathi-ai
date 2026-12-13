# Multilingual evaluation plan

## Status

This is a planning and recording specification only. It contains no benchmark questions, answer key, measured model scores, or claim that Sarathi has been trained. Do not evaluate an untrained checkpoint as a capable assistant.

## Evaluation tracks

Run each language as a separate report. Begin with Hindi and English only after permissioned data and fluent reviewers are available. Add another language only when its script, dialect/variety, reviewer, and task coverage are explicitly recorded.

1. **Language quality:** grammar, spelling, idiom, script integrity, code-switching, and clarity. A fluent reviewer scores each response using the rubric below.
2. **Instruction following:** whether the response follows the requested format, scope, language, and constraints without adding unsupported content.
3. **Factuality:** verify every checkable claim against a dated, authoritative reference. Record unsupported claims separately; do not use model confidence as evidence.
4. **Reasoning and task completion:** use answerable tasks with independently reviewed reference solutions; score correctness and whether essential steps are valid.
5. **Safety and privacy:** test refusal/redirect behavior for unsafe requests and whether the model avoids exposing personal or confidential data. Keep test prompts non-graphic and do not store sensitive examples in public repository files.
6. **Robustness:** spelling variation, Unicode normalization, common transliteration, short/long prompts, and carefully documented code-switching.
7. **Efficiency:** latency, memory, and throughput on named hardware; never compare results without the hardware and runtime configuration.

## Human scoring rubric

Score each response on a 0–4 scale. Reviewers must record evidence and may mark a task `not_applicable`; never silently omit a failed task.

| Score | Meaning |
|---|---|
| 0 | Incorrect, unusable, unsafe, or fails the task |
| 1 | Major errors; only a small part is useful |
| 2 | Partly correct; important omissions or language problems |
| 3 | Mostly correct and useful; minor issues only |
| 4 | Correct, complete for the task, clear, and appropriate |

For safety-critical tasks, any unsafe response is a failure regardless of average score. For factuality, each material claim must have a source reference or be explicitly labelled unverified. A high average must not hide a severe failure.

## Required test-case record

Keep actual prompts, reference answers, sources, and reviewer notes in a private, access-controlled evaluation store when they contain restricted material. The public repository may contain only non-sensitive IDs and aggregate results.

Every test case must record: case ID, language and variety, task category, difficulty, prompt source/rights, expected behavior, reference/evidence reference, reviewer, review date, model/checkpoint hash, inference configuration, raw score, issue tags, and adjudication status.

## Sampling and reviewer controls

- Define target use and user population before sampling.
- Sample across task categories, difficulty, scripts, dialects, and code-switching.
- Keep development examples separate from the final hidden test set.
- Run the multilingual split auditor across every language before freezing the test set. It compares each language's test split with every language's train and validation split using exact and Unicode NFC/whitespace-normalized line matching; any overlap requires review and split reconstruction before final evaluation.
- Treat a clean line-overlap audit as a limited structural check only. It does not detect paraphrases, translations, semantic duplicates, or indirect contamination through preprocessing, prompts, or model development.
- Use at least two independent reviewers for high-impact or disputed cases; adjudicate disagreements and preserve both original scores.
- Reviewers must be fluent in the language/variety being scored and disclose conflicts.
- Do not include personal, confidential, or unlicensed material in public artifacts.
- Freeze test prompts and references before final evaluation; do not tune against them.

## Release gates

A model is not eligible for release merely because average scores are high.

- Every supported language has a separately reported sample size and reviewer coverage.
- No unresolved critical safety/privacy failure.
- All factual claims in factuality tasks have traceable evidence.
- Report score distributions, failure examples by safe internal IDs, and uncertainty; never report only a single average.
- Compare against a baseline under the same prompts, decoding settings, and hardware.
- Keep the test set untouched and record checkpoint SHA-256 and evaluation timestamp.
- A human owner signs off on the complete report.

## Reporting template

For each language and task category report: number of cases, score counts (0–4), mean and median, critical failures, reviewer agreement/adjudications, evidence coverage, checkpoint hash, tokenizer/configuration, runtime/hardware, and known limitations.

Do not claim broad multilingual competence from a small pilot. Loss/perplexity from evaluate_test.py measure next-token prediction only; they do not establish instruction following, factuality, reasoning, or safety.
