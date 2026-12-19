# Sarathi AI — Project Progress Register

Last updated: 2026-12-19 (IST)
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

| 2026-12-17 | Re-read register and verify main baseline CI | DONE (limited baseline) | Latest previously recorded main source commit c0038a25e5836aca63f9727aed65e5e3511de356 has Validate Sarathi AI run #2673 (ID 49528079802) completed with conclusion success. Register-only commit has no push workflow run returned. PR #266 remains open and Draft; not merged or deployed. |

## Open work — priority order

### P0 — Establish a reliable baseline
- [x] Read current main commit and confirm repository state: latest main commit d57e9c1715871f72a9f573a25fd0e8721a1e6b46 (documentation/register updates); previous source baseline c0038a25e5836aca63f9727aed65e5e3511de356.
- [x] Inspect recorded CI for main: Validate Sarathi AI run #2673 (ID 49528079802), completed/success on c0038a25e5836aca63f9727aed65e5e3511de356. This is one workflow, not proof all app paths pass.
- [ ] Confirm Worker health and separately test permitted login/chat paths without exposing secrets.
- [ ] Confirm Android build and app login/chat behavior on a test device.
- [ ] Record current known failures with exact logs and reproduction steps.

### P1 — Security and release readiness
- [x] Review PR #266 latest workflow runs and code path (review only): self-test, Android debug APK build, and validation all passed on head e2ce2093553d6989349918192c54cb81f165a547. Self-test log confirms worker security HTTP tests, session token security tests, and live Worker health check passed. PR remains open/Draft, not merged/deployed.
- [ ] Reconcile PR #266 branch with current main (branch is 27 commits ahead and 5 behind) and rerun CI before any merge decision; no merge without owner approval.
- [ ] Verify rate-limiter binding/configuration in intended environments. PR branch defines 10 requests/60 seconds and a separate preview namespace; production binding has not been independently verified here.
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
- NOT VERIFIED — evidence is missing or stale.## Change history

- 2026-12-17: Initial register drafted. Historical checkpoint notes are from prior sessions; re-verify live state before code, cleanup, merge, or deployment decisions.

### Session: 2026-12-17
- Goal: Resume from the persistent register and establish current baseline.
- Files/branches/PRs inspected: SARATHI_PROGRESS.md, main commit history, PR #266.
- Changes made: Updated this register only; no application code changed.
- Commit SHA: 4b1177500145063136c1b9814ce83cc8b6ce4337.
- Tests run and exact results: Retrieved existing main Validate Sarathi AI workflow run #2673 (ID 49528079802): completed, success. No new test was triggered.
- Deployment check: None.
- Issues found: PR #266 is still open and Draft; not merged/deployed. Other runtime/news/Android end-to-end checks remain unverified.
- Items not changed: main application code, PR state, deployment, files/branches.
- Next exact action: Inspect latest main CI jobs and establish current Worker/login/chat/Android test evidence; then continue security review.
- Owner approval required: Any merge, deployment, release, or deletion.


### Session: 2026-12-17 (continued)
- Goal: Inspect security PR #266 test evidence and implementation.
- Files/branches/PRs inspected: PR #266 head e2ce2093553d6989349918192c54cb81f165a547; worker.js and wrangler.toml on security/fail-closed-rate-limit; workflow jobs and logs.
- Changes made: Updated this progress register only; no application code or deployment changed.
- Commit SHA: 4054212aa3a316ccbf5ac79df6ca399f06398295.
- Tests run and exact results: Existing PR checks all completed successfully: Sarathi AI self-test (run 50062068738; worker-security HTTP tests PASS, session-token security tests PASS, live Worker health PASS), Android debug APK build (run 50062069536), and Validate Sarathi AI (run 50062069185). Main baseline Validate run 49528079802 also succeeded.
- Deployment check: CI performed live Worker health GET; no deployment performed by this session.
- Issues found: PR branch diverges from current main (27 ahead, 5 behind). Tests are green on PR head but branch needs reconciliation and fresh checks before merge. Rate limit config in PR branch specifies 10 requests per 60 seconds with a separate preview namespace; production binding not independently verified.
- Items not changed: PR status, main app code, production config, deployments, files/branches deletion.
- Next exact action: Reconcile PR branch against latest main safely; inspect current main/PR diffs and ensure only intended source changes remain, then rerun all PR checks.
- Owner approval required: Merge, deployment, release, or deletion.


