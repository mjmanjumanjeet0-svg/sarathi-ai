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
