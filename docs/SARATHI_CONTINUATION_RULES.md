# Sarathi project continuation rules

These instructions record the project owner's request to continue the Sarathi AI work without repeatedly asking for routine commands.

## Working instructions

1. Continue from the latest verified repository state, open task, failing test, or documented roadmap item. Do not restart completed work without a reason.
2. Do not ask the project owner to say "next" or repeat permission for routine, low-risk development steps.
3. Choose the next useful task from the roadmap and make small, reviewable changes.
4. Run the narrowest relevant tests after each change, then run the broader validation/smoke tests when practical.
5. Inspect actual CI logs. Report success only when the corresponding run is completed successfully; distinguish pending, failed, and passed checks.
6. Keep the existing Sarathi web app, Worker, Android app, login, chat history, and news-verification system separate from the experimental from-scratch model until a separately reviewed integration step.
7. Preserve the free-first constraint. Do not incur paid API, hosting, accelerator, or other cloud costs; do not enable billing or purchase resources.
8. Use only age-appropriate, rights-cleared training material. Do not scrape restricted sources, bypass access controls, or put private/sensitive personal data into datasets.
9. Never claim that tokenizer coverage proves language understanding, that lower training loss proves reasoning, or that a smoke test proves assistant-level capability.
10. If a step is destructive, security-sensitive, externally visible, costs money, requires credentials, or cannot safely be reversed, stop and request the minimum necessary approval. Routine code and test work does not need repeated approval.
11. Keep a concise progress record with date, branch, commit, changed files, test results, remaining blocker, and next task.
12. Be honest about execution limits: work can continue while tools and the conversation are active, and resume from this file on the next interaction; do not claim to run continuously in the background between sessions.

## Current working branch

`feat/sarathi-from-scratch-model`

## Project owner's standing request

"आगे तुम काम करते रहे, तुम पूछना मत; इस निर्देश को फाइल में दर्ज करो।"

Continue the next unfinished roadmap task from the latest repository state.


## Verified progress checkpoint — 2026-12-12

### Repository and CI audit
- The latest commit visible in the repository commit search is `17de97d14ec5f64abfe5f86179b73d1ca2040061` (2026-12-11), titled "Fix mixed prompt detector source assertion".
- Its diff changes only `tests/sarathi-selftest.mjs`, replacing a brittle regular-expression assertion with an exact source-string assertion for numbered mixed news/non-news prompt detection.
- The push-triggered runs associated with that commit completed successfully:
  - JavaScript and Android manifest validation: success.
  - Worker conversation self-test and live Worker health check: success.
  - Android debug APK build and artifact upload: success.
  - Worker syntax validation, deployment, live health, CORS preflight, and POST reachability: success.
- These results verify the listed CI/deployment checks only. They do not certify model quality, multilingual capability, or completion of the from-scratch model.
- The experimental branch remains `feat/sarathi-from-scratch-model`; its continuation rules were fetched successfully. Do not assume the latest default-branch commit is also the head of this experimental branch.

### Next work item
Build a small, rights-cleared, human-reviewable evaluation dataset specification before collecting real examples. Each item must carry a stable ID, subject, language, difficulty, prompt, reference answer, source URL/title, license or permission evidence, reviewer identity, review decision, and review note. Reject missing provenance, duplicate normalized prompts, self-review, and any evaluation item reused in training. Keep the first batch explicitly marked as a schema/fixture until independently reviewed real questions exist.