### Session: 2026-12-17 (continued — latest main and PR reconciliation review)
- Goal: Resume from the register, refresh the main/PR state, and decide whether PR #266 is safe to reconcile.
- Files/branches/PRs inspected: SARATHI_PROGRESS.md on main; latest main commit d57e9c1715871f72a9f573a25fd0e8721a1e6b46; PR #266 and its three-file patch.
- Changes made: Progress register only. No application source, branch, PR state, or deployment changed.
- Register update commit: 017a8d4dbc5838f40c41ebc2925b41d03ccb62bd (this session's verified register update).
- Tests run and exact results: PR #266 head e2ce2093553d6989349918192c54cb81f165a547 has three completed successful runs: Sarathi AI self-test #1624 (run 50062068738), Android debug APK build #1904 (run 50062069536), and Validate Sarathi AI #2680 (run 50062069185). Their jobs all report completed/success. Main latest commit d57e9c1715871f72a9f573a25fd0e8721a1e6b46 has no push workflow runs returned and its commit status is pending with zero statuses; therefore current-main CI is NOT VERIFIED.
- PR review: PR #266 remains open and Draft. GitHub compare main...security/fail-closed-rate-limit reports diverged, 27 commits ahead and 8 behind, mergeable=false, with the same three intended changed files (tests/sarathi-selftest.mjs, worker.js, wrangler.toml). Do not merge or assume a clean merge. Reconciliation is blocked pending investigation of the mergeability result and current-main checks.
- Code review note: Reviewed patch adds fail-closed behavior for absent/throwing/malformed rate-limit bindings, moves checks before parsing/auth-sensitive work, adds body-size bounds and runtime tests. No production behavior has been deployed from this PR.
- Deployment check: None in this session. CI self-test includes a live Worker health GET, but it is not a live login/chat end-to-end test.
- Issues found: The earlier register statement of 27 ahead/5 behind is stale; refreshed comparison is 27 ahead/8 behind. Latest main has no returned push workflow run; do not state its CI is green.
- Items not changed: No merge, branch update, production Worker, Android release, files or branch deletion.
- Next exact action: Review GitHub's mergeable_state for PR #266. The eight commits on main since the merge base are documentation-only (README.md, SARATHI_PROGRESS.md, docs/sarathi-from-scratch/README.md); they do not overlap the PR's three changed source/test/config files. However GitHub still reports mergeable=false, so do not merge until the reported state is resolved and fresh checks run. Separately run a safe live login/chat test only with user-provided execution context; never log credentials.
- Owner approval required: Merge, production deployment, release, or deletion.


### Session: 2026-12-17 (continued — PR mergeability recheck)
- Goal: Re-read the register and re-check PR #266 after the earlier GitHub mergeability=unknown state.
- Files/branches/PRs inspected: SARATHI_PROGRESS.md on main; PR #266 metadata; latest main commits.
- Changes made: Progress register only. No application source or branch/PR state changed.- Register update commit: pending this update.
- Tests run and exact results: No new CI or runtime tests run. Previously reported PR-head checks remain successful, but were not rerun in this sub-session.
- PR status: PR #266 remains open and Draft. Fresh PR metadata now reports mergeable=true and mergeable_state=clean (previous fetch had unknown/null). This resolves the earlier mergeability warning at the metadata level. However PR metadata reports base ref main with base SHA 86cba33f7299b0bccd08cce6107086d9b38b44a0, while the current main history includes subsequent documentation-only commits through 1bfda4e214ddd59357c4222a9d7c687faa5be5ec. Verify PR base SHA and current branch tip before treating this as final release readiness.
- Current main tip: 1bfda4e214ddd59357c4222a9d7c687faa5be5ec (register/documentation commits only since the recorded source baseline).
- Safety decision: Do not merge or mark ready. PR is still Draft and owner approval is required. Before merge, refresh branch/PR checks and verify current main tip/base relationship; then ask owner to explicitly approve merge.
- Next exact action: Confirm PR #266 latest required checks against current head and determine why API base SHA appears behind current main; no production changes.
- Owner approval required: Merge, deployment, release, or deletion.


### Session: 2026-12-17 (continued — current main CI and PR head status)
- Goal: Continue from the register; refresh current-main CI and PR #266 status before any merge decision.
- Files/branches/PRs inspected: SARATHI_PROGRESS.md on main; current main commit 02684426cd47d01263c85a5ba03cb1cfc269063f; PR #266 head e2ce2093553d6989349918192c54cb81f165a547.
- Changes made: Progress register only. No application source code, PR, branch, or Worker configuration changed.
- Register update commit: pending this update.
- Current main CI: 4/4 check runs completed successfully on commit 02684426cd47d01263c85a5ba03cb1cfc269063f: build, report-build-status, deploy (GitHub Pages), and Workers Builds: sarathi-ai. Cloudflare Workers Builds reported successful build and a version ID; this check alone is not independent proof of live Worker end-to-end behavior. GitHub Pages deploy check also succeeded.
- PR #266: still open and Draft. Latest PR metadata fetch reports mergeable=false. PR head commit status endpoint reports pending with zero legacy statuses. Previously observed three GitHub Actions workflow runs on this head (self-test, Android debug APK, Validate Sarathi AI) were completed/success, but current PR status is not a green aggregate and mergeability remains false. Do not merge.
- Test limitations: No fresh PR-head workflow runs were initiated. No real login/chat end-to-end test, no news corroboration test, and no phone-side Android test run in this session.
- Deployment: Main commit's GitHub Pages deployment check succeeded; Cloudflare Workers build check succeeded. No manual production Worker deployment performed.
- Next exact action: Investigate why PR #266 reports mergeable=false using refreshed compare/base/head metadata and latest checks; then prepare a non-production integration path only if safe. Do not push/merge or deploy without explicit owner approval.
- Owner approval required: Merge, production deployment, release, or deletion.


### Session: 2026-12-17 (continued — PR #266 mergeability discrepancy resolved)
- Goal: Investigate the inconsistent mergeability readings and the current-main divergence.
- Files/branches/PRs inspected: SARATHI_PROGRESS.md; PR #266 raw GitHub REST metadata; PR #266 diff/comments; compare merge-base 86cba33f7299b0bccd08cce6107086d9b38b44a0 against main and security/fail-closed-rate-limit.
- Findings: The PR's common merge-base is 86cba33f7299b0bccd08cce6107086d9b38b44a0. Current main is 12 commits ahead of that base and the PR branch is 27 commits ahead / 12 behind main. The 12 main-side commits touch only README.md, SARATHI_PROGRESS.md, and docs/sarathi-from-scratch/README.md. The PR changes only tests/sarathi-selftest.mjs, worker.js, and wrangler.toml; no changed-file overlap is present.
- Mergeability discrepancy: The raw GitHub REST GET /pulls/266 returned mergeable=true and mergeable_state=clean at the time of this check. The connector metadata helper simultaneously returned mergeable=false. Treat the raw PR response as the more direct current observation, but do not assume all checks are satisfied. This likely reflects stale/inconsistent metadata from the helper rather than a confirmed source conflict. The PR is still Draft.
- PR CI: Three recorded PR-head workflows remain completed/success (self-test, Android debug APK, Validate Sarathi AI), but no new PR-head runs were started in this session. Cloudflare PR preview comment says deployment was skipped / not deployed for commit 65630ad; no preview deployment confirmation for current head.
- Code review observations: PR implements fail-closed rate limiting for missing/throwing/malformed limiter, preserves 429 for exceeded limits, moves checks earlier, and adds streamed body size ceilings and runtime tests. Patch reviewed; no source code changed.
- Changes made: Progress register only. No merge, branch update/rebase, source edits, or production deployment.
- Tests run: No new CI/runtime tests. Comparison and patch inspection only.
- Next exact action: Keep PR #266 unmerged while Draft and owner approval is absent. If owner explicitly approves, refresh PR head/base and required checks immediately before merge; do not manually update/rebase the feature branch without approval.
- Owner approval required: Merge, branch rewrite/update, production deployment, release, or deletion.



### Session: 2026-12-17 (continued — latest baseline and CI refresh)
- Goal: Resume from the persistent register, refresh main/PR #266 state, and confirm the next safe work item.
- Files/branches/PRs inspected: SARATHI_PROGRESS.md; main; PR #266; security/fail-closed-rate-limit; workflow job details.
- Current main tip: 2bee2222133b102d04d71ae75974b68a30f7898d. This commit changes only SARATHI_PROGRESS.md. The register fetched from main had blob SHA 1c087a69161c82292b2f49f8fe5cac0e50494a1c.
- Current main CI: No push or pull_request workflow runs were returned for this documentation-only main tip. Therefore current-main CI is NOT VERIFIED; do not infer green checks from prior source commits.
- PR #266 current state: Open, Draft, not merged. Head remains e2ce2093553d6989349918192c54cb81f165a547; PR base SHA remains 86cba33f7299b0bccd08cce6107086d9b38b44a0. Compare main...PR reports diverged, 27 commits ahead and 13 behind; the main tip is 13 commits beyond the common merge base. PR changed files remain tests/sarathi-selftest.mjs, worker.js, and wrangler.toml.
- Mergeability: fetch_pr helper reports mergeable=false, while raw REST PR metadata currently reports mergeable=null and mergeable_state=unknown. This is not a confirmed merge-ready state. PR remains Draft and must not be merged.
- Existing PR-head CI: The three recorded runs for head e2ce2093553d6989349918192c54cb81f165a547 remain completed/success: self-test run 50062068738 (worker-self-test job success), Android APK run 50062069536 (build job success), Validate run 50062069185 (JavaScript and Android manifest checks job success). These are existing runs, not newly triggered checks.
- Live Worker check: A direct health URL read was attempted through the available web reader but the endpoint was inaccessible to that reader. No fresh live health/login/chat result was established in this session.
- Changes made: Progress register only. No application source, PR, branch, production Worker, Android release, or deployment changed.
- Tests run: No new CI, runtime, news, or Android-device tests. Existing PR workflow job results were refreshed and inspected.
- Next exact action: Establish current main source CI and a safe live Worker smoke-test path; separately prepare a user-assisted test for login/chat without sharing credentials. Then proceed to news dual-source verification. Keep PR #266 Draft/unmerged until the owner explicitly approves and fresh required checks are confirmed.
- Owner approval required: Merge, branch update/rebase, production deployment, release, or deletion.


### Session: 2026-12-17 (continued — main Worker security gap identified)- Goal: Continue the next baseline task by inspecting the current main self-test workflow, Worker entry point, rate-limit behavior, and PR #266 patch.
- Files inspected on main: .github/workflows/sarathi-selftest.yml (blob c42b3e25c2d8547d61cf33bdc6ab35fae76f58f4), tests/sarathi-selftest.mjs (blob ca9a1c0a7e7dcdcf2f7bbd0ed140fb5d3d1104d4), wrangler.toml (blob fc0a62e62b9cdd87de4b3d42b28a38e86b644432), worker.js (blob 987101ac5cd838a56c7f0f3a6550386e00adeb90); PR #266 refreshed.
- Critical finding on current main: worker.js isRateLimited() returns false if SARATHI_RATE_LIMITER is missing and also returns false if the binding throws. This is fail-open behavior. The current main code therefore does not have the fail-closed protection proposed by PR #266. Do not describe main as having that protection.
- PR #266 patch specifically changes missing, throwing, or malformed limiter results to an "unavailable" outcome and returns HTTP 503 for login/chat/repair; actual rate-limit exhaustion remains 429. PR remains open and Draft, head e2ce2093553d6989349918192c54cb81f165a547, mergeable=false per latest fetch_pr response. Patch is not deployed.
- Main self-test workflow is configured for push changes to worker.js/tests/workflow, pull requests on those paths, and workflow_dispatch. Its live health step performs GET on Worker root and validates service/status. The available GitHub connection exposes no workflow-dispatch action, and no relevant source file was changed to trigger a push run.
- Live Worker URL read via web reader was inaccessible; no fresh live health result, login/chat result, or production configuration proof established.
- Current main CI remains NOT VERIFIED for latest main tip. Existing PR-head workflows are historical checks and do not prove current main.
- Changes made: Progress register only. No Worker/app source code, PR, branch, secrets, Cloudflare settings, or deployment changed.
- Tests run: Static source inspection only. No new runtime or end-to-end tests.
- Next exact action: Treat main's fail-open rate limiter as a release-blocking security gap. Keep PR #266 Draft/unmerged until its branch is reconciled by an approved process, fresh required checks pass, production rate-limiter binding/config is independently confirmed, and the owner explicitly approves. Then establish a supported live Worker smoke-test route and test login/chat without exposing credentials.
- Owner approval required: PR merge, branch update/rebase, production deployment, release, or deletion.



### Session: 2026-12-17 (continued — refreshed security PR and current-main CI)
- Goal: Resume from the register, verify latest main/PR #266 state, and inspect the proposed fail-closed fix and limiter configuration.
- Register fetched first from main; fetched blob SHA before update: 42ca1cc695549af6186f0d7a01b9f99c46f3ca74. Main tip at time of check: 6201cd33be5903098322ff072189ee16925a8b30.
- Current main source finding reconfirmed in worker.js: isRateLimited() returns false when SARATHI_RATE_LIMITER is missing and also returns false when limit() throws. This remains a release-blocking fail-open gap.
- Current main wrangler.toml does declare [[ratelimits]] SARATHI_RATE_LIMITER with namespace_id 726104 and limit 10 per 60 seconds. This declaration does not remove the fail-open behavior if the binding is unavailable at runtime.
- PR #266 remains open, Draft, and unmerged; head e2ce2093553d6989349918192c54cb81f165a547; base main. PR compare against current main: diverged, 27 commits ahead and 15 behind, merge base 86cba33f7299b0bccd08cce6107086d9b38b44a0; changed files remain tests/sarathi-selftest.mjs, worker.js, wrangler.toml.
- Mergeability metadata remains inconsistent: connector fetch_pr reports mergeable=false; raw GitHub REST reports mergeable=true and mergeable_state=clean, while raw PR base SHA is still the old merge-base 86cba33f7299b0bccd08cce6107086d9b38b44a0 rather than current main. Do not treat this as safe/ready to merge; branch is behind current main and PR is Draft.
- PR patch review: fail-closed function returns "unavailable" for missing, throwing, or malformed limiter results; endpoint handlers map unavailable to HTTP 503 and actual limit exhaustion to HTTP 429. PR adds runtime Worker-handler tests and a separate preview rate-limit namespace. Patch is not merged or deployed.
- CI refresh: no push workflow runs found for current main tip 6201cd33be5903098322ff072189ee16925a8b30. Three existing PR-head workflow runs for e2ce209... remain completed/success (self-test, Android APK, Validate), but are historical and do not establish current-main CI or fresh PR checks.
- Changes made: progress register only. No source code, branch, PR, Worker settings, secrets, deployment, or release changed.
- Tests run: static inspection of main worker.js, main and PR wrangler.toml, PR patch, current main workflow-run list, and PR-head workflow-run list. No new tests or live login/chat/news/device test run.
- Next exact action: keep PR #266 Draft/unmerged. A safe integration plan must first reconcile the 15-commit branch lag, refresh/re-run required CI on the reconciled head, confirm the production rate-limiter binding independently, and obtain explicit owner approval before merge/deploy. Do not rewrite/update the PR branch without approval.
- Owner approval required: branch update/rebase, merge, production deployment, release, or deletion.



### Session: 2026-12-17 (continued — PR check-runs and approval boundary)
- Goal: Continue safely after the owner did not explicitly approve the previously proposed PR branch update.
- Register fetched first from main; pre-update blob SHA: bc118261365e74a736609eac307d1c09dd6a15f3. Current main tip at check: d0602decfa14f430b9552b351eb2fc13b0b04f5d.
- PR #266 refreshed: open, Draft, unmerged; head e2ce2093553d6989349918192c54cb81f165a547. fetch_pr reports mergeable=false. The PR's current head is unchanged.
- Fresh check-runs API read for PR head returned four completed successful checks: Workers Builds: sarathi-ai; Android build; JavaScript and Android manifest checks; worker-self-test. These checks were last run 2026-12-17 around 13:18–13:19 UTC and are existing PR-head runs, not newly initiated. The commit combined legacy status is pending with zero legacy statuses; this should not be mistaken for failed tests, but also not treated as a complete green required-check summary.
- Workflow definition on main confirms self-test runs on PR changes to worker.js/tests/workflow and includes a live health fetch against https://sarathi-ai.mjmanjeet0.workers.dev/. No new workflow was dispatched. No fresh live health check result was independently obtained.
- PR #262 also remains open and Draft: “Add isolated from-scratch Sarathi language model prototype.” No code or tests for #262 were modified in this session.
- Approval boundary: The prior question asked permission to update/reconcile PR #266 branch with main. The owner replied only “सारथी आगे बढ़ाओ,” which is not explicit approval for branch rewrite/update. Therefore no branch update, rebase, merge, deployment, or release was performed.
- Changes made: progress register only. No source code, branch, PR metadata, Worker settings, secrets, deployment, or release changed.
- Tests run: GitHub check-run/status inspection and workflow-definition inspection only; no new tests or runtime checks.
- Next exact action: Keep PR #266 Draft/unmerged. Continue non-mutating review if possible; before any branch update/rebase, ask for explicit approval in clear terms. After approved reconciliation, run fresh CI, verify live Worker health and production rate-limit binding, then request separate merge/deploy approval.
- Owner approval required: branch update/rebase, merge, production deployment, release, or deletion.



### Session: 2026-12-17 (continued — deeper read-only review of PR #266)
- Goal: Perform additional non-mutating review because the owner said “सारथी आगे बढ़ाओ” but did not explicitly authorize the previously requested branch update/rebase.
- Register fetched first from main; pre-update blob SHA: 3a76d7b4c8dfe851c42043c0e293e1ab85f4198d.
- PR #266 fail-closed implementation review:
  - isRateLimited() returns "unavailable" when the binding is missing, the limiter throws, or the result lacks a boolean success field.
  - Login maps unavailable to HTTP 503 and exhausted limit to HTTP 429.
  - Chat verifies signed session first, then checks the limiter before parsing request JSON; unavailable maps to 503, exceeded limit to 429. Deterministic local shortcut replies are also covered by rate limiting.
  - Repair-proposal endpoint checks feature flag, then limiter, then authorization, before reading/parsing request body; unavailable maps to 503 and exhausted limit to 429.
- PR tests inspection: tests include actual Worker-handler HTTP tests with mocked bindings for missing/throwing/malformed limiter results, repair attempts and 429 threshold, chat missing/throwing/denied limiter, local shortcut throttling, and login limiter-before-body-parse. These are source-reviewed tests; they were not executed in this session.
- Main branch still contains the fail-open helper (missing binding -> false; thrown error -> false). PR remains the only inspected location with the fail-closed helper.
- No source code or branch update was made. The request “सारथी आगे बढ़ाओ” does not explicitly authorize rewriting/updating PR branch history. PR #266 remains Draft and unmerged.
- Changes made: progress register only. No test execution, branch update/rebase, merge, Cloudflare setting change, production deployment, release, or deletion.
- Next exact action: ask for explicit authorization to update/rebase PR #266 branch with current main. After authorization, perform the update only after confirming the exact intended operation; then rerun fresh checks. Merge and deployment require separate approval.
- Owner approval required: branch update/rebase, merge, production deployment, release, or deletion.



### Session: 2026-12-17 (PR #266 branch synchronized with main)
- Owner gave affirmative approval (“हां”) to update the PR #266 branch with latest main.
- Important operation detail: a true interactive rebase operation was not exposed by the connected GitHub actions. To avoid rewriting the existing branch history, a non-force, fast-forward ref update was made to a newly created two-parent merge commit. This is a merge-based branch synchronization, not a rebase.
- Before update, confirmed main-only changes since merge base were limited to README.md, SARATHI_PROGRESS.md, and docs/sarathi-from-scratch/README.md; PR branch-only code changes were tests/sarathi-selftest.mjs, worker.js, and wrangler.toml. No same-file overlap was found.
- Merge commit: 5171ad67b4f668f52b6a4ba02c2705e886ed200e. Parents: prior PR head e2ce2093553d6989349918192c54cb81f165a547 and main d32e8b75d216f8a2101c4af8ec7a72375c5289be.
- Branch update succeeded with expected-old-head protection; new PR head verified as 5171ad67b4f668f52b6a4ba02c2705e886ed200e.
- Post-update comparison: branch is 28 commits ahead and 0 behind main; only PR code files remain changed relative to main (tests/sarathi-selftest.mjs, worker.js, wrangler.toml).
- PR #266 remains open and Draft, unmerged; GitHub reports mergeable=true. This is not merge approval and not production readiness.
- Fresh checks triggered for the new merge commit and were in progress at inspection: worker-self-test, build (Workers Builds), JavaScript and Android manifest checks. No completed result yet. Combined legacy commit statuses list was empty; do not call checks green until check-runs finish.
- No merge, production deployment, Worker settings/secrets change, release, or file deletion occurred.
- Next: monitor these three new check-runs; inspect any failures and fix only with appropriate authorization. Then independently verify runtime/production rate-limit binding and live endpoint behavior. Merge and deployment each require separate explicit approval.



### Follow-up: 2026-12-17 (first fresh check result)
- Rechecked PR #266 merge commit 5171ad67b4f668f52b6a4ba02c2705e886ed200e after CI started.
- worker-self-test completed successfully at 2026-12-17T14:13:50Z.
- Workers Builds: sarathi-ai, build, and JavaScript and Android manifest checks were still in progress at the latest poll; no conclusion recorded yet.
- PR remains open, Draft, and unmerged. GitHub's mergeable field returned false on the latest poll, despite the prior post-update poll returning true; treat mergeability as unresolved until checks settle and GitHub recalculates.
- No merge or production deployment was performed.


### Session: 2026-12-17 (PR #266 CI results and branch drift review)
- Fetched this progress register from main before continuing; current pre-update blob SHA: f5f8d3263480b2c375338cd3c769a62540260f1f.
- Refreshed PR #266 metadata: open, Draft, unmerged; GitHub currently reports mergeable=true. Current PR head: 5171ad67b4f668f52b6a4ba02c2705e886ed200e.
- Refreshed compare against main: branch is 28 commits ahead and 2 behind; status diverged. The two newer main commits are documentation-only progress-register commits (78dc0750ad6abf2098de5a47b6f84ce5ae93ab8c and 7bf6006ba9ee23df135d6dc42dc51d4ca3686dd6). Compare reports only three PR code files changed relative to merge base: tests/sarathi-selftest.mjs, worker.js, wrangler.toml; no direct same-file overlap with the two docs-only main commits.
- Verified three completed successful PR workflow runs on merge commit 5171ad67b4f668f52b6a4ba02c2705e886ed200e:
  - Android APK build run 50072895052: success; debug APK build and upload steps succeeded.
  - Worker self-test run 50072895212: success; Worker conversation tests and the separate deployed live Worker health-check step succeeded. This live health step checks the currently deployed endpoint; it does not deploy or prove that PR code is live.
  - Validation run 50072895107: success; JavaScript syntax, dataset/evaluation checks, PyTorch smoke tests, one-step train/resume smoke test, tokenizer/module compilation, web-file checks, and Android manifest validation all succeeded.
- These are GitHub Actions results for the PR merge commit, not local tests run in this chat. No manual device test, fresh end-to-end login/chat/news verification, or production rate-limiter binding verification was performed.
- No branch update, code edit, merge, deployment, release, secret/configuration change, or deletion was performed in this session. Main advanced by two docs-only commits after the prior branch sync; do not silently update branch again without renewed explicit approval.
- Next: inspect the exact two docs-only commits and PR diff for any latent merge/review concerns; then request separate explicit approval if another branch sync is necessary. Keep PR #266 Draft and unmerged; PR #262 own-model prototype remains preserved.

### Session: 2026-12-17 (PR #266 static security-test coverage review)
- Refetched the progress register from main before work; pre-update blob SHA 2b24eb1e0a3ae0a4362d9d3395228b202c5b5ff7.- Reviewed PR #266 patch and current branch files read-only. The two main-only commits inspected earlier each modify only SARATHI_PROGRESS.md; the latest compare now shows PR branch 28 commits ahead and 3 behind because main has accumulated the two earlier documentation commits plus this session's progress-register commit. No PR code-file overlap with those docs commits was reported.
- Reviewed runtime tests around lines 2601-2703 of tests/sarathi-selftest.mjs: checks cover missing limiter, throwing limiter, malformed limiter response (repair path), repair pre-body/pre-token ordering, ten allowed repair attempts followed by HTTP 429, and repair invalid-token rejection before malformed JSON parsing. Login runtime tests cover missing/throwing limiter; chat tests cover authenticated request rate accounting and unauthenticated rejection. Static assertions also check all three endpoints map unavailable limiter state to HTTP 503.
- Reviewed worker.js and wrangler.toml on security/fail-closed-rate-limit. Rate limiter returns unavailable for missing binding, thrown call, or non-boolean success; login/chat/repair respond 503, exceeded limit responds 429. Preview config declares a separate preview namespace ID (9261215121501); production config declares namespace ID 726104.- Important limitation: repository configuration and mocked tests do not prove that Cloudflare production currently supplies the binding or that the production namespace is active. No Cloudflare account/production binding inspection capability was available in this session. Do not claim production security is verified.
- PR #266 remains open, Draft, unmerged; latest GitHub metadata reports mergeable=false. No code, branch, production setting, secret, deployment, release, or deletion was changed in this session. PR #262 remains preserved.
- Next: because main advanced by docs-only commits after the last sync, ask for renewed explicit permission before another branch synchronization; after sync, rerun CI. Separately, owner must verify the production Worker binding in Cloudflare dashboard before merge/deployment.


### Session: 2026-12-17 (PR #266 branch synchronization approved)
- Goal: Synchronize the fail-closed rate-limit PR branch with the latest main after explicit owner approval.
- Register fetched first from main; starting blob SHA: c63f57d2722f102b37ab1170cebf31917fc94cca.
- Main tip synchronized: cdc8d5d6190265b6d9ff1597c5458e7dd23d4a9c.
- Branch update: created merge commit 0dc68b516218dfee160c0aebfc7c124f44f96a06 with parents PR head 5171ad67b4f668f52b6a4ba02c2705e886ed200e and main tip cdc8d5d6190265b6d9ff1597c5458e7dd23d4a9c. Updated security/fail-closed-rate-limit by non-force, expected-head-checked ref update. This is a merge-based sync, not a rebase.
- Verification: GitHub compare main...security/fail-closed-rate-limit reports status ahead, 29 commits ahead and 0 behind. PR code diff remains tests/sarathi-selftest.mjs, worker.js, wrangler.toml only.
- PR #266 remains open/Draft/unmerged. No merge, production setting change, Worker deployment, release, or deletion performed.
- CI: no workflow runs were returned for the synchronized head at the immediate post-update check. Await/refresh GitHub Actions; do not claim fresh checks passed until actual runs complete.
- Production rate-limiter binding remains unverified; owner must independently confirm it in Cloudflare before merge/deployment.
- Next: refresh workflow runs for synchronized head, inspect all jobs, and update this register with exact results. PR #262 remains preserved.


### Session: 2026-12-17 (PR #266 final branch sync and fresh CI started)
- Follow-up after the approved sync: recorded the register update on main (commit 123f2f70d71db59a1edc6592f960e030409f66f9), then synchronized that docs-only update into the PR branch using a second non-force, expected-head-checked merge commit.
- Final PR branch head: 83ee7a76b1b777f8f557c5e1854e040cbaf15b17. The branch has current main as a parent; compare main...security/fail-closed-rate-limit reports 30 ahead, 0 behind. The PR's three code/test/config changed files remain tests/sarathi-selftest.mjs, worker.js, wrangler.toml.
- PR #266 remains open and Draft, unmerged. Raw GitHub PR endpoint currently reports mergeable=true, mergeable_state=unstable while required checks are running. Do not merge yet.
- Fresh PR checks were triggered on final head 83ee7a76b1b777f8f557c5e1854e040cbaf15b17: Android build run 50075043376, validation run 50075043216, worker self-test run 50075043049. At the latest check, all three were in_progress; no conclusions yet. Cloudflare preview comment for the earlier intermediate head 0dc68b5 said Building / Not deployed yet; no production deployment was made.
- No production Worker setting, secret, production deployment, merge, release, or deletion changed. Production rate-limiter binding remains independently unverified and must be checked in Cloudflare before any merge/deployment.
- PR #262 remains preserved.
- Next: poll the three fresh runs on final head, inspect all jobs and conclusions, then record results. Keep PR #266 Draft/unmerged until checks pass, production binding is verified, and separate merge approval is obtained.


### Session: 2026-12-17 (PR #266 CI completion verified)
- Fetched this register from main before continuing; starting blob SHA: 7f9e4b26479e602c75b70ab082910dfa1fa22dbf.
- Final PR branch head checked: 942f90506244e5c6af2bae03b37967a1d38f110b; PR #266 remains open, Draft, unmerged; GitHub reports mergeable=true and mergeable_state=clean.
- Compare main...security/fail-closed-rate-limit at time of check: branch 31 commits ahead, 0 behind; PR diff remains exactly tests/sarathi-selftest.mjs, worker.js, wrangler.toml.
- All four checks on final head completed successfully: Android build run 50075193108 (success; APK artifact uploaded, artifact ID 17125434997); JavaScript and Android manifest validation run 50075193063 (success; all 26 steps completed, including PyTorch model smoke tests, loopback-only local inference API, one-step train/resume smoke test, tokenizer/module compilation, web files, Android manifest); Worker self-test run 50075193166 (success; session token security tests PASS and live deployed Worker health check PASS); Cloudflare Workers preview build check (success, preview build only; not production deployment).
- Worker self-test log explicitly confirms the live endpoint https://sarathi-ai.mjmanjeet0.workers.dev/ returned service Sarathi AI Worker, status running. This checks the currently deployed live Worker health only; it does not prove PR code is deployed or prove real end-to-end login/chat/news correctness.
- No production deployment, merge, release, Cloudflare production binding edit, secret change, or deletion performed. Production SARATHI_RATE_LIMITER binding/namespace still not independently verified from Cloudflare account settings.
- Own from-scratch model is still prototype work; smoke tests prove execution/training-path sanity only, not a trained useful model or completed product.
- PR #262 preserved. Next: inspect required production binding in Cloudflare Dashboard and do manual app login/chat/news verification. Keep PR #266 Draft/unmerged until production binding is confirmed and separate merge approval is given.


### Session: 2026-12-17 (Cloudflare preview deployment clarified)
- Re-read the progress register first; current blob SHA before this entry: 79d824d8cd81cd38135d8a0bae5a44134b4cbb67.
- Rechecked PR #266 and its Cloudflare bot comment. Cloudflare explicitly reports commit 942f90506244e5c6af2bae03b37967a1d38f110b as **Deployed to a PR Preview**, with preview hostname c31a7fc9-sarathi-ai.mjmanjeet0.workers.dev. This is a preview deployment only, not the production Worker deployment.
- Cloudflare preview build check is successful. GitHub Actions Android build, worker self-test, and JavaScript/Android validation all passed on that same PR head.
- PR #266 remains open/Draft/unmerged. No production deployment, merge, release, binding change, secret change, or deletion performed.
- Main advanced to 32c9718a54d3f6d2405dad4a6309731bffefc010 from the progress-register commit; PR branch remains at 942f90506244e5c6af2bae03b37967a1d38f110b, therefore 31 ahead / 1 behind. The only known main-side commit is the documentation-only progress-register update; do not sync it automatically unless needed and approved.
- A direct external fetch of the preview URL was not available through the current web reader, so preview endpoint behavior has not been independently smoke-tested. Production rate-limit binding is still not independently verified. Manual app login/chat/news test also remains pending.
- Next: do not merge/deploy without explicit separate approval. If the owner wishes to proceed, first verify Cloudflare production binding and inspect the deployed preview endpoint/app behavior; preserve PR #262.

### Session: 2026-12-18 (register review and model-data readiness audit)
- Goal: Resume from the persistent register, verify current PR states and identify the next safe model-development blocker.
- Register fetched first from main; starting blob SHA: c10232344e03f763901811ea21e00067e2233e0a. Main tip confirmed by GitHub compare base: b6033851f6cfa37661d7d1797cad21d90e2b9781.
- PR #266 refreshed: open, Draft, unmerged; head 942f90506244e5c6af2bae03b37967a1d38f110b; GitHub metadata reports mergeable=true. Existing recorded PR-head workflows remain completed/success: worker self-test run 50075193166, Android build run 50075193108, Validate Sarathi AI run 50075193063. These are prior CI runs, not newly triggered. No push workflow run was returned for current main tip b603385... and no new live endpoint test was run.
- PR #262 refreshed: open, Draft, unmerged; head f58ade51c2a5494c447ee6083f7a425a1ab6d057; GitHub metadata reports mergeable=false. Compare main...feat/sarathi-from-scratch-model reports diverged, 213 commits ahead and 380 behind; merge base 17de97d14ec5f64abfe5f86179b73d1ca2040061. The PR changes 49 files, all under the model prototype/docs/workflow area; no branch update or merge performed.
- PR #262 recorded workflows on its head: Model Smoke Test run 49093515181 completed/success and Validate Sarathi AI run 49093515206 completed/success. These are historical automated checks; no new run was triggered.
- Model-data audit (read-only): DATA_COLLECTION_AND_EVALUATION_PLAN.md requires source-by-source rights/permission review, split separation, and human language review. data_source_ledger.template.csv is blank (header only). sample_data.txt contains only 12 short educational Hindi lines and is not a training corpus. README explicitly describes the model as an educational randomly initialized prototype and warns it is not ChatGPT-equivalent. No rights-cleared training corpus or independently reviewed evaluation set was evidenced by these files.
- Security finding: PR #266 improves fail-closed rate limiting in its isolated branch, but production binding remains independently unverified. No production deployment or Cloudflare setting change.
- Changes made: this progress register only. No application source, model source, branch, PR state, Worker settings, secrets, deployment, release, or deletion changed.
- Tests run: GitHub workflow-run metadata inspected; no new tests executed in this session. Source/data documentation inspected read-only.
- Next exact action: obtain/prepare a rights-cleared, human-reviewed small pilot corpus and separate held-out evaluation set before any real model training. Separately, owner must verify production rate-limiter configuration and manually test Android login/chat/news. Keep PR #266 and PR #262 Draft/unmerged; no merge/deployment without separate explicit approval.
- Owner approval required: branch update/rebase, merge, production deployment, release, or deletion.


### Session: 2026-12-18 (model training safety-path audit)
- Goal: Continue model work by auditing whether the training entry point enforces the project's documented data-provenance gate.
- Register fetched from main before work; starting blob SHA: 7478aa08fbfdf047f557ef863448ccae5bc748ce.
- Read-only files inspected on feat/sarathi-from-scratch-model: docs/sarathi-from-scratch/train.py, validate_corpus.py, validate_source_ledger.py, validate_qa_dataset.py, data_manifest.example.json, and README.md.
- Finding: README documents a provenance-manifest validation step before training, and validate_corpus.py checks for source/reuse/reviewer fields and an approved review state. However train.py itself accepts only --data (plus optional validation-data) and directly reads the text file; it has no manifest argument and does not invoke validate_corpus.py. Therefore the documented rights/review gate is procedural rather than enforced by the training entry point. A user can run training directly on an unreviewed file. Do not use this as a rights-cleared or release-ready training workflow.
- Finding: data_source_ledger.template.csv remains blank and sample_data.txt is only a tiny smoke-test sample; no real rights-cleared corpus or held-out human-reviewed dataset was found in the inspected artifacts.
- Safety decision: Did not modify the model branch. It is 213 commits ahead / 380 behind main and GitHub reports mergeable=false; a broad branch integration is not safe as a casual follow-up. Any code fix should be isolated and accompanied by updates to smoke-test invocations, unit tests, docs, and CI before considering integration.
- Changes made: progress register only. No model code, app code, branch refs, PR state, Worker settings, secrets, deployments, releases, or files were changed/deleted.
- Tests: no new tests executed; this was a source audit only.
- Next exact action: implement and test an enforced manifest/provenance gate for non-smoke training, while retaining an explicit clearly-labeled synthetic smoke-test mode for CI. Then run the full model test suite and fresh CI on a suitably reconciled branch. Keep PR #262 Draft/unmerged.
- Owner approval required: branch synchronization/rewrite, merge, production deployment, release, or deletion.


### Session: 2026-12-18 (training-path and branch-state follow-up)
- Goal: Continue the model-data gate audit by checking the smoke-test workflow and all direct training invocations, then refresh PR safety state.
- Register fetched first from main; starting blob SHA: 7cbeb28b01087afbdf6a76cd91198110a8c342cf.
- Additional files inspected on feat/sarathi-from-scratch-model: .github/workflows/sarathi-from-scratch.yml, test_smoke.py, train.py, validate_corpus.py, validate_source_ledger.py, README.md.
- Confirmed nuance: validate_corpus.py does enforce review_status='approved', named reviewer, and a non-placeholder permission reference when it is explicitly run. The CI smoke test runs this validator as a separate check, but its earlier tiny model training/resume invocations call train.py directly with sample_data.txt and no manifest. This is a synthetic smoke fixture, not a real corpus. More importantly, ordinary train.py also accepts arbitrary --data without requiring the validator, so the documented check is not enforced by the trainer itself.
- The model workflow only invokes test_smoke.py; the smoke suite checks validators, training/generation, resume, BPE, and data/evaluation utilities. This is useful automated engineering coverage, not real corpus review or language-quality evidence.
- Refreshed GitHub state: PR #262 remains open, Draft, unmerged; head f58ade51c2a5494c447ee6083f7a425a1ab6d057; raw REST reports mergeable=false / dirty. Compare main...feat/sarathi-from-scratch-model is diverged, 213 ahead / 382 behind, merge base 17de97d14ec5f64abfe5f86179b73d1ca2040061. Do not sync or merge casually.
- PR #266 remains open, Draft, unmerged; head 942f90506244e5c6af2bae03b37967a1d38f110b; raw REST reports mergeable=true / clean. This does not grant merge/deployment approval; production rate-limiter binding and real app login/chat/news tests remain outstanding.
- Changes made: progress register only. No model/app source, feature branch, PR state, Worker settings, secrets, deployment, release, or file deletion changed.
- Tests: no new CI or local tests run; this was source/workflow/metadata inspection only.
- Next exact action: design a backward-compatible explicit smoke-fixture mode plus mandatory provenance-manifest validation for normal training, add negative tests proving unapproved/missing manifests block training, and adjust smoke-test invocations/docs. Implement only in an isolated review branch after confirming the branch strategy; keep PR #262 Draft/unmerged.
- Owner approval required: branch synchronization/rewrite, merge, production deployment, release, or deletion.

### Session: 2026-12-18 (training-gate implementation design)
- Goal: Continue the own-model work from the latest register and turn the training-provenance audit into an actionable, testable change plan.
- Register fetched first from main; verified blob SHA: 477815a9392a9e38581cf22a7e5f1526dae6ccb6. Current main tip confirmed by compare: f7edb8937cf4865ae831a8f49229ce1503760f2e.
- Refreshed PR state:
  - PR #262 remains open, Draft, unmerged; head f58ade51c2a5494c447ee6083f7a425a1ab6d057. Compare main...feat/sarathi-from-scratch-model: diverged, 213 ahead / 383 behind; merge base 17de97d14ec5f64abfe5f86179b73d1ca2040061. Do not synchronize or merge this branch casually.
  - PR #266 remains open, Draft, unmerged; head 942f90506244e5c6af2bae03b37967a1d38f110b. Latest connector metadata reports mergeable=false; no merge/deployment authorization. Production rate-limiter binding and real app end-to-end checks remain outstanding.
- Read-only source inspection on PR #262 head:
  - train.py blob 2355aeddebcca121c39a6677f5a5979ca98c42d8
  - test_smoke.py blob 7c7019de73853cb2a112c4366fb3f0773e410f5a
  - validate_corpus.py blob 65f0334ee259e7b07fc9e754a00fed378181e1c4
  - workflow blob b76b5c057ce81fb259797874bf00fbc794dc3e4e
  - README blob d0eeed35812365632c4fff13e7986e8f5687dba1
- Confirmed implementation gap: validate_corpus.py requires seven provenance fields, approved review_status, a named reviewer, and a non-placeholder permission reference, but train.py never invokes it. test_smoke.py calls train.py directly for its synthetic fixture and resume path, so adding a mandatory gate requires an explicit fixture-only mode in both invocations.- Recommended patch design (not yet implemented):
  1. Normal training must require --manifest and run validate_corpus.py successfully before reading/training on the corpus. Resume must repeat the same validation before loading/updating a checkpoint.
  2. If --validation-data is supplied for real training, require a separate --validation-manifest and validate it too; reject a validation manifest when no validation file is supplied.
  3. Add a clearly named --smoke-test-only mode for CI. Restrict it to the repository's exact sample_data.txt fixture so it cannot silently become a general manifest bypass. Mark smoke-only status in checkpoint metadata/output.
  4. Add negative smoke tests proving normal training fails when the manifest is missing, pending, malformed, or lacks a valid permission reference; retain positive train/resume smoke coverage through the explicit fixture mode.
  5. Update README commands and workflow documentation; do not describe validator success as independent legal verification.
- Safety/branch decision: no source files, feature branches, PRs, app/Worker code, settings, secrets, deployments, releases, or files were modified/deleted. PR #262 is too far behind main for casual edits; next implementation should be isolated from its exact reviewed head on a new branch, with fresh tests/CI, and should not rewrite or merge PR #262.
- Tests: none run in this session; inspection and implementation design only.
- Next exact action: create a separate review branch based on PR #262 head, implement the enforced training gate and negative tests there, then open/inspect a Draft review PR only if needed to trigger CI. Keep PR #262 and #266 unchanged and Draft/unmerged.
- Owner approval required: merge, production deployment, release, deletion, or any branch rewrite/synchronization of existing PR branches.

### Session: 2026-12-18 (isolated training-gate branch created)
- Created branch fix/enforce-training-provenance-gate from the exact reviewed PR #262 head f58ade51c2a5494c447ee6083f7a425a1ab6d057. This preserves PR #262 unchanged and avoids synchronizing its 383-commit divergence with main.
- No files have been edited on the new branch yet. No tests run. No PR opened, no merge/deployment, and no production or app settings changed.
- Next: implement mandatory training/validation manifests, an explicitly restricted sample-fixture smoke mode, negative tests, and documentation updates on this isolated branch; run the full smoke suite before opening any review PR.


### Session: 2026-12-18 (training provenance gate implementation)
- Read the register first from main; the previous verified blob was 2843f8ad21df7f09854721789634ce984bce32b3.
- Implemented on isolated branch `fix/enforce-training-provenance-gate`, created from the exact PR #262 head. Existing PR #262 and its branch were not modified or synchronized.
- Changed only three model prototype files:
  - `docs/sarathi-from-scratch/train.py`: normal training requires `--manifest`; training and optional validation corpora are checked through `validate_corpus.py` before model training; validation data requires a separate `--validation-manifest`; smoke-only bypass accepts only the exact repository `sample_data.txt`; checkpoints record manifest hashes and smoke-only status; resume rejects a changed training corpus and mixing smoke/normal checkpoints.
  - `docs/sarathi-from-scratch/test_smoke.py`: added rejection cases for missing, pending, malformed and placeholder-permission manifests; missing validation manifest; non-fixture smoke bypass; plus positive synthetic-fixture smoke/resume and approved-manifest plumbing test. The positive manifest is explicitly labelled a CI synthetic fixture, not a human rights review.
  - `docs/sarathi-from-scratch/README.md`: updated normal training, validation, resume and smoke-test commands and documented the enforced gate.
- Opened Draft PR #267: https://github.com/mjmanjumanjeet0-svg/sarathi-ai/pull/267. Its base is `feat/sarathi-from-scratch-model`, head is the isolated branch; compare reports it ahead 6 commits and 0 behind at the last compare before the final test-label commit. PR remains Draft and unmerged. Latest PR head after the final label commit: d820a9b589bc9e209dcf52f51a66c44fc16cf5be. No merge or deployment.
- Verification limitations: GitHub reports PR #267 mergeable=true before the final test-label commit; latest commit's CI workflow runs and commit statuses were empty (no checks reported). Local clone/test execution was unavailable because this environment could not resolve github.com. Therefore tests are added but NOT RUN / NOT PASSED. Do not report this implementation as verified until CI or a local full smoke test actually runs.
- No changes to main app, Worker, Android app, production settings, secrets, active deployments, or project deletion. No files deleted.
- Next exact action: refresh PR #267 head and status, get CI to run or execute the complete smoke test in a network-enabled/local environment, fix any failures, and verify the final PR diff. Keep #267 Draft/unmerged until test results and review are complete. PR #262 and #266 remain separate and unmerged.


### Session: 2026-12-18 (training gate CI started)
- Follow-up to the implementation entry above. Draft PR #267 is still open, Draft, unmerged; base `feat/sarathi-from-scratch-model`, latest head `d820a9b589bc9e209dcf52f51a66c44fc16cf5be`; GitHub currently reports mergeable=true.
- GitHub Actions run 50311059508 (`Sarathi From-Scratch Model Smoke Test`, run #384) was triggered for PR #267. At last check it was `in_progress`; job setup/checkout passed, Python setup was running, and training/test steps had not started yet. No PASS claim.
- The commit's combined status endpoint had no status entries at last check. Continue polling run 50311059508 and inspect its job/logs after completion. If it fails, patch and rerun; if it passes, still review the complete diff and limitations before any merge decision.


### Session: 2026-12-18 (training gate CI failure and BPE smoke-test correction)
- Re-read this register from main before work; starting blob SHA: 68a4da5ffd0d0bd2b4fe879f6f0f2f8d523b57a1.
- PR #267 CI run 50311059508 / job 155189143790 completed with failure. Setup, checkout, Python 3.11, and CPU PyTorch installation succeeded. The failure occurred in test_smoke.py at the BPE training invocation (around line 397): it still called train.py without the new required --manifest or restricted --smoke-test-only flag, and passed a validation file without a validation manifest. The trainer correctly exited non-zero; this exposed a stale test invocation, not evidence that the provenance gate itself failed.
- Corrected only docs/sarathi-from-scratch/test_smoke.py on isolated branch fix/enforce-training-provenance-gate: the BPE smoke test now uses the exact repository sample_data.txt with --smoke-test-only and leaves held-out evaluation to the subsequent evaluate.py step. No production or main application code changed.
- New head commit: 98dd7a472c16d1e20b463963a09d342d002a91cc. PR #267 remains open, Draft, unmerged; latest metadata reports mergeable=false. No new pull_request workflow run was returned yet for this head, so the correction is NOT TESTED / NOT VERIFIED.
- Cloudflare bot reported a preview deployment for the earlier PR head d820a9b; preview only, not production. No production Worker deployment or configuration change was made.
- No changes to main app, Worker, Android app, PR #262, PR #266, secrets, release, or production settings. No files or branches deleted; no merge performed.
- Next exact action: wait for or inspect CI on head 98dd7a472c16d1e20b463963a09d342d002a91cc; if no run is triggered, inspect PR checks/Actions event state and request a safe CI rerun only if available. If it fails, inspect the exact log and patch the isolated branch. Keep PR #267 Draft/unmerged; synthetic CI success will not establish real corpus rights or model quality.


### Session: 2026-12-18 (BPE resume smoke-test correction)
- Re-read this register from main; starting blob SHA: 87ff5b952acb32917638391675c5ea7881b3b062.
- Polled PR #267 run #385 / ID 50325486661. It completed FAILURE. Setup, checkout, Python 3.11 and CPU PyTorch installation succeeded; test_smoke.py progressed through the BPE train, checkpoint metadata, generation and held-out evaluation sections, then failed at the BPE resume invocation (test_smoke.py around line 435).
- Root cause from job logs: the BPE resume subprocess still omitted the newly required `--smoke-test-only` flag. It also supplied a validation file although the checkpoint was created without validation data, so the resume command did not reproduce the original fixture-only training configuration. The mismatched-tokenizer negative resume case also needed fixture mode to reach the intended tokenizer mismatch check.
- Patched only docs/sarathi-from-scratch/test_smoke.py on isolated branch fix/enforce-training-provenance-gate: BPE resume now uses the exact sample_data.txt fixture with --smoke-test-only and no validation-data argument; mismatched-tokenizer resume also explicitly uses fixture-only mode. No trainer, app, Worker, Android, production, or main-branch code changed.
- New head commit: 4de8735784c149e68a0adb0c245f8b181bc64028. PR #267 remains Draft/open/unmerged. Latest PR metadata reports mergeable=false; no new pull_request workflow run was returned immediately for this commit. The latest correction is NOT TESTED / NOT VERIFIED.
- Previous fix for BPE initial training (commit 98dd7a4) did progress through training, checkpoint, generation and evaluation in run #385, but complete suite still failed on resume. No full PASS claim.
- Next exact action: inspect check suites/statuses for head 4de8735784c149e68a0adb0c245f8b181bc64028 and poll for a new CI run; if no run is created, use an available safe rerun mechanism only after confirming the workflow event and target SHA. If CI runs, inspect full logs and patch only the isolated test branch. Keep PR #267 Draft/unmerged; do not merge or deploy. No files deleted, no existing branches synchronized.


### Session: 2026-12-18 (CI rerun started for BPE resume fix)
- After the prior entry, GitHub Actions automatically created a new run for corrected head 4de8735784c149e68a0adb0c245f8b181bc64028: run #386, ID 50335959710, job 155275687220.
- At last poll: run/job in_progress; Set up job and Checkout succeeded; Python setup in progress; PyTorch install and smoke suite pending. No pass/fail conclusion yet.
- Cloudflare Workers build check for this head is also in_progress (check run 155275742630). This is a PR preview build only; it does not authorize or indicate a production deployment.
- PR #267 remains open, Draft, unmerged; head 4de8735784c149e68a0adb0c245f8b181bc64028. Latest PR metadata reports mergeable=true.
- Register re-read before this update; starting blob SHA: 37019eab4be2ff90988e1df47db2085169551173. Await run #386 and inspect logs before claiming the BPE resume correction works.


### Session: 2026-12-18 (training provenance gate CI passed)
- Re-read the register from main before continuing; starting blob SHA: d053b3512cac8651129f0bfaa69ad54ae470cdae.
- Refreshed PR #267: open, Draft, unmerged; base `feat/sarathi-from-scratch-model`, head `4de8735784c149e68a0adb0c245f8b181bc64028`; GitHub reports mergeable=true. PR #262 remains a separate prerequisite/base branch and is still Draft/unmerged.
- CI run #386 (ID 50335959710), job 155275687220, completed with conclusion SUCCESS on the PR merge ref `32b7590f423dab9b7e62005baaea6b85c74a1319`, which merges head 4de8735 into base f58ade5. All five job steps passed, including CPU PyTorch installation and `python docs/sarathi-from-scratch/test_smoke.py`; log ends `Sarathi from-scratch smoke test passed.` This verifies the synthetic automated suite only. It does not establish rights for any real corpus, language quality, or useful model capability. PyTorch emitted a non-fatal warning that NumPy was not installed.
- Cloudflare bot comment confirms a Worker PR preview deployment for commit 4de8735 at `https://d125c83e-sarathi-ai.mjmanjumanjeet0.workers.dev`. This is an isolated preview, not the production Worker deployment. No production deployment was made.
- Reviewed PR metadata and diff summary: only `train.py`, `test_smoke.py`, and the model README are changed. The training entry point now requires provenance manifests for normal training, requires a separate validation manifest when validation data is supplied, restricts manifest bypass to the repository fixture, records manifest hashes, and checks corpus fingerprint/smoke-mode consistency on resume. Synthetic test manifest is explicitly labelled as CI-only and not a human review.
- Changes made in this session: progress register only. No application source, model branch, PR state, Worker settings, secrets, production deployment, release, or deletion changed.
- Tests: existing GitHub Actions run #386 inspected; SUCCESS. No real-corpus training, independent model evaluation, live production login/chat/news test, or Android device test was run.
- Next exact action: continue reviewing the training gate's edge cases and prepare a rights-cleared pilot corpus plus a separate human-reviewed held-out evaluation set. Keep PR #267 Draft/unmerged pending review; PR #262 and #266 also remain unmerged. No merge/deployment without explicit owner approval.
- Owner approval required: merge, production deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-18 (resume provenance continuity hardening)
- Re-read this register from main before work; starting blob SHA: 7c29c8c0661899e3b7a6e3b2987e27c2b0cf7f7b.
- Reviewed the latest Draft PR #267 (fix/enforce-training-provenance-gate) after its prior CI run #386 passed. PR remains open, Draft, unmerged; base is feat/sarathi-from-scratch-model; current head is ab22370add3df8bb01650c1bb155afa2335acb24; GitHub reports mergeable=true / clean.
- Found a reproducibility gap in normal training resume: the trainer checked the training corpus hash, but did not require the training manifest, validation corpus, and validation manifest to match the checkpoint. A changed approval/source declaration or changed held-out validation input could therefore be substituted during resume without being detected.
- Implemented on the same isolated PR #267 branch:
  - train.py: normal resume now checks SHA-256 fingerprints for the training manifest, validation corpus, and validation manifest in addition to the existing training-corpus and smoke-mode checks. Any mismatch stops resume before further training.
  - test_smoke.py: added three negative resume tests for changed training manifest, changed validation corpus, and changed validation manifest.
  - README.md: documents that normal resume must use the exact approved training and validation inputs recorded by the checkpoint.
- Commits created on the isolated branch: 01886226d513285f5893cf6b19dae193410d6cf3 (trainer guard), 602963ddc72d556e574999d72d54f020015afdb1 (negative tests), ab22370add3df8bb01650c1bb155afa2335acb24 (documentation).
- Re-fetched all three changed files from the branch and verified the guard, all three tests, and README wording are present. GitHub Actions check run 155285916013 / run 50338913140 was queued at the last check; the new tests are NOT YET VERIFIED. Do not claim this hardening passes until that run completes and logs are inspected.
- No local test run was available in this session. No main application, Worker, Android, production settings, secrets, deployment, release, PR merge, branch synchronization, or deletion was performed.
- Next exact action: poll check run 155285916013 / workflow run 50338913140, inspect full smoke-test log, fix any failure only on this isolated branch, then review the complete PR diff. Keep PR #267 Draft/unmerged. Real rights-cleared data, model quality evaluation, production login/chat/news, and Android device checks remain outstanding.
- Owner approval required: merge, production deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-18 (resume provenance hardening CI verified)
- Re-read the register from main before work; starting blob SHA: f903da9830fe0061ef75317eef113fbd7b367b41.
- Polled GitHub Actions run #389 (ID 50338913140), job 155285916013, for PR #267 head ab22370add3df8bb01650c1bb155afa2335acb24. Run completed SUCCESS; all job steps passed, including Python 3.11 setup, CPU PyTorch installation, and the complete docs/sarathi-from-scratch/test_smoke.py suite. The log ends: "Sarathi from-scratch smoke test passed." PyTorch emitted a non-fatal warning that NumPy is not installed. This is synthetic CI smoke coverage only, not real-corpus training, data-rights verification, or model-quality evidence.
- Refreshed PR #267: open, Draft, unmerged; base feat/sarathi-from-scratch-model at f58ade51c2a5494c447ee6083f7a425a1ab6d057; head ab22370add3df8bb01650c1bb155afa2335acb24; GitHub reports mergeable=true / clean. The PR remains dependent on PR #262 and is not a mainline merge candidate by itself.
- Reviewed current train.py, test_smoke.py, and README on the isolated branch. Confirmed normal training checks training and optional validation manifests before training; resume compares training corpus, training manifest, validation corpus, and validation manifest fingerprints; smoke bypass is restricted to the exact repository sample_data.txt training fixture. Existing smoke tests intentionally use a separate temporary validation file only for the fixture-only CI path. No additional code change was made during this review.
- Changes made this session: register only. No app, Worker, Android, production settings, secrets, deployment, release, merge, branch synchronization, or deletion changed.
- Next exact action: prepare a rights-cleared, small pilot training corpus with a separately rights-cleared validation corpus and human-reviewed held-out QA set; verify permissions manually before any real training. Then run a controlled tiny training/evaluation and record results. Do not treat synthetic CI fixtures as training data or proof of model capability.
- Outstanding: PR #267, PR #262, and PR #266 remain Draft/unmerged; real data rights and model quality are not verified; live production login/chat/news and Android device checks remain outstanding.
- Owner approval required: merge, production deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-19 (PR #267 validation split audit)
- Re-read the register from main before work; starting blob SHA: 34537dcd308ba55881dc6310219f385a1a1951d3.
- Re-fetched PR #267 metadata and full changed-file list/patch. PR remains open, Draft, unmerged; changed files are limited to docs/sarathi-from-scratch/README.md, test_smoke.py, and train.py; GitHub reports mergeable=true.
- Audited the training gate, corpus validator, smoke tests, and PR patch. Confirmed the normal training path requires approved manifests and the resume path pins corpus/manifest fingerprints. Confirmed CI uses synthetic project-authored fixture declarations and does not prove human review or actual third-party permission.
- Found a further held-out-data integrity gap: train.py currently accepts a validation file whose bytes are identical to the training corpus, and the positive smoke test currently reuses the same synthetic manifest for both train and validation. This could make validation loss misleading by evaluating on training data. The current validator reports line/token diagnostics but does not enforce train/validation non-identity. This is an audit finding, not a code fix; no code was changed this session.
- Next action: on the isolated PR #267 branch, add fail-closed checks rejecting validation data with the same resolved path or SHA-256 as training data; update positive fixtures to use a distinct validation manifest; add negative tests for same-path and byte-identical validation inputs; update README; then rerun full CI. Keep PR Draft/unmerged.
- No production app, Worker, Android, secrets, deployment, release, merge, branch sync, or deletion changed.
- Outstanding: real rights-cleared corpus, genuinely held-out QA set, model-quality evaluation, production login/chat/news tests, and Android device checks.
- Owner approval required for merge, deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-19 (held-out validation enforcement implemented)
- Re-read register from main before work; starting blob SHA 6e39acf91ab383674366c803a5353d9b0f42a574.
- On isolated branch fix/enforce-training-provenance-gate, updated docs/sarathi-from-scratch/train.py to reject validation data when it resolves to the same file path as training data or has the same SHA-256 bytes.
- Updated test_smoke.py with negative tests for same-path and byte-identical validation data. Updated the positive normal-training fixture to use a distinct validation manifest rather than reusing the training manifest.
- Updated README to document the held-out validation integrity requirement.
- Commits: train.py 5c9ba808699a6f2aae84a245fb0aeb9811ffc8b0; test_smoke.py effa810bc77328a13221e05117dec4a1a51f785a; README b2c700b01a17d91a78434aba65352c1456400157 (current branch head).
- Re-fetched GitHub PR #267 via REST: open, Draft, unmerged, mergeable=true/clean. CI status endpoint returned no status entries and Actions query for this exact head returned total_count=0; therefore the new tests have NOT run yet and are not declared passing.
- No mainline code, app, Worker, Android, secrets, production settings, deployment, release, merge, branch synchronization, or deletion changed. Main project remains untouched.
- Next action: ensure CI workflow triggers for head b2c700b01a17d91a78434aba65352c1456400157; if no workflow is configured to trigger on this branch/PR base, inspect workflow configuration and use an authorized non-production rerun mechanism. Review logs before claiming pass/fail.
- Remaining: real rights-cleared training/validation corpora and held-out QA set; manual permission verification; model-quality evaluation; production login/chat/news and Android device tests.
- Owner approval required for merge, deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-19 (validation gate tests tightened; CI queued)
- Re-read main register before work; starting blob SHA 998401372dcf2d22c97054566613f482c758f716.
- Reviewed PR #267 and its workflow. The from-scratch smoke workflow is configured for pull_request events and runs only the isolated Python smoke suite (not a production deploy).
- Run #390 (ID 50433317685) started on earlier head b2c700b01a17d91a78434aba65352c1456400157; at last check it was still running the smoke-test step. It does not include the later test correction.
- Found and corrected two resume-negative-test arguments that accidentally supplied the training manifest as the validation manifest. Commit: 53c7123c5a26504e5c3d712c40e8c92b0fca7953.
- Extended the gate further: validation provenance manifest must be a separate resolved file and must not be byte-identical to the training manifest. Added negative tests for same manifest path and byte-identical copies; updated README. Commits: train.py fc6632218d4daace22d23623224a69c8a186399b; test_smoke.py 84bd25b850358ac7e1e8baa20a594ef3777ca59c; README 9ad2b6ed4ee920d20aa45b85b825724c1bfd7d91 (current PR head).
- Run #391 (ID 50433443903) is running on intermediate head 53c7123c5a26504e5c3d712c40e8c92b0fca7953; run #392 (ID 50433486296) is queued for latest head 9ad2b6ed4ee920d20aa45b85b825724c1bfd7d91. No result yet for latest code; do not call it passing until #392 logs complete successfully.
- PR #267 remains open, Draft, unmerged, mergeable=true at last check. No mainline app/Worker/Android/production settings/secrets/deployment/release/merge/branch synchronization/deletion changed.
- Next action: inspect run #392 jobs/logs through completion; diagnose any failure and rerun latest head. Keep Draft/unmerged.
- Remaining: rights-cleared real training and validation corpora, human-reviewed held-out QA, permission review, model-quality evaluation, production login/chat/news and Android device tests.
- Owner approval required for merge, deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-19 (latest held-out validation gate CI passed)
- Re-read register from main before work; starting blob SHA 3815d3d3839cac60d93744fc20578cca0cb64136.
- Latest PR #267 head: 9ad2b6ed4ee920d20aa45b85b825724c1bfd7d91. Run #392 (ID 50433486296) completed SUCCESS on this exact SHA. Inspected job steps and full job log: Python 3.11 setup, CPU PyTorch install, full docs/sarathi-from-scratch/test_smoke.py run; log includes “Sarathi from-scratch smoke test passed.” Non-fatal warning: NumPy is absent from CI environment. This is synthetic smoke/validator coverage only, not real corpus training or model-quality evidence.
- Run #391 (ID 50433443903) also completed SUCCESS on intermediate head 53c7123c5a26504e5c3d712c40e8c92b0fca7953. Run #390 succeeded on earlier head but is superseded.
- Re-reviewed train.py held-out checks and test_smoke.py resume rejection cases. Validation data must be separate and non-byte-identical; validation manifest must also be separate and non-byte-identical. Resume-negative tests now use the correct validation manifest.
- Additional audit: audit_dataset_splits.py only detects exact SHA-256/source-ID/source-location overlaps; it explicitly does not detect near-duplicates or independently verify source truth/rights. validate_qa_dataset.py only detects verbatim question/reference-answer leakage into training text; it does not detect paraphrase/near-duplicate leakage. This is a documented limitation, not evidence that real datasets are clean. No QA corpus exists in the repository for real leakage testing.
- PR #267 remains open Draft, unmerged; latest PR head is above, mergeable=true at last check. No mainline app, Worker, Android, production settings, secrets, deployment, release, merge, branch synchronization, or deletion changed.
- Next recommended work: define conservative near-duplicate leakage checks for held-out QA (with false-positive safeguards and synthetic tests) before adding any real evaluation corpus. Continue to keep evaluation data out of training. Do not claim real-model quality until rights-cleared corpora and human-reviewed held-out QA exist.
- Owner approval required for merge, deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-19 (conservative QA near-verbatim leakage checks added)
- Re-read main register before work; starting blob SHA 06a573d39451a2d38eaeecb18f7a31d55866f5e1. PR #267 was re-fetched: open, Draft, unmerged, mergeable=true; base/head remain isolated from main.
- Added conservative Unicode-aware 8-token contiguous phrase-overlap detection to docs/sarathi-from-scratch/validate_qa_dataset.py. It checks both questions and reference answers against training text when --training-data is supplied, preserving the existing exact-substring check. Unicode categories L/M/N are retained so Devanagari combining marks/matras are not discarded.
- Added smoke cases in test_smoke.py for: a prefixed English phrase copied from training; Hindi/Devanagari phrase overlap; reference-answer overlap; and an unrelated question to guard against common-word false positives. Updated README with the exact threshold and explicit limitation: this is not semantic paraphrase detection and a clean result does not prove a dataset leakage-free.
- Commits: validator f91da3301a3559482ec68efc9424c9040801e412; smoke tests initially a081d8d862b2933fd9c0ae6ef57ae88e70f917a0, then additional Hindi and answer-side cases 426779f3aa6d69c806f4cc3fe2e76a8cfa8c924a (current branch head); README daf587386e9ad344a3e209faed597897154c0c12.
- CI run #393 (ID 50433854399) started on intermediate head daf587386e9ad344a3e209faed597897154c0c12; at last check it was in progress. CI run #394 (ID 50433885817) is queued for the latest head 426779f3aa6d69c806f4cc3fe2e76a8cfa8c924a. Neither is yet a verified result for the latest code. Await #394 and inspect its full log before declaring success.
- No mainline code, app, Worker, Android, secrets, production settings, deployment, release, merge, branch synchronization, or deletion changed. PR #267 remains Draft/unmerged.
- Scope limitation: contiguous 8-token overlap is a conservative near-verbatim heuristic. It can miss paraphrase/semantic leakage and may flag common long phrases; manual review remains required. No real QA corpus or rights-cleared training set exists in the repo for empirical leakage/quality assessment.
- Next: inspect run #394 full job log; fix any test or heuristic issue on the isolated PR branch. Keep PR Draft/unmerged. Continue to require rights-cleared corpus and human-reviewed held-out QA before real model-quality claims.
- Owner approval required for merge, deployment, release, deletion, or branch synchronization/rewrite.

### Session: 2026-12-19 (additional QA false-positive guard; latest CI pending)
- Re-read main register before continuing; starting blob SHA f8b552bf268e74431320b04cec0eecac14014217.
- Rechecked PR #267 and the QA leakage validator. Run #394 (ID 50433885817) for head 426779f3aa6d69c806f4cc3fe2e76a8cfa8c924a was still in progress; Python setup completed and CPU PyTorch installation was in progress. Run #393 on the prior intermediate head was also still in progress at last check. No final result was available, so no PASS claim is made.
- Added one more false-positive safeguard test on isolated PR branch: a question sharing a phrase shorter than the configured 8-token threshold must not be flagged. Latest PR branch head is now 4e75b24582311ce665083ee6b95f92c41a8e09ba. A new CI run for this latest head should be awaited and its complete log inspected.
- Existing synthetic checks cover English near-verbatim question overlap, Hindi/Devanagari overlap, reference-answer overlap, unrelated text, and now short shared phrase exclusion. This remains lexical overlap only, not semantic paraphrase detection; no real QA dataset exists in the repository.
- PR #267 remains open Draft and unmerged. No mainline app/Worker/Android, production config, secrets, deployment, release, merge, branch sync/rewrite, or deletion changed.
- Next: inspect latest-head CI run and full job log; fix only if a test fails. Keep PR Draft/unmerged; require owner approval for merge/deployment/release/deletion/sync.

### Session update: 2026-12-19 (latest QA test commit and CI queue status)
- Re-fetched main register before this update; starting blob SHA 60af741222435f97f3de8dafbcd93dc7f59ef42d.
- Latest QA smoke-test commit on PR #267 branch: 4e75b24582311ce665083ee6b95f92c41a8e09ba. Added a negative case confirming a shared phrase shorter than 8 tokens is not flagged.
- Latest-head CI run #395 (ID 50433960217) is in progress; run #394 (ID 50433885817) and #393 (ID 50433854399) also remained in progress at last poll. No run has yet provided a verified completed result for the newest head. Do not call this PASS; inspect completed run #395 and its full job log next.
- PR #267 remains Draft/open/unmerged, latest head 4e75b24582311ce665083ee6b95f92c41a8e09ba. No merge, deployment, production modification, deletion, or branch sync performed.


### Session: 2026-12-19 (latest CI and PR state recheck)
- Re-read this register from main before work; starting blob SHA: ac70eae62876e7cc1ade3df3f5dc32357fea32b8.
- Refreshed PR #267: open, Draft, unmerged, mergeable=true; latest head remains 4e75b24582311ce665083ee6b95f92c41a8e09ba. PR remains based on feat/sarathi-from-scratch-model and isolated from main.
- Polled latest-head GitHub Actions run #395 (ID 50433960217) multiple times. Job 155613958949 remains in_progress; setup, checkout, Python setup, and CPU PyTorch installation completed successfully; the full training/generation smoke-test step is still running. Attempt to fetch its logs returned 404 BlobNotFound while the job is active, so no final test result can be verified. Do not call this PASS or FAIL yet.
- Cloudflare PR preview comment for the same head reports build in progress and “Not deployed yet”; this is not a production deployment.
- Changes made: this register update only. No model/app source, mainline code, Worker production settings, secrets, deployment, release, merge, branch synchronization, or deletion changed.
- Next exact action: poll run #395 until it completes, then inspect the complete job log. If it fails, diagnose and fix only on the isolated PR #267 branch; if it succeeds, record only synthetic CI coverage and its limits. Keep PR #267 Draft/unmerged.
- Owner approval required: merge, production deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (latest QA smoke failure diagnosed and corrected)
- Re-read this register from main before work; starting blob SHA: 43aa3052218baf4085d7f38b93fd4a884b425291.
- Latest-head run #395 (ID 50433960217) completed FAILURE. Full job log was inspected. Python/PyTorch setup succeeded; the smoke suite stopped at test_smoke.py line 709 with AssertionError: "QA validator did not detect a Devanagari training phrase."
- Root cause found in test_smoke.py: the Hindi near-verbatim QA fixture and reference-answer leakage fixture wrote a literal backslash-n suffix ("\\\\n") rather than an actual newline ("\\n"). This made the JSONL test input malformed, so the intended leakage assertion could not be reached as designed.
- Corrected both JSONL fixture writes on isolated PR #267 branch fix/enforce-training-provenance-gate. Commit: cd27873e23a9f6492a5bc3e728e146e5ea860166. Re-fetched test_smoke.py from that branch and verified both records now append actual newline characters.
- Refreshed PR #267: still open, Draft, unmerged; latest head cd27873e23a9f6492a5bc3e728e146e5ea860166. Latest CI run #396 (ID 50434188287) is queued for this exact commit. It has not run to completion; no PASS claim is made.
- No mainline app/model code, Worker production settings, secrets, deployment, release, merge, branch synchronization, or deletion changed. Only test_smoke.py on the isolated PR branch was corrected.
- Next exact action: poll run #396 to completion and inspect its full job log. If it fails, continue diagnosing only on the isolated PR branch. Keep PR #267 Draft/unmerged.
- Owner approval required: merge, production deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (resume latest PR #267 CI check)
- Re-read this register from main before project work; starting blob SHA 93d2eaf31f874da6360ce7777e750b96e912420e.
- Refreshed PR #267 metadata: open, Draft, unmerged, mergeable=true; base feat/sarathi-from-scratch-model at f58ade51c2a5494c447ee6083f7a425a1ab6d057; latest head cd27873e23a9f6492a5bc3e728e146e5ea860166; 4 changed files, 25 commits. PR remains isolated and dependent on PR #262.
- Polled latest-head workflow run #396 (ID 50434188287), job 155614692539. At the latest poll, job remains in_progress; setup, checkout, Python setup, and CPU PyTorch installation completed successfully; training/generation smoke-test step remains in progress. No completed result or final log is available, so this run is NOT VERIFIED and must not be called PASS or FAIL.
- The preceding run #395 on the earlier head 4e75b24582311ce665083ee6b95f92c41a8e09ba failed; its Devanagari JSONL fixture newline issue was corrected in commit cd27873e23a9f6492a5bc3e728e146e5ea860166. Latest CI must still prove the correction.
- No source code changed in this session. No mainline app/model code, Worker, Android, secrets, production settings, deployment, release, merge, branch synchronization, or deletion changed.
- Next exact action: poll run #396 until completion and inspect the full job log. If it fails, diagnose only on the isolated PR #267 branch; if successful, record synthetic CI coverage only. Keep PR #267 Draft/unmerged.
- Owner approval required: merge, production deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (PR #267 latest smoke CI verified)
- Re-read the mainline progress log and dataset candidate register before continuing. Active repository remains `mjmanjumanjeet0-svg/sarathi-ai`; default branch is `main`. No alternate/older project was selected.
- PR #267 latest head `cd27873e23a9f6492a5bc3e728e146e5ea860166` was rechecked. Workflow run #396 (ID `50434188287`) completed SUCCESS on this exact head. Inspected job metadata and complete job log: Python 3.11 setup and CPU PyTorch install succeeded; `python docs/sarathi-from-scratch/test_smoke.py` completed with “Sarathi from-scratch smoke test passed.”
- The successful run verifies only the repository's synthetic smoke/validator and tiny training-generation path, including the corrected Hindi JSONL fixture. It is not evidence of a rights-cleared corpus, real Hindi/English model training, held-out real-world QA quality, or production readiness. Non-fatal CI warning: NumPy is absent; PyTorch emitted a warning that NumPy could not initialize.
- PR #267 remains open, Draft, unmerged; base `feat/sarathi-from-scratch-model`, head `fix/enforce-training-provenance-gate`. Keep it isolated and Draft. Do not merge PR #267 or its dependency PR #262 without explicit owner approval.
- Main branch head at this checkpoint: `9df75de174f078020bd5d0f623ee66524d973b0d`. No app, Worker, Android, production settings, secrets, deployment, release, merge, branch synchronization/rewrite, or deletion changed.
- Dataset decision unchanged: no real corpus is approved. IndicCorpV2 remains paperwork/provenance feasibility research only; Sangraha requires component-level rights and attribution review; HPLT packaging CC0 does not clear underlying extracted text. Do not bulk-download or train on these candidates.
- Next work: review the exact provenance/rights manifest schemas and validation gaps on the isolated PR branch; add synthetic tests only where a concrete fail-open gap is demonstrated. In parallel, prepare a human-review checklist for one small, traceable IndicCorpV2 sample; no actual ingestion/training until source-level rights, privacy, fluent-language review, and document-disjoint split checks are completed.
- Owner approval remains required for merge, production deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (Run #397 failure diagnosed; recorder test repaired)
- Re-read the mainline register before resuming. Active repository remains `mjmanjumanjeet0-svg/sarathi-ai`; no alternate project selected.
- PR #267 remains open, Draft, unmerged. Its latest tested head `b0d8cdcff3d49cfaf9648fa9a62608de3842b088` produced workflow Run #397 (ID `50434499138`) FAILURE. Full job log inspected: environment setup and CPU PyTorch install succeeded; smoke workflow stopped when `test_smoke.py` invoked `test_record_source.py`.
- Root cause confirmed by reading the exact test file: the previous edit inserted the new empty-notes test by replacing the duplicate-content test's `try:` block, leaving an orphaned `except`/misplaced control flow. The recorder implementation itself normalizes empty notes correctly; the test file structure was broken.
- Rebuilt `docs/sarathi-from-scratch/test_record_source.py` cleanly on the isolated PR branch. Restored explicit duplicate-content rejection coverage, retained pending-review safety, added empty-notes normalization coverage, and retained rejection of automatic approval. New commit: `5b12964e50fdce669cfead4262d271749be69b34`.
- New CI run for commit `5b12964e50fdce669cfead4262d271749be69b34` must complete before claiming the fix passes. The preceding Run #396 success remains limited to its earlier head and synthetic smoke coverage.
- No mainline app/Worker/Android code, production settings, secrets, deployments, releases, merges, deletions, or branch synchronization/rewrites changed. Only the isolated PR #267 test file changed in this repair.
- Next: inspect latest-head CI run and full logs. If green, proceed to audit the source-ledger validator for fail-open cases; keep PR #267 Draft/unmerged pending owner approval.
- Owner approval required for merge, production deployment, release, deletion, or branch synchronization/rewrite.

- Follow-up checkpoint: CI Run #398 (ID `50434673872`) is now running on repaired head `5b12964e50fdce669cfead4262d271749be69b34`. At the latest poll, checkout succeeded and Python setup was in progress; CPU PyTorch install and the test step had not yet started. Status remains IN PROGRESS, not PASS.
- Additional review: `validate_source_ledger.py` requires every field to be populated, only accepts `review_status=approved` for ingestion, rejects duplicate source IDs/hashes, validates SHA-256 format and real ISO dates, and explicitly documents that it cannot prove legal rights or source authenticity. Existing unit tests cover empty-ledger gating, duplicate hashes, pending-review rejection, invalid/impossible dates, truncated rows, and blank notes. No new validator code changed in this review.


### Session: 2026-12-19 (source recorder input validation hardened; latest CI queued)
- Re-read main register and PR #267 before continuing. Active repo remains `mjmanjumanjeet0-svg/sarathi-ai`; PR #267 is open, Draft, unmerged; latest head `9754e7cd11864338f8c87b495945db8713b056c5`.
- Checked Run #398 (ID `50434673872`) on `5b12964e50fdce669cfead4262d271749be69b34`: at last poll CPU PyTorch installation succeeded and the end-to-end smoke test was still in progress. No final conclusion is available; do not call it PASS.
- Reviewed source recorder and found a robustness gap: missing metadata keys could raise an unhelpful `KeyError`, and blank required metadata could be written before the downstream validator caught it. Added explicit required-field and non-empty-text validation before file hashing/ledger writes; added synthetic tests for missing and blank metadata. Commits: `f441c7200b204a3bcf2d4a8c2b64b0948d2c5510`, `92401d568fe2aa7532ccf3839d29e1adf9c4385c`, and follow-up `9754e7cd11864338f8c87b495945db8713b056c5` to preserve optional `accessed_on` (the CLI intentionally defaults it to today's date).
- Confirmed latest-head PR workflow Run #400 (ID `50434784475`) is queued for exact latest commit `9754e7cd11864338f8c87b495945db8713b056c5`. Run #399 is for earlier commit `f441c7200b204a3bcf2d4a8c2b64b0948d2c5510` and cannot validate the latest follow-up change.
- No real corpus downloaded or approved; no training on third-party data. No main app, Worker, Android, production settings, secrets, deployment, release, merge, deletion, or branch rewrite changed. Only isolated PR #267 recorder/test files changed.
- Next: poll Run #400 to completion and inspect full log. If green, continue audit of source-ledger edge cases and keep PR #267 Draft/unmerged pending owner approval.
- Owner approval required for merge, production deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (Run #398 passed; ledger header validation hardened)
- Re-read this register and PR #267 before continuing. PR #267 remains open, Draft, unmerged; latest branch head at this checkpoint is `b524a06d805f7816a165db4892d018588b7c92b1`.
- Run #398 (ID `50434673872`) completed SUCCESS on commit `5b12964e50fdce669cfead4262d271749be69b34`. Inspected the full job log: CPU PyTorch install succeeded and `python docs/sarathi-from-scratch/test_smoke.py` ended with “Sarathi from-scratch smoke test passed.” This verifies that earlier recorder repair and then-current synthetic suite only; it does not validate later recorder metadata hardening, later ledger-header changes, real corpus rights, model quality, or production readiness. Non-fatal warning: NumPy is not installed and PyTorch reports it cannot initialize NumPy.
- Read the complete source-ledger validator and tests. Found a concrete schema gap: duplicate CSV header names and unrecognized extra header columns were silently tolerated. Tightened validation to reject duplicate and unexpected headers, and added synthetic regression tests. Commits: validator `74d27247af9c5197a73aef811f86e0d47dea8ce6`; tests `989ec6d151eb2a9986f074ea52121ad5df618b59`; corrected test fixture newline escaping in `b524a06d805f7816a165db4892d018588b7c92b1` so the test writes actual newline characters.
- Latest workflow Run #402 (ID `50434889894`) is queued for exact head `b524a06d805f7816a165db4892d018588b7c92b1`. Run #401 (ID `50434866820`) is running for the earlier commit `989ec6d151eb2a9986f074ea52121ad5df618b59`; it cannot validate the corrected newline fixture at the latest head. Run #400 and #399 are also older-head checks and do not establish the latest commit's status.
- No real corpus downloaded or approved; no third-party data used for training. No app, Worker, Android, production settings, secrets, deployment, release, merge, deletion, or branch rewrite changed. Only isolated PR #267 validator/test files changed.
- Next: poll Run #402 and inspect its complete job log. If it fails, fix only the demonstrated issue on the isolated branch. Keep PR #267 Draft/unmerged; owner approval remains required for merge, deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (source recorder malformed-ledger guard added; latest CI queued)
- Re-read the mainline register and refreshed PR #267 before work. Active repo remains `mjmanjumanjeet0-svg/sarathi-ai`; PR #267 is open, Draft, unmerged, and still isolated on `fix/enforce-training-provenance-gate`.
- Re-polled Run #402 (ID `50434889894`) on head `b524a06d805f7816a165db4892d018588b7c92b1`: at latest poll it was still in_progress; Python and CPU PyTorch setup had completed, while the smoke-test step was running. It was not called PASS or FAIL.
- Code audit found a concrete consistency gap: `validate_source_ledger.py` rejected duplicate/unexpected CSV headers and extra row values, but `record_source.py` only checked for missing required headers. A malformed ledger could therefore pass the recorder's header preflight and be appended to. Hardened the recorder to reject duplicate headers, missing headers, unexpected headers, and rows with extra CSV values before appending.
- Added synthetic regression tests for duplicate headers, unexpected headers, and extra row values in `test_record_source.py`. Re-fetched the committed test file and verified the fixtures contain real newline escapes in Python source (not literal backslash-n data).
- PR branch commits: recorder guard `67ad2f84b1ba1745501b8290674ccbca9523a402`; regression tests `94916ac4038f5d63a40db7374efc91fd73dea6bb`; newline-fixture correction `b49449ede6661759db355d0f39009b2fe657c6d9`. Latest head is `b49449ede6661759db355d0f39009b2fe657c6d9`.
- Latest-head workflow Run #404 (ID `50435070440`) was queued for exact commit `b49449ede6661759db355d0f39009b2fe657c6d9` at the last poll. This run must complete and its full job log must be inspected before the new guard/tests can be called PASS. Run #402 is on an older commit and cannot validate these changes.
- No real corpus downloaded or approved; no third-party data used for training. No mainline app/model code, Cloudflare Worker, Android app, production settings, secrets, deployment, release, merge, deletion, or branch rewrite changed. Only the isolated PR #267 recorder/test files changed; this register update is the only main-branch change.
- Next: poll Run #404 to completion, inspect the complete job log, and repair only any demonstrated issue on the isolated PR branch. Keep PR #267 Draft/unmerged. Owner approval remains required for merge, deployment, release, deletion, or branch synchronization/rewrite.


### Session: 2026-12-19 (Run #405 passed; malformed-ledger regression coverage confirmed)
- Re-opened the mainline register, checked PR #267, and polled workflow runs #402–#405. PR #267 remains open, Draft, unmerged; head remains `b49449ede6661759db355d0f39009b2fe657c6d9` on `fix/enforce-training-provenance-gate`.
- Run #405 (ID `50435081611`) completed SUCCESS on exact head `b49449ede6661759db355d0f39009b2fe657c6d9`. Inspected the full job log: Python 3.11 and CPU PyTorch installed; `test_smoke.py` completed with “Sarathi from-scratch smoke test passed.” The smoke runner invokes `test_record_source.py`, `test_source_ledger.py`, dataset split audit, human-rating provenance, paired model-evaluation, language readiness, model invariants, tokenizer tests, and the synthetic training/generation/provenance checks. Thus the new recorder negative cases are included in this passing smoke run. Non-fatal warning: PyTorch could not initialize NumPy because NumPy is not installed.
- Run #404 (ID `50435070440`) failed on commit `94916ac4038f5d63a40db7374efc91fd73dea6bb`; inspected full job log. The smoke runner failed immediately when `test_record_source.py` returned non-zero. The committed fixture had escaped newline literals; this was corrected in `b49449ede6661759db355d0f39009b2fe657c6d9`, and Run #405 passed on that exact corrected head. Run #403 (ID `50435060700`) and Run #402 (ID `50434889894`) also completed SUCCESS on their respective earlier commits; they do not replace the latest-head Run #405 result.
- Workflow definition `.github/workflows/sarathi-from-scratch.yml` runs `test_smoke.py`; inspection confirms this smoke script explicitly runs the source recorder and ledger tests before the model checks.
- Current verified scope: synthetic CI and engineering/provenance gate checks only. No third-party corpus has been downloaded or approved; no actual training on external data, fluent human evaluation, production integration, or release-readiness validation has been performed. This does not establish general Hindi/English capability or production readiness.
- No source changes after latest passing head. Mainline change in this session is only this register entry. No app, Worker, Android, production settings, secrets, deployment, release, merge, deletion, or branch rewrite changed. PR #267 remains Draft/unmerged.
- Next safe audit target: check whether `record_source.py` refuses to append when an existing ledger contains malformed/incomplete historical rows (not just malformed headers/extra values). Make a narrowly scoped branch-only fix and regression test only if a concrete bypass is confirmed; then require a new latest-head CI run. Keep all owner-approval guardrails.


### Session: 2026-12-19 (post-Run #405 fail-closed audit; Run #407 queued)
- Confirmed the prior latest-head Run #405 (ID `50435081611`) passed on `b49449ede6661759db355d0f39009b2fe657c6d9`; full log had already been inspected in the preceding checkpoint. It executes the full `test_smoke.py` chain, including recorder and source-ledger tests.
- Continued the planned edge-case audit of `record_source.py`. Found that header shape and extra values were checked, but existing rows with missing/blank required cells were not consistently rejected before append; truncated rows could also cause a non-clear exception. Updated recorder to validate every existing row's required cells, reject extra values, and reject duplicate existing source IDs/content hashes (case-insensitive source IDs, normalized hash comparison) before appending.
- Added synthetic regression tests for a truncated pre-existing row and a pre-existing row with blank notes. Re-fetched the committed test source and verified the fixtures contain real newline escapes in Python source.
- New branch commits: `11a101aac8b69ebb1fff8c34ccf0bff98610bd77` (recorder validation) and `af289ef566f9ce6de8df253cfe9765e769b72a7d` (regression tests). PR #267 head is now `af289ef566f9ce6de8df253cfe9765e769b72a7d`.
- Latest-head CI Run #407 (ID `50435500388`) was queued for exact head `af289ef566f9ce6de8df253cfe9765e769b72a7d` at last poll. Run #406 (ID `50435489033`) is running for the earlier commit `11a101aac8b69ebb1fff8c34ccf0bff98610bd77`; neither result validates the newest test commit until Run #407 completes.
- PR #267 remains open, Draft, unmerged. No production app/Worker/Android changes, no secrets/settings/deployments/releases, no merge/deletion/branch rewrite, and no third-party corpus download or training. Only the isolated PR branch recorder/test files changed; this main-branch commit updates this register only.
- Next: poll Run #407, inspect its complete job log, and fix only a demonstrated failure. Keep PR #267 Draft/unmerged; actual data rights and human review remain prerequisites before external corpus ingestion or real training.


### Session: 2026-12-19 (Run #407 failure diagnosis and fixture correction)
- Polled latest-head Run #407 (ID `50435500388`) for head `af289ef566f9ce6de8df253cfe9765e769b72a7d`; it completed FAILURE. Full job log confirms the smoke test stopped inside `test_record_source.py`, invoked by `test_smoke.py`; environment setup and CPU PyTorch installation succeeded.
- Root cause from the fixture/code inspection: the regression case intended to test a blank existing `notes` cell also omitted the required `content_sha256` cell. The recorder correctly failed closed on the first malformed required field, so the assertion expecting the later blank-notes message was not testing the intended condition.
- Corrected only the synthetic test fixture: it now supplies `accessed_on` and a 64-character synthetic `content_sha256`, leaving `notes` as the sole blank required field. Branch commit: `40e259ce97226d42ed960a4c3b24dab8f551fb2b`.
- Run #406 (ID `50435489033`) completed SUCCESS on recorder-only commit `11a101aac8b69ebb1fff8c34ccf0bff98610bd77`; this does not validate the later test fixture commit. Run #407 remains a failure on the previous test commit. Awaiting a new CI run for `40e259ce97226d42ed960a4c3b24dab8f551fb2b`; do not call the latest branch green until that exact head passes.
- PR #267 remains Draft/unmerged. No production app/Worker/Android changes, secrets/settings/deployments/releases, merge/deletion/branch rewrite, third-party corpus download, or real training. Main branch change here is this register entry only.
- Next: verify a fresh latest-head CI run for `40e259ce`, inspect its full log, then continue the narrow provenance-gate audit only after tests pass.


### Session: 2026-12-19 (Run #408 recheck)
- Re-opened the main-branch progress register and rechecked PR #267 / latest-head workflow.
- Run #408 (ID 50436387096) is still IN PROGRESS on exact head 40e259ce97226d42ed960a4c3b24dab8f551fb2b. Latest job poll: Set up job, Checkout, and Set up Python completed successfully; Install CPU PyTorch is in progress; smoke-test step has not started. No pass/fail conclusion is available yet.
- Re-reviewed the current recorder and its regression tests on fix/enforce-training-provenance-gate. The existing-ledger checks reject missing/blank required cells, extra CSV values, duplicate source IDs, and duplicate content hashes; tests include the blank-notes row with all other required fields populated. No new demonstrated defect was established in this narrow review.
- Register itself was re-fetched from main before this update. This commit changes only SARATHI_PROGRESS.md; no application source, Worker, Android, secrets, deployment, release, merge, deletion, or branch rewrite changed.
- PR #267 remains Draft/unmerged. Run #408 must complete and its full job log must be inspected before treating the latest head as passing. External corpus use and real training remain blocked on source-rights/licensing and human-review evidence.
- Next exact action: poll Run #408, inspect full log, then record its exact conclusion and proceed only on evidence.


### Session: 2026-12-19 (Run #408 passed; next gate audit)
- Run #408 (ID 50436387096) completed SUCCESS on PR #267 head commit 40e259ce97226d42ed960a4c3b24dab8f551fb2b. Full job log inspected: CPU PyTorch installation succeeded; `python docs/sarathi-from-scratch/test_smoke.py` completed with “Sarathi from-scratch smoke test passed.” The smoke runner includes source recorder/ledger tests and the synthetic model/provenance checks. Non-fatal warning: NumPy is not installed; PyTorch warns NumPy initialization is unavailable.
- This is a synthetic CI smoke test only; it is not evidence of real-corpus training, general Hindi/English capability, independent human evaluation, production readiness, or release readiness.
- PR #267 remains open and Draft, not merged. No production app/Worker/Android changes, deployment, release, secrets, deletion, or branch rewrite.
- Next audit focus: inspect the actual training entry point and dataset loader to verify they cannot bypass the provenance manifest, human approval, or split validation even if someone invokes training outside the CI smoke script. Any fix must be narrowly scoped to the isolated PR branch and include regression tests.


### Session: 2026-12-19 (corpus approval fingerprint gate added; latest CI queued)
- Run #408 (ID 50436387096) completed SUCCESS on exact head 40e259ce97226d42ed960a4c3b24dab8f551fb2b; full log inspected and reported “Sarathi from-scratch smoke test passed.” NumPy-unavailable warning is non-fatal. This validates synthetic CI checks only, not real-world model capability.
- A narrow code audit found a concrete provenance gap: validate_corpus.py required an approved manifest and permission/reviewer declarations but did not bind that approval to the exact corpus bytes. A corpus could be modified after review while reusing the old manifest.
- On isolated branch fix/enforce-training-provenance-gate, updated validate_corpus.py to require a 64-character SHA-256 content_sha256 and compare it to the actual corpus file bytes; malformed/missing/mismatched hashes fail closed. Required manifest metadata is also type-checked as non-empty strings before use.
- Added a smoke regression case that modifies a corpus after approval and confirms the stale manifest is rejected. Updated synthetic training/validation manifest fixtures with matching hashes, added content_sha256 to data_manifest.example.json, and documented the exact assembled-corpus fingerprint in README and DATA_COLLECTION_AND_EVALUATION_PLAN.
- Branch commits (in order): validator e48cb4f82538e7f4a040332f189c5271adcc6992; test 9b2ada17d8c0c821dfe164f6b7211f066e27dcc2; example manifest 1e60894c650b5bf075b8a59b1f14b05f25664d6e; collection plan c68b074270594e6ca8d393ccef26a74b7e369dd7; README 0cddef31ad7dd5a625cd18e8ecee71d653fc32fd.
- Latest branch head is 0cddef31ad7dd5a625cd18e8ecee71d653fc32fd. CI Run #411 (ID 50437332848) is queued for this exact head. Intermediate Runs #409/#410 correspond to earlier commits and do not validate the latest head.
- PR #267 remains open and Draft/unmerged. No main application, Worker, Android, secrets, production settings, deployment, release, deletion, or branch rewrite changed. No real corpus has been downloaded or trained; actual permission review remains a human responsibility. Hash matching proves byte identity only, not legal rights or reviewer authenticity.
- Next: poll Run #411 and inspect its complete log. If it fails, fix only the demonstrated regression and rerun latest-head CI. If it passes, continue reviewing whether ledger-to-assembled-corpus lineage is adequately documented before any real dataset ingestion.


### Session: 2026-12-19 (Run #411 failure diagnosis; resume regression corrected)
- Polled Run #411 (ID 50437332848) on exact PR head 0cddef31ad7dd5a625cd18e8ecee71d653fc32fd; it completed FAILURE. Full job log inspected. Python setup and CPU PyTorch installation passed; smoke test failed at the “changed validation corpus” resume assertion.
- Diagnosis: this is an assertion-order mismatch, not a provenance bypass. The training entry point validates the supplied validation corpus manifest before loading/resuming the checkpoint. The changed validation corpus is therefore rejected earlier with “Corpus SHA-256 does not match the reviewed manifest content_sha256.” The test had incorrectly expected the later resume-only “validation data fingerprint changed” message. The intended fail-closed behavior occurred.
- Corrected only that synthetic test expectation on isolated branch fix/enforce-training-provenance-gate. Commit: a4a73d9a858fcbc92a6e0390c273243051cc0ea8. The updated test now expects the earlier provenance rejection. A new CI run for this exact commit must pass before the branch is considered green.
- Additional lineage audit: validate_source_ledger.py fingerprints each source-file row, while validate_corpus.py independently fingerprints the assembled corpus. The reviewed files inspected so far do not demonstrate a cryptographic mapping from the ledger's individual source records to the assembled corpus. This is an open provenance limitation; do not treat separate valid hashes as proof that the assembled text came only from the approved ledger entries.
- PR #267 remains Draft/unmerged. No production app/Worker/Android changes, deployment, release, secret changes, deletion, or branch rewrite. No real corpus has been downloaded or trained. Hashes do not establish license validity, source authenticity, reviewer identity, or corpus lineage.
- Next: inspect the new CI run for commit a4a73d9a; then design and test an explicit source-to-corpus assembly/lineage manifest before any real dataset ingestion.


### Session: 2026-12-19 (Run #412 failure diagnosis; validation-manifest fixture corrected)
- Run #412 (ID 50437513259) completed FAILURE on PR #267 head a4a73d9a858fcbc92a6e0390c273243051cc0ea8. Full job log inspected: environment setup and CPU PyTorch installation passed; smoke test failed in the changed-validation-manifest resume case.
- Root cause: the test fixture created its “changed validation manifest” from the training manifest. That copied the training corpus SHA-256 into a manifest used with the distinct validation corpus, so the corpus validator correctly rejected it before the resume-manifest-fingerprint assertion. This was a test-fixture construction bug, not a training gate bypass.
- Corrected the fixture on isolated branch fix/enforce-training-provenance-gate: it now copies the valid validation manifest (which has the correct validation corpus hash) and changes only source_name, so the resume test can reach and verify the manifest-fingerprint rejection. Commit: 1e0cdb5029671457ab5f8fc1b940ed8231044a62. CI for this exact commit must complete successfully before marking green.
- Lineage audit confirms source-ledger validation hashes each source file and corpus validation hashes the assembled corpus independently. No implemented/verified mapping currently proves which approved ledger rows produced the assembled corpus. This remains a blocker before real data ingestion/training.
- PR #267 remains Draft and unmerged. No production app/Worker/Android change, deployment, release, secret change, deletion, or branch rewrite. No real dataset downloaded or trained.
- Next: inspect CI run for commit 1e0cdb5029671457ab5f8fc1b940ed8231044a62; then design source-to-corpus assembly manifest with exact input hashes, output hash, deterministic transformation/version metadata, and review gate. Hashes alone do not prove legal rights or source authenticity.

- Follow-up CI checkpoint: Run #413 (ID 50439858933; URL https://github.com/mjmanjumanjeet0-svg/sarathi-ai/actions/runs/50439858933) is running for corrected test-fixture commit 1e0cdb5029671457ab5f8fc1b940ed8231044a62. At the latest poll, job tiny-transformer-smoke-test was in progress; setup and checkout succeeded, Python setup was still running, and CPU PyTorch install/smoke test were pending. Do not mark this commit green until the run completes and its full log is inspected.


### Session: 2026-12-19 (Run #413 passed; source-lineage enforcement audit)
- Run #413 (ID 50439858933) completed SUCCESS for PR #267 head commit 1e0cdb5029671457ab5f8fc1b940ed8231044a62. Inspected the complete job log: Python 3.11 setup passed, CPU PyTorch 2.16.0+cpu installed, and `python docs/sarathi-from-scratch/test_smoke.py` ended with “Sarathi from-scratch smoke test passed.” A non-fatal warning noted NumPy is absent; this did not fail the smoke test.
- The successful workflow ran the pull-request merge test ref (merge commit 19ff6c8690cb4d217d996ace95823121313e02d4), combining the stated head commit with PR base; the head SHA is the corrected fixture commit above.
- Re-audited `validate_source_ledger.py`, `validate_corpus.py`, `train.py`, `record_source.py`, the smoke tests, and data-collection plan. Confirmed a real unresolved enforcement gap: training requires a manifest that fingerprints assembled corpus bytes, but the training path does not require a source-to-corpus lineage manifest. The source ledger validator checks source rows and declared hashes, while corpus validator checks only the final corpus hash. No executable proof binds the approved ledger source files to the bytes assembled into the training/validation corpus.
- Next implementation target: on a new isolated branch, add deterministic local-only corpus assembly from approved ledger rows, verify each actual source file against its ledger SHA-256, enforce a single requested split, record ordered source IDs/paths/hashes and transformation version, bind the assembly manifest to the exact output corpus and ledger hash, and make normal training validate this lineage manifest for both training and validation. Add fail-closed regression tests for changed source bytes, unapproved entries, wrong split, changed output, and mismatched lineage. Do not fetch external sources automatically.
- No real corpus was downloaded or trained. No legal rights, source authenticity, reviewer identity, or corpus quality is established by hashes. No production app/Worker/Android changes, deployment, release, secret changes, deletion, or branch rewrite.
- PR #267 remains open and Draft/unmerged (verified after Run #413). Keep it isolated; do not merge or deploy without explicit approval.


### Session: 2026-12-19 (source-to-corpus lineage prototype added)
- Re-read the register and inspected the isolated branch `feat/source-to-corpus-lineage`.
- Added `docs/sarathi-from-scratch/corpus_lineage.py` (commit `b3851f82ed3e132072259eda3ad8fc10e26ec037`): deterministic local-only assembly from approved rows in one split; relative local paths confined under the sources directory; source-file SHA-256 verification; UTF-8 validation; NFC and LF normalization; ordered concatenation; manifest binds schema/transform, whole-ledger SHA-256, ordered source IDs/paths/hashes, split, and output corpus SHA-256. Includes a verify mode that reconstructs expected output from ledger/source files and compares exact bytes.
- Added `test_corpus_lineage.py` (commit `1ce78de8b811a69af9b6d834892fe83da64e8cb6`) covering success plus changed source bytes, changed output bytes, changed ledger, wrong split, pending/unapproved source, path traversal, URL rejection, and tampered source list. Wired it into `test_smoke.py` (commit `41c55a7392be1e7fc42ee4dea0d80bc603a897fd`).
- Opened Draft PR #268: https://github.com/mjmanjumanjeet0-svg/sarathi-ai/pull/268. It is open, draft, unmerged; head `41c55a7392be1e7fc42ee4dea0d80bc603a897fd`. No CI run was returned by the workflow-run lookup at the time of this note; tests are not yet marked PASS.
- Important remaining blocker explicitly disclosed in PR: this prototype is NOT yet wired into `train.py`. Normal training does not yet require lineage manifests. Do not use this as approval to ingest/train on a real corpus; next work is training/validation integration with separate split manifests and fail-closed tests, then run CI and inspect complete logs.
- No external data downloaded, no real corpus assembled/trained, no legal rights or source authenticity verified, no production app/Worker/Android change, deployment, release, secret change, deletion, or branch rewrite. PR #267 remains Draft/unmerged as well.


- CI checkpoint for Draft PR #268: Run #414 (ID 50442988970) started on head `41c55a7392be1e7fc42ee4dea0d80bc603a897fd`; job `tiny-transformer-smoke-test` (ID 155643439674) is in progress. At the latest poll, only “Set up job” had begun; no test outcome yet. Inspect full job log after completion before claiming tests pass.


### Session: 2026-12-19 (Run #414 passed; training lineage enforcement implemented, CI pending)
- Re-read register and confirmed Run #414 (ID 50442988970) for source-lineage prototype head `41c55a7392be1e7fc42ee4dea0d80bc603a897fd` completed SUCCESS. Inspected full job log: Python 3.11, CPU PyTorch 2.16.0+cpu, and end-to-end `test_smoke.py` passed, including the corpus-lineage regression suite. Non-fatal warning: NumPy is absent. Synthetic test only.
- Integrated mandatory lineage verification into `train.py` on `feat/source-to-corpus-lineage`: normal training now requires training source ledger, source directory, and lineage manifest in addition to corpus provenance manifest; validation data requires its own validation lineage inputs and separate corpus manifest. Training reconstructs each split from approved local ledger rows/source bytes and rejects mismatches before training. Smoke-only mode rejects provenance/lineage arguments and remains restricted to the exact built-in fixture.
- Checkpoint experiment metadata and resume fingerprint checks now include training/validation lineage-manifest and source-ledger SHA-256 fingerprints.
- Updated end-to-end synthetic smoke fixtures to build separate training/validation source rows and lineage manifests, assert missing lineage is rejected, verify successful normal training, and check checkpoint fingerprints. Updated README usage and data-collection plan with the required assembly/training arguments.
- Relevant branch commits: train integration `ec048323cfa080dbf24f934321930a50e8de3a0d`; synthetic normal-training fixtures `2fa34a10e6baf9e440751e9054a01691b2b22e31`, temp output correction `01a841154c137086a5c3a73d738c72a0117cd8cd`, lineage requirement/fingerprint assertions `7128a624be3b57e8a08ab928336bcc6a27c914c0`, duplicate-fixture correction `469d1d6a4234cfc82dd7eaa59e01792e0e26aed2`; docs `e0f545e10665109e16de43627ab93a0d473441d0` and `8d3b872feb7996d0c27282415ed48e7acf8fe9d6`.
- CI is pending for the integrated changes. Runs #416 (ID 50444459280; test job 155648173221), #419 (ID 50444509390; job 155648339032), and #420 (ID 50444548300; job 155648454137) were in progress at last poll. Their job logs must be inspected after completion. Run #414 PASS does not cover the later training integration.
- PR #268 remains open, Draft, unmerged. PR #267 remains Draft/unmerged. No real corpus downloaded or trained; no rights/authenticity claims. No production app/Worker/Android changes, deploy, release, secrets changes, deletion, or branch rewrite.
- Next: poll the newest CI run(s), inspect full logs, fix only demonstrated failures, and rerun. Then perform a code audit of fail-closed argument combinations and lineage edge cases before considering any merge.


### Follow-up: 2026-12-19 (normal-training lineage gate, CI diagnosis, input-capture hardening)
- Run #415 (ID 50444427609; commit ec048323...) failed in the smoke test because the existing normal-training fixture had not yet been updated to pass the newly required source-ledger/source-directory/lineage arguments. Inspected full log; failure was the explicit fail-closed argument check, not a model/PyTorch failure.
- Updated synthetic end-to-end fixtures with separate training and validation source rows, source files, lineage manifests, and mandatory-lineage rejection assertions. Run #416 (ID 50444459280; commit 2fa34a10...) completed SUCCESS; inspected full log, and `test_smoke.py` ended “Sarathi from-scratch smoke test passed.” This validates the training-lineage integration at that commit with synthetic CI data.
- Added follow-up hardening in commit `7f5e307dd256604f7a6362a30c5e505b524fbba8`: after lineage verification, trainer captures exact corpus bytes into memory, compares their SHA-256 with the verified lineage result, and trains/evaluates from those captured bytes. This narrows a file-change race between validation and model input consumption.
- Latest relevant CI Run #422 (ID 50444616193; job 155648671129) is in progress for commit `7f5e307dd256604f7a6362a30c5e505b524fbba8`; setup/checkout succeeded and Python setup was still running at last poll. Do not mark this final hardening commit PASS until run completes and its full log is inspected.
- Earlier runs #417–#421 were triggered by adjacent commits and were still in progress at the latest poll; inspect latest run #422 first and only review older runs if they reveal distinct failures.
- PR #268 remains open Draft/unmerged; PR #267 remains Draft/unmerged. No real corpus, rights-cleared dataset, or actual training run exists. Synthetic CI tests are not real model training. Production app/Worker/Android remain untouched.


- Additional CI result: Run #418 (ID 50444489315) completed SUCCESS for commit `7128a624be3b57e8a08ab928336bcc6a27c914c0`; its smoke-test step completed successfully. This includes the integrated training/validation lineage requirements and checkpoint fingerprint assertions, using synthetic fixtures. Run #417 also completed SUCCESS for the temporary-corpus fixture correction. Run #422 remains the required CI check for the later in-memory corpus-capture hardening.


### Session: 2026-12-19 (checkpoint corpus fingerprint audit)
- Re-opened the main progress register and rechecked Draft PR #268.
- Run #422 (ID 50444616193) was still IN PROGRESS on prior head `7f5e307dd256604f7a6362a30c5e505b524fbba8`; setup, checkout, Python, and CPU PyTorch installation had passed, while the smoke-test step was still running. No conclusion is available; inspect its final job log when it completes.
- Audited `corpus_lineage.py`, `validate_source_ledger.py`, `train.py`, and lineage regression tests. Found a checkpoint-fingerprint consistency issue: normal training correctly tokenized captured, lineage-verified corpus bytes, but checkpoint metadata and resume comparison reread the mutable corpus file path later. A file changed after verified capture could therefore make checkpoint metadata describe bytes other than the exact bytes used for training.
- Fixed this on isolated branch `feat/source-to-corpus-lineage`, commit `313c7140a06a0f8e65ec99d85c7b924c5fc5ca95`: training and validation data fingerprints now derive from the exact captured in-memory bytes used by tokenizer/trainer for normal training; smoke-only fixture mode retains its existing file-based fingerprint. Resume comparison uses the same fingerprint value. No production files changed.
- PR #268 is still open, Draft, unmerged; its head is now `313c7140a06a0f8e65ec99d85c7b924c5fc5ca95`. No workflow run was yet listed for this exact new commit at the time of this register entry; do not call it tested until its own CI completes and the full log is inspected.
- The code review remains synthetic/local-only. No real corpus was downloaded, assembled, or trained; hashes do not prove license validity, source authenticity, reviewer identity, privacy, or data quality. No production app/Worker/Android changes, deployment, release, secret changes, deletion, merge, or branch rewrite.
- Next: poll Run #422 and inspect its complete log; separately wait for CI on commit `313c7140...` and inspect that exact head's full log. Continue fail-closed edge-case audit only after the latest-head smoke test passes.


### Session: 2026-12-19 (Run #422 verified; symlink-escape regression added)
- Re-read the register and polled CI. Run #422 (ID 50444616193), commit `7f5e307dd256604f7a6362a30c5e505b524fbba8`, completed SUCCESS. Inspected its complete job log: Python 3.11 and CPU PyTorch 2.16.0+cpu installed; `test_smoke.py` ended with `Sarathi from-scratch smoke test passed.` Non-fatal warning: NumPy missing. This PASS applies only to the #422 commit, not later commits.
- Run #423 (ID 50444811907) is for the checkpoint-fingerprint correction commit `313c7140a06a0f8e65ec99d85c7b924c5fc5ca95`. At the latest poll, Python setup and CPU PyTorch installation passed; the smoke-test step remained in progress. Do not claim PASS until completed and full log inspected.
- Continued lineage security review. Added a regression case in isolated branch `feat/source-to-corpus-lineage`, commit `59086ebd42f8df650184d935388efb567cb8ee25`, to reject a symlink located inside `--sources-dir` that resolves to a file outside that directory. This tests the existing resolved-path containment check; no production code or files changed.
- The symlink test commit is newer than Run #423 and therefore needs its own CI run. Do not infer it is covered by #423.
- PR #268 remains open, Draft, unmerged. No real dataset was acquired or trained. Synthetic tests do not establish license permission, source authenticity, factual quality, reviewer identity, or privacy. No merge, deployment, release, production Worker/app/Android changes, secret changes, deletion, or branch rewrite.
- Next: inspect Run #423 full log when complete, then inspect the CI run for `59086ebd...`. Continue lineage audit with explicit tests for malformed manifests, symlink/path containment, source/ledger changes, and split separation.


### Follow-up: Run #423 passed; symlink regression awaiting CI (2026-12-19)
- Run #423 (ID 50444811907), for checkpoint-fingerprint commit `313c7140a06a0f8e65ec99d85c7b924c5fc5ca95`, completed SUCCESS. Inspected the full job log: Python 3.11, CPU PyTorch 2.16.0+cpu, and the complete `test_smoke.py` succeeded with final output `Sarathi from-scratch smoke test passed.` The missing-NumPy warning was non-fatal. This is synthetic CI smoke coverage, not real-world model training.
- Added a symlink escape regression test in commit `59086ebd42f8df650184d935388efb567cb8ee25`: a symlink located under the approved sources directory but resolving outside it must be rejected. Existing path resolution should reject it; the new regression test is awaiting its own CI.
- Latest PR #268 head is `59086ebd42f8df650184d935388efb567cb8ee25`, still open, Draft, and unmerged. Run #424 (ID 50444976958) for that exact head was queued at last poll. The main-register-only workflow for register commit `5dca0b028e97c78111d8b1429b900b669599f6ac` was also queued; it is not the PR test.
- No production app/Worker/Android change, merge, deployment, release, secrets change, file deletion, or branch rewrite. No real dataset has been sourced or trained.
- Next: poll Run #424; inspect its complete log after completion. If the symlink regression passes, continue tests for malformed/tampered lineage manifests and train/validation split isolation.


### Session: 2026-12-19 (lineage audit: split isolation)
- Re-read the register and checked PR #268 plus Run #424. Run #424 (ID 50444976958) for commit `59086ebd42f8df650184d935388efb567cb8ee25` remained IN PROGRESS at the latest poll; checkout succeeded, Python setup was in progress, PyTorch install and smoke test were pending. Do not claim the symlink regression passed until this run completes and its full log is inspected.
- Reviewed `corpus_lineage.py`, `test_corpus_lineage.py`, and `validate_source_ledger.py`. Existing verifier checks the requested split, approved rows, ledger fingerprint, exact ordered source list, source hashes, reconstructed corpus bytes, and corpus hash.
- Added a distinct train/validation isolation regression in commit `0d806199a5f1a455a58b6814ee37a5ff44e00d63`: with both splits present in the same ledger, independently assemble and verify both; then assert a validation manifest/corpus cannot be presented as the training split. This is separate from the existing no-rows-for-requested-split test.
- The new test commit is newer than Run #424 and needs its own CI. Latest PR head should be checked again before assigning a run number.
- PR #268 remains open, Draft, unmerged. No real data acquisition/training, merge, deployment, release, production app/Worker/Android change, secret mutation, deletion, or branch rewrite. CI remains synthetic smoke/regression coverage only.
- Next: poll Run #424; then inspect CI for `0d806199...`. Continue audit with manifest tampering (schema/transform/hash/type), path race considerations, and duplicate/near-duplicate source review limitations.


### Session: 2026-12-19 (symlink test passed; ledger snapshot hardening)
- Re-read the register. Run #424 (ID 50444976958) for symlink-escape regression commit `59086ebd42f8df650184d935388efb567cb8ee25` completed SUCCESS. Inspected full job log: CPU PyTorch 2.16.0+cpu installed and `test_smoke.py` passed. The smoke script explicitly runs `test_corpus_lineage.py`, so the symlink-escape regression was included in this run. A non-fatal NumPy-missing warning appeared. This is synthetic CI only.
- Run #425 (ID 50445085073) for split-isolation commit `0d806199a5f1a455a58b6814ee37a5ff44e00d63` had Python and PyTorch setup completed; its smoke-test step was still running at latest poll. Do not claim PASS until completion and full log inspection. This run is for the preceding commit, not the newest ledger hardening below.
- Audited a ledger time-of-check/time-of-use gap: lineage assembly previously validated the ledger by opening it, then separately reread/reopened it to compute its fingerprint and parse rows. A concurrent replacement between those reads could make the validation and consumed rows refer to different bytes.
- Fixed on isolated branch `feat/source-to-corpus-lineage`: commit `a9f8d99befcc91d587a65832bc9ac5735dd5ffbc` adds byte-based ledger validation; commit `20f4556eb9ac8acc4bce150d0021267fd5be35a4` makes lineage loading read one byte snapshot, validate that snapshot, parse those same bytes, and fingerprint the same bytes. These changes are awaiting their own PR CI.
- Latest PR #268 head: `20f4556eb9ac8acc4bce150d0021267fd5be35a4`; still open, Draft, unmerged. Do not treat Run #425 as validation of this newer head.
- Main register itself is being updated separately; no merge/deploy/release, production app/Worker/Android change, secrets mutation, deletion, branch rewrite, or real-corpus acquisition/training. Hash lineage remains provenance plumbing, not proof of legal permission, authenticity, factual quality, privacy, or human review.
- Next: poll #425 and inspect full log; identify and inspect CI for latest PR head `20f4556...`; continue strict manifest-schema and split-integrity tests.


### Session: 2026-12-19 (split CI passed; strict manifest validation added)
- Re-read the register and rechecked PR #268.
- Run #425 (ID 50445085073), head `0d806199a5f1a455a58b6814ee37a5ff44e00d63`, completed SUCCESS. Full job log inspected: CPU PyTorch 2.16.0+cpu installed; `python docs/sarathi-from-scratch/test_smoke.py` ended with `Sarathi from-scratch smoke test passed.` The smoke runner invokes `test_corpus_lineage.py`, so training/validation split isolation regression was included. NumPy-unavailable warning was non-fatal. This is synthetic CI only.
- Run #426 (ID 50445219749), for prior ledger byte-snapshot commit `20f4556eb9ac8acc4bce150d0021267fd5be35a4`, remained IN PROGRESS at latest poll. Python and CPU PyTorch setup completed; smoke test still running. Do not claim this commit passed until full log is inspected.
- Further audit found Python JSON booleans compare equal to integers (`True == 1`), which could make weak schema checks ambiguous. Added strict lineage-manifest validation: exact top-level field set, exact types (reject bool as int), positive source_count/order, lowercase SHA-256 formats, source-entry key/type checks, and limitations list validation.
- Added regression tests for boolean schema_version, boolean source_count, unknown top-level fields, and boolean source order.
- Code commit `472a970962dd1d796678c502443cccc42b57cafe`; test commit / current PR #268 head `9b38bd013b10d964f5d6f1effc2ccf76e3dda847`. PR remains open, Draft, unmerged. New strict-manifest test commit has not yet had a confirmed CI run at the time of this register update.
- Main register update follows separately. No merge, deployment, release, production app/Worker/Android change, secret mutation, deletion, branch rewrite, or real-corpus ingestion/training. Synthetic checks do not certify model quality, legal rights, source authenticity, privacy, or factual accuracy.
- Next: poll #426; confirm CI run for head `9b38bd0...`; then review manifest parser error paths and source-file read consistency.

### Session: 2026-12-19 (manifest CI passed; CSV header hardening)
- Re-read the main register and checked PR #268. Run #426 (ID 50445219749), head \`20f4556eb9ac8acc4bce150d0021267fd5be35a4\`, completed SUCCESS; full job log inspected and \`test_smoke.py\` ended with \`Sarathi from-scratch smoke test passed.\`
- Run #427 (ID 50445353968), head \`9b38bd013b10d964f5d6f1effc2ccf76e3dda847\`, completed SUCCESS; full job log inspected and smoke test passed. This includes strict lineage-manifest schema/type regression tests.
- A further defensive audit found that malformed CSV headers containing empty header names should be rejected explicitly before header-set comparisons. Added a clear non-empty-header check to \`validate_source_ledger.py\` and a synthetic regression fixture to \`test_corpus_lineage.py\`.
- The first test-fixture commit \`82e118739ec8d5efe90bc3c1282c2b349186a821\` was immediately corrected for newline escaping in \`f6c604db17a725168b50526d402d3f36fbe684af\`; latest isolated branch head is \`f6c604db17a725168b50526d402d3f36fbe684af\`. Run #428 (ID 50446685046) for the intermediate commit is IN PROGRESS; Run #429 (ID 50446699581) for the corrected head is QUEUED. Do not claim the new header regression passed until Run #429 completes and its full log is checked. The intermediate run is not the final head.
- PR #268 remains open, Draft, unmerged. No real corpus was sourced or trained. No merge, deployment, release, production Worker/app/Android change, secret mutation, file deletion, or branch rewrite. All current lineage tests use synthetic fixtures; hashes do not prove legal rights, source authenticity, factual quality, reviewer identity, or privacy.
- Next: inspect Runs #428 and #429 and their full logs; continue auditing parser edge cases and verify the new head. Keep all work isolated on \`feat/source-to-corpus-lineage\`.

### Session: 2026-12-19 (CSV header hardening CI verified)
- Re-read the register and polled the two lineage CI runs. Run #429 (ID 50446699581) for the corrected latest head \`f6c604db17a725168b50526d402d3f36fbe684af\` completed SUCCESS; inspected its full job log and confirmed \`Sarathi from-scratch smoke test passed.\`
- Run #428 (ID 50446685046) for the immediately superseded intermediate fixture commit \`82e118739ec8d5efe90bc3c1282c2b349186a821\` completed FAILURE. Its job log shows the smoke wrapper stopped at \`test_corpus_lineage.py\`; the fixture's newline escaping was corrected in the subsequent commit. The corrected latest-head Run #429 is the authoritative result and passed.
- The synthetic regression now verifies that a trailing empty CSV header cell is rejected with the explicit non-empty-header validation error. The validator check rejects non-text/blank header names before sorting/comparing header sets.
- Latest development branch head remains \`f6c604db17a725168b50526d402d3f36fbe684af\`. PR #268 remains OPEN, Draft, and unmerged. Main register's dynamic workflow Run #2206 (ID 50446720050) completed SUCCESS after the previous register update.
- No merge, deployment, release, production Worker/app/Android change, secret mutation, deletion, branch rewrite, or real-corpus ingestion/training. These are synthetic CI/provenance checks, not proof of production readiness or model capability.
- Next: continue isolated audit of the source-ledger parser and provenance pipeline; retain the fail-closed checks and verify each change on the latest PR head before calling it passed.

### Session: 2026-12-19 (strict CSV parser hardening started)
- Confirmed previous corrected header-validation head \`f6c604db17a725168b50526d402d3f36fbe684af\` passed PR CI Run #429 (ID 50446699581); full log inspected. The earlier Run #428 failed only on the superseded malformed fixture commit, and was not treated as a pass.
- Continued parser audit: Python's default CSV reader is permissive with malformed quoting. Updated \`validate_source_ledger.py\` to use \`csv.DictReader(..., strict=True)\`, and expanded \`test_corpus_lineage.py\` to require malformed unterminated-quote input to fail with the parser error. The regression helper now accepts \`csv.Error\` explicitly.
- Intermediate fixture escaping was corrected in commit \`726d5c04bae916bcf5f6e4d118144f76b026dbb6\`; latest isolated branch head is \`726d5c04bae916bcf5f6e4d118144f76b026dbb6\`. New PR CI for this head has not yet appeared at the time of this register update; do not call strict-parser regression passed until its full CI log is inspected.
- PR #268 remains open, Draft, unmerged. No merge/deploy/release, production Worker/app/Android changes, secrets, deletions, branch rewrite, or real-corpus training. Work remains on synthetic fixtures.
- Next: confirm CI is triggered for the latest branch head, inspect any earlier run failures without confusing superseded commits, then inspect the final head's complete logs.

### Session: 2026-12-19 (strict CSV parser CI polling)
- Re-read the register and confirmed PR #268 still points to isolated branch head \`726d5c04bae916bcf5f6e4d118144f76b026dbb6\`, open/Draft/unmerged.
- PR CI Run #430 (ID 50451006836) is now confirmed for that exact head and remains IN PROGRESS at the latest poll. No pass/fail claim is made yet.
- Re-audited the latest validator/test source: strict CSV mode is enabled; the synthetic test covers an unterminated quoted field and explicitly accepts \`csv.Error\` as the expected parser failure. The existing empty-header regression remains present. Do not amend the branch while its CI is running unless a concrete defect is found.
- Main register's dynamic run #2208 (ID 50451014995) was also still in progress at the latest poll; the preceding #2207 was cancelled. The register content itself is committed on main.
- No production changes, merge, deployment, deletion, secrets, branch rewrite, or real-corpus training. Next: poll Run #430, inspect its full job log, then decide whether the parser regression needs a narrow correction.

### Session: 2026-12-19 (Run #430 passed; duplicate JSON key hardening)
- Re-read the register and inspected the full PR CI job log for Run #430 (ID 50451006836), exact head \`726d5c04bae916bcf5f6e4d118144f76b026dbb6\`: completed SUCCESS. Log ends with \`Sarathi from-scratch smoke test passed.\`; the smoke wrapper includes corpus-lineage regression tests. CPU PyTorch 2.16.0+cpu installed; NumPy absence produced a warning but did not fail the run.
- Continued audit and found a strict-JSON parsing gap: Python's default \`json.loads\` silently accepts duplicate object keys by retaining the last value. Added an \`object_pairs_hook\` that rejects duplicate keys at any object nesting level, and a synthetic regression that duplicates the manifest's \`schema_version\` key.
- New isolated PR branch commits: \`4100674c78c789db15120620549587739f72f786\` (duplicate-key rejection) and \`fe395f2e87a86b347f09596fbcc5ec43a81542e2\` (regression test). Latest branch head: \`fe395f2e87a86b347f09596fbcc5ec43a81542e2\`. The new head's CI result is not yet confirmed; do not call this new change passed.
- PR #268 status at register update: OPEN, Draft=true, merged=false. Main register's dynamic workflow run #2208 (ID 50451014995) was cancelled; a newer dynamic register run may be queued/in progress.
- No merge, deployment, release, production Worker/app/Android changes, secrets, deletions, branch rewrite, or real-corpus ingestion/training. All tests use synthetic local fixtures; hash/provenance checks do not establish legal rights, authenticity, or data quality.
- Next: inspect the latest PR-head workflow run and full logs; correct only a demonstrated defect, then continue auditing manifest and source-ledger boundary cases.

### Session: 2026-12-19 (duplicate JSON key tests passed; nested coverage added)
- Re-read the register and inspected complete job logs for PR CI Run #431 (ID 50451160864, head \`4100674c78c789db15120620549587739f72f786\`) and Run #432 (ID 50451167483, head \`fe395f2e87a86b347f09596fbcc5ec43a81542e2\`). Both completed SUCCESS; both logs end with \`Sarathi from-scratch smoke test passed.\`. The smoke test includes the corpus-lineage tests. NumPy-missing warning remains non-fatal.
- Continued the duplicate-key hardening test: added a separate synthetic regression for duplicate keys nested inside a source object, complementing the top-level duplicate \`schema_version\` test. The object_pairs_hook applies recursively to every JSON object.
- New branch commit: \`abe4049c9c2ef2a8c47d624a765d7a2d9773b4d3\`. PR #268 remains open, Draft, unmerged. A CI run for this newest head had not yet appeared at the time of this register update; the nested-key test is pending CI and is not called passed.
- Main register dynamic workflow Run #2210 (ID 50451175846) completed SUCCESS after the prior update.
- No merge/deploy/release, production Worker/app/Android changes, secrets, deletions, branch rewrite, or real-corpus ingestion/training. Only synthetic fixtures are used; hashes do not establish legal rights or content quality.
- Next: verify CI triggers for \`abe4049...\`, inspect its complete log, and continue source-ledger/manifest parser audit only where a concrete boundary case is identified.
