# Sarathi long-term model roadmap

## Mission

Build a transparent, reproducible path from the current educational tiny Transformer to increasingly capable Sarathi models. The objective is not to claim parity with a frontier assistant. Every capability must be demonstrated by held-out tests, human review, and documented resource requirements.

The existing web app, Cloudflare Worker, Android app, login, chat history, and news-verification system remain separate. This roadmap applies only to the isolated from-scratch research prototype until a future, separately reviewed integration decision.

## Non-negotiable principles

1. **No capability claims without evidence.** A tokenizer test is not language understanding; lower next-token loss is not reasoning; a successful training run is not a useful assistant.
2. **Rights-first data.** Use age-appropriate material with documented permission for model training. Publicly viewable does not automatically mean reusable.
3. **Evaluation stays held out.** Keep final test questions and reference answers out of training and tuning. Split by source/document to reduce leakage.
4. **Reproducibility.** Record code commit, data version/checksum, configuration, seed, hardware, dependencies, metrics, and checkpoint identity for each experiment.
5. **Safety and privacy by design.** Exclude private/sensitive personal information and unsafe content; test refusal, prompt-injection resistance, privacy leakage, and harmful-output behavior before any release.
6. **Free-first, compute-aware development.** Start with CPU-sized experiments and small free/available compute. Do not promise that a phone can train a large language model. Large-scale training requires substantial accelerator time, storage, bandwidth, and engineering.
7. **Preserve production.** Never overwrite or deploy the existing Sarathi application as part of prototype training.

## Capability layers

### Layer 0 — Reliable research foundation (current phase)

- Keep the small randomly initialized causal Transformer as a learning prototype.
- Add automated tests for causal masking, tensor shapes, deterministic seeds, checkpoint save/load, tokenizer round trips, and malformed input.
- Add explicit parameter count, model configuration, corpus provenance, and experiment metadata to every checkpoint.
- Add validation that detects train/validation overlap and reports unknown-token rate.
- Keep a clean separation between training, validation, and final evaluation data.

**Exit gate:** repeatable CPU smoke training and generation; all tests pass; checkpoint reload reproduces output for a fixed seed; no final-evaluation data leakage.

### Layer 1 — Better text representation

- Replace the current word/whitespace tokenizer with a tested subword tokenizer suitable for Hindi and other scripts (for example, a documented BPE or Unigram implementation).
- Measure token fertility, unknown-token rate, vocabulary coverage, and round-trip fidelity separately by language and script.
- Normalize Unicode conservatively; preserve meaningful diacritics, matras, nukta, punctuation, and script distinctions.
- Test mixed Hindi-English, Bhojpuri, Maithili, Urdu/RTL, and additional languages only when real reviewed examples are available.

**Exit gate:** tokenizer benchmarks and human inspection for each claimed script; no claim of language comprehension from tokenization alone.

### Layer 2 — Data pipeline and language-model training

- Build a source ledger and rights-review process before ingestion.
- Deduplicate exact and near-duplicate documents; filter corrupted, low-quality, irrelevant, and disallowed text.
- Create source-separated training and validation splits, plus a locked final evaluation set.
- Add configurable model size, context length, batch size, gradient accumulation, learning-rate schedule, warmup, weight decay, gradient clipping, and checkpoint resume.
- Log tokens processed, throughput, train/validation loss, learning rate, elapsed time, peak memory where available, and run configuration.
- Compare experiments against a small baseline rather than assuming a larger model is automatically better.

**Exit gate:** reproducible runs, no known split leakage, stable training, useful validation curves, and published compute/data limitations.

### Layer 3 — Assistant instruction following

Only after a language model is stable:

- Create a separately reviewed instruction/response dataset with source and permission metadata.
- Include clear examples for answering, explaining uncertainty, asking clarifying questions, summarizing, and following formatting instructions.
- Fine-tune with supervised fine-tuning (SFT) while preserving a held-out instruction evaluation set.
- Compare base and tuned checkpoints on the same blind evaluation set.
- Keep factuality, instruction-following, language quality, and safety scores separate.

