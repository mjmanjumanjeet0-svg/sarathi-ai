# Sarathi from-scratch model — release completion gates

Status: NOT COMPLETE. This checklist defines evidence required before calling the model or product final.

## Gate 0 — repository safety
- [ ] Experimental branch is reviewed and changes are isolated.
- [ ] Existing web app, Android app, production Worker, login, chat history, and news verification have regression coverage.
- [ ] No paid service, billing, secret, or production credential is introduced without explicit authorization.

## Gate 1 — data rights and quality
- [ ] Every training and validation item has source provenance and a documented rights basis.
- [ ] Personal or sensitive data is excluded.
- [ ] Training, validation, and final evaluation sources are disjoint by canonical URL and content fingerprint.
- [ ] Evaluation items satisfy docs/EVALUATION_DATASET_SCHEMA.md and have independent human approval.
- [ ] The real approved dataset is versioned and its content hash is recorded.

## Gate 2 — model reproducibility
- [ ] Model architecture, parameter count, tokenizer vocabulary, context length, and configuration are recorded.
- [ ] Training is reproducible from a documented command and fixed seed where applicable.
- [ ] Checkpoints include optimizer/config metadata and can be loaded in a clean environment.
- [ ] Training curves report train and validation metrics separately; no last-minibatch loss is mislabeled as dataset average.
- [ ] CPU training works within documented resource limits. Accelerator use must remain optional and cost-free unless separately approved.

## Gate 3 — capability evaluation
- [ ] A frozen, held-out evaluation set exists for every claimed language and subject.
- [ ] Baselines and metrics are reported per language, subject, and difficulty.
- [ ] Human review measures factual correctness, relevance, clarity, and language quality with multiple independent reviewers.
- [ ] Unsupported answers, refusals, prompt injection, and out-of-scope questions are tested.
- [ ] No capability claim is made for an empty or untested category.

## Gate 4 — product integration and safety
- [ ] The model runs behind an explicit experimental feature flag.
- [ ] Timeouts, rate limits, memory limits, input validation, and safe fallback behavior are tested.
- [ ] No model response can bypass existing news-source verification.
- [ ] Privacy, security, and abuse tests pass.
- [ ] Rollback to the current production model is tested.

## Gate 5 — release
- [ ] All required CI jobs pass on the exact release commit.
- [ ] Android build, Worker tests, deployment health, and web regression tests pass.
- [ ] Human acceptance review is complete.
- [ ] Release notes document known limitations and supported languages.
- [ ] A tagged release is created only after all gates above pass.

## Current evidence
As of 2026-12-12, the experimental branch contains continuation notes and an evaluation-data schema. Earlier CI runs for commit 17de97d on the repository's other observed history passed JavaScript/manifest validation, Worker self-test, Android debug build, and Worker deployment checks. Those runs do not prove the experimental model branch passes CI or that the from-scratch model is capable or release-ready.

## Next actionable step
Inspect the experimental branch's actual model code and existing tests, then add a deterministic dataset-schema validator and regression tests in the repository's established test structure. Do not invent a real question bank or mark placeholder examples as approved.
