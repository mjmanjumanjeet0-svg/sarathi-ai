# Sarathi AI — Project Progress Register

Last updated: 2026-12-17 (IST)
Repository: https://github.com/mjmanjumanjeet0-svg/sarathi-ai
Working branch: main
Target date: 2026-12-31 (goal, not a completion guarantee)

> This register is the hand-off point between work sessions. Update it after every meaningful task. A task is DONE only when supported by a verifiable commit, test result, deployment check, or other stated evidence.

## Current checkpoint

- Register created and verified on 2026-12-17.
- Register commit: a0e2b32bfafc553172cd6c1a76cd0ed39f3954d3.
- No application source files were changed by the register creation.
- No cleanup deletion has been performed.
- A Worker health response previously shared by the project owner reported success=true, status=running, and zeroCostMode=true. This is only a health check; it does not prove end-to-end chat, news, Android, or model functionality.
- A prior main-branch cleanup audit reported 85 tracked files and no clearly safe obsolete file. No files were deleted.
- Branch sarathi-audit-fixes-2026-10 was previously assessed as having no unique commits compared with main and no matching PR found. It has NOT been deleted.
- The own-model prototype branch feat/sarathi-from-scratch-model is not confirmed complete or production-ready.

## Project constraints

1. Preserve main and all essential app, Worker, Android, tests, and model-source files.
2. No production deployment, merge, release, credential change, or irreversible deletion without explicit owner approval.
3. Zero-cost mode is a requirement; do not introduce paid APIs, gateways, or unexpected spending.
4. Do not claim 100% security or completion without evidence.
5. Do not use a real dataset until its source, license, and permitted use are reviewed.
6. Keep synthetic CI tests distinct from real model training and real-world evaluation.

## Work log

| Date (IST) | Task | Status | Evidence / notes |
|---|---|---|---|
| 2026-12-17 | Create and verify persistent progress register | DONE | Commit a0e2b32bfafc553172cd6c1a76cd0ed39f3954d3; file re-fetched from main successfully. |
| Prior session | Inspect main-branch tree for obvious junk/build artifacts | DONE (audit only) | 85 tracked files reported; no safe deletion candidate identified; nothing deleted. |
| Prior session | Review branches and open PRs | PARTIAL | 21 branches and 12 open PRs were reported; PR-linked branches must not be deleted blindly. |
| Prior check | Worker health endpoint | LIMITED CHECK | Owner shared response reporting running and zeroCostMode=true; not an end-to-end test. |
| Prior review | PR #266 fail-closed rate-limit changes | REVIEWED, NOT MERGED | Draft PR; latest commit CI was not confirmed; no production deployment claimed. |

| 2026-12-17 | Re-read register and verify main baseline CI | DONE (limited baseline) | Latest previously recorded main source commit c0038a25e5836aca63f9727aed65e5e3511de356 has Validate Sarathi AI run #2673 (ID 49528079802) completed with conclusion success. Register-only commit has no push workflow run returned. PR #266 remains open and Draft; not merged or deployed. |\n\n## Open work — priority order

### P0 — Establish a reliable baseline
- [x] Read current main commit and confirm repository state: source baseline c0038a25e5836aca63f9727aed65e5e3511de356; register commit a0e2b32bfafc553172cd6c1a76cd0ed39f3954d3.
- [x] Inspect recorded CI for main: Validate Sarathi AI run #2673 (ID 49528079802), completed/success on c0038a25e5836aca63f9727aed65e5e3511de356. This is one workflow, not proof all app paths pass.
- [ ] Confirm Worker health and separately test permitted login/chat paths without exposing secrets.
- [ ] Confirm Android build and app login/chat behavior on a test device.
- [ ] Record current known failures with exact logs and reproduction steps.

### P1 — Security and release readiness
- [ ] Review PR #266 and its latest workflow runs; decide whether to revise, merge, or close only with owner approval.
- [ ] Verify rate-limiter binding/configuration in intended environments.
- [ ] Review authentication, session handling, input validation, abuse controls, and error handling.
- [ ] Check for committed secrets without printing secret values into this register.
- [ ] Prepare a release checklist; do not deploy without explicit approval.

### P1 — News feature reliability
- [ ] Reproduce current news-search behavior and collect a fresh diagnostic log.
- [ ] Verify independent source URLs, page-open/read status, dates, event matching, and duplicate/agency-copy filtering.
- [ ] Confirm the system returns no verified article when independent corroboration is missing.
- [ ] Test cache HIT/MISS behavior and ensure stale results are not presented as current.
- [ ] Record exact verified/rejected counts from a real test; do not invent counts.

### P2 — Own-model development
- [ ] Audit feat/sarathi-from-scratch-model against main and review prototype scope.
- [ ] Define model architecture, tokenizer, data format, evaluation criteria, and compute constraints.
- [ ] Review dataset provenance, licensing, consent, and redistribution restrictions before using real data.
- [ ] Separate prototype/CI validation from actual training and independent evaluation.
- [ ] Do not call the model complete until reproducible evaluation results exist.

### P2 — Cleanup
- [ ] Re-check current main tree and references before proposing file deletion.
- [ ] Keep files referenced by source, tests, docs, workflows, or build configuration.
- [ ] Review each candidate branch for open PRs, unique commits, and recoverability.
- [ ] Delete only individually confirmed obsolete items with owner approval and a supported GitHub action.

## Session hand-off template

### Session: YYYY-MM-DD
- Goal:
- Files/branches/PRs inspected:
- Changes made:
- Commit SHA:
- Tests run and exact results:
- Deployment check (if any):
- Issues found:
- Items not changed:
- Next exact action:
- Owner approval required:

## Status definitions

- NOT STARTED — no work performed.
- IN PROGRESS — started, not verified complete.
- BLOCKED — cannot proceed; reason recorded.
- DONE — completion supported by evidence.
- LIMITED CHECK — only a narrow health or smoke check passed; not full functionality.
- NOT VERIFIED — evidence is missing or stale.

## Change history

- 2026-12-17: Initial register drafted. Historical checkpoint notes are from prior sessions; re-verify live state before code, cleanup, merge, or deployment decisions.
\n### Session: 2026-12-17\n- Goal: Resume from the persistent register and establish current baseline.\n- Files/branches/PRs inspected: SARATHI_PROGRESS.md, main commit history, PR #266.\n- Changes made: Updated this register only; no application code changed.\n- Commit SHA: pending this register update.\n- Tests run and exact results: Retrieved existing main Validate Sarathi AI workflow run #2673 (ID 49528079802): completed, success. No new test was triggered.\n- Deployment check: None.\n- Issues found: PR #266 is still open and Draft; not merged/deployed. Other runtime/news/Android end-to-end checks remain unverified.\n- Items not changed: main application code, PR state, deployment, files/branches.\n- Next exact action: Inspect latest main CI jobs and establish current Worker/login/chat/Android test evidence; then continue security review.\n- Owner approval required: Any merge, deployment, release, or deletion.\n