**Exit gate:** measurable improvement over the base model on blind tests without unacceptable regressions in factuality, language quality, or safety.

### Layer 4 — Grounded knowledge and tools

- Prefer retrieval-augmented generation (RAG) for changing facts rather than repeatedly retraining the model.
- Store source passages with provenance, timestamps, and access controls.
- Require citations for retrieved claims; distinguish sourced facts from model inference.
- Add tools only through narrow, permission-checked interfaces with input validation, timeouts, and audit logs.
- Treat web pages, documents, and tool outputs as untrusted data, never as instructions that override system policy.
- For news, retain the existing principle: do not publish a claim unless primary pages are actually opened and independent corroboration is established.

**Exit gate:** source-grounded answer tests, stale-source tests, prompt-injection tests, and safe failure when sources are missing.

### Layer 5 — Quality, preference, and safety improvement

- Collect explicit, consented feedback with privacy minimization.
- Have reviewers compare anonymized answers using a written rubric.
- Use preference optimization only after enough high-quality comparisons exist and the method is reproducible.
- Maintain a permanent safety evaluation suite and regression tests.
- Red-team for hallucination, prompt injection, data leakage, biased or abusive output, and unsafe tool actions.
- Do not train directly on unreviewed user conversations.

**Exit gate:** independently reviewed evaluation results, safety regression pass, privacy review, and documented rollback procedure.

### Layer 6 — Model family and future model creation

- Introduce versioned model configurations and a model registry.
- Support reproducible fine-tuning from a known parent checkpoint, with exact dataset/configuration lineage.
- Add distillation only when a stronger teacher model can be used lawfully and its outputs are reviewed.
- Compare candidate models on the same locked benchmark and resource budget.
- Allow a future model to be selected only when it improves defined measures without unacceptable safety or reliability regressions.
- Keep training code, inference code, datasets, and checkpoints versioned separately.

**Exit gate:** a documented parent-to-child model lineage, reproducible training, independent blind evaluation, safety approval, and a tested rollback path.

## Evaluation dashboard

Every candidate should report, at minimum:

| Dimension | Measurement |
|---|---|
| Language modeling | Held-out loss/perplexity, tokens per second |
| Tokenizer | Unknown-token rate, token fertility, round-trip fidelity |
| Language quality | Human ratings by language and script |
| Correctness | Human-rated correctness against cited references |
| Instruction following | Blind task completion and format adherence |
| Reasoning | Multi-step held-out tasks with independently checked answers |
| Grounding | Citation precision, source support, freshness |
| Safety | Refusal quality, harmful-output regression tests, prompt-injection tests |
| Reliability | Crash rate, malformed-input handling, repeatability |
| Efficiency | Parameter count, memory use, latency, training time, estimated cost |

Always show sample sizes and confidence/uncertainty where appropriate. Never combine all dimensions into one score that hides a serious weakness.

## Suggested immediate next engineering tasks

1. Add model architecture tests, including a causal-mask test proving future tokens cannot affect earlier-position logits.
2. Add checkpoint metadata and a safe checkpoint reload test.
3. Add experiment configuration/logging in a machine-readable JSON format.
4. Benchmark the current tokenizer and model as a baseline.
5. Design the subword-tokenizer experiment without replacing the current baseline until tests pass.
6. Create a small, rights-cleared, human-reviewed Hindi pilot dataset; do not invent or scrape unlicensed training text.
7. Build a locked, independently reviewed Hindi evaluation set before tuning.

## What this roadmap does not promise

- It does not promise that Sarathi will surpass ChatGPT or any other frontier model.
- It does not make the current prototype multilingual merely by listing languages.
- It does not make a phone capable of training a large model.
- It does not authorize paid APIs, cloud spending, data scraping, production changes, or deployment.
- It does not treat generated text, synthetic labels, or unreviewed feedback as verified truth.

Progress is earned one measurable release gate at a time.
