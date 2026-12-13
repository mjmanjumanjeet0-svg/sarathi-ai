# Sarathi QA question-authoring and review rubric

This guide is for creating a held-out evaluation set. It is not a source of factual answers and does not authorize collection or reuse of third-party material.

## Before writing a question

- Confirm that the source is age-appropriate and that its exact license or written permission allows the intended use, including redistribution of the question/reference answer where applicable.
- Record the source title, creator/publisher, canonical URL or physical location, access date, relevant publication date, license/permission reference, language, topic, and reviewer in the project ledger.
- Do not bypass paywalls, access controls, robots restrictions, or other source terms. A publicly viewable page is not automatically reusable.
- Do not include personal, private, or sensitive information.
- Keep final evaluation questions and reference answers separate from training and validation material.

## Question-writing rules

Each question should:

1. Test one clearly stated learning objective.
2. Be answerable from the cited source or an explicitly stated stable body of knowledge.
3. Include enough context to avoid multiple reasonable interpretations.
4. Use natural, age-appropriate language in the declared language and script.
5. Avoid trick wording, hidden assumptions, stereotypes, and unnecessary cultural references.
6. Avoid depending on changing facts unless the question records the relevant "as of" date.
7. Be original wording where the source terms do not explicitly permit copying question text.

## Difficulty labels

- `easy`: one basic fact, definition, or direct step; little inference.
- `medium`: connects two ideas, applies a known rule, or requires a short explanation.
- `hard`: combines several relevant ideas or requires a multi-step explanation supported by the source.

Difficulty is a reviewer judgment, not a measure of model ability. Record the rationale in review notes; do not infer difficulty only from question length.

## Reference-answer review

A reference answer must:
- Directly answer the question and include the essential facts or reasoning steps.
- Be supported by the recorded source; cite a page, section, paragraph, or other precise location where available.
- State important conditions, units, dates, and uncertainty.
- Be written naturally in the target language.
- Accept reasonable equivalent wording where appropriate; note required points rather than insisting on one exact phrase.
- Be independently checked by a fluent, topic-knowledgeable human reviewer.

Never use a model-generated answer as the sole reference answer. If reliable sources disagree, the question is ambiguous, or a reviewer cannot verify the answer, exclude the item until resolved.

## Review decision

Use the following workflow:

1. Author records the source and drafts the question and reference answer.
2. A reviewer other than the author checks rights, source relevance, factual support, language, age suitability, topic, and difficulty.
3. Resolve disagreements using the cited source; preserve a short note of the decision.
4. Mark the record `reviewed` only after all checks pass. Otherwise keep it `pending` or mark it `rejected`.
5. Only reviewed records may enter the held-out QA evaluation set.

## Reviewer checklist

- [ ] Source identity and exact location are recorded.
- [ ] License or written permission and intended reuse rights are checked.
- [ ] Question is clear, single-purpose, and answerable.
- [ ] Topic and language IDs match the catalogs.
- [ ] Difficulty label and rationale are appropriate.
- [ ] Reference answer is independently fact-checked against the source.
- [ ] Language, spelling, script, and meaning are reviewed by a fluent person.
- [ ] Content is age-appropriate and contains no private or sensitive data.
- [ ] Item is not copied into training or validation data.
- [ ] Decision and reviewer are recorded.

## What passing validation means

The automated validator checks structure, selected catalog IDs, duplicates, review metadata, and simple verbatim leakage. It cannot establish legal permission, factual truth, reviewer expertise, or answer quality. A passing record still requires human review. Report sample sizes and limitations with every evaluation result.
