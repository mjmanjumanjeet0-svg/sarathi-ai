# Sarathi AI Testing Group

This is the release-gate test plan for Sarathi AI. A release is not considered ready because the APK builds; all applicable suites must pass.

## Test groups

| ID | Group | Scope | Pass condition |
|---|---|---|---|
| TG-01 | Core chat | Login, Hindi/English chat, new chat, chat history | No crash; response and history behave correctly |
| TG-02 | News freshness | India scope, current date/time, requested time window | Every displayed story is inside the requested scope and date window; stale/cache-only items are rejected |
| TG-03 | Primary article evidence | Original publisher URL, HTTP response, page title, readable article body | Each primary has a recorded 2xx status, opened page, matching page title, and article body actually read |
| TG-04 | Independent corroboration | Two publishers, same event, key facts, wire/syndication detection | Each displayed story has its own second original publisher page; both bodies read; same event and key facts align; duplicate or syndicated copies do not count |
| TG-05 | Fail-closed behavior | Missing page, 403/429/5xx, timeout, title mismatch, conflicting facts, unrelated article | No story is displayed as verified unless every evidence gate passes |
| TG-06 | Audit integrity | Candidate-to-primary assignment, per-primary pair counts, rejection reasons | Audit and final output use the same accepted-primary set; one secondary cannot leak across unrelated primaries |
| TG-07 | App/API/deployment | Android UI, Pages, Worker health, login/chat endpoints | APK builds; deployed endpoints respond; no client or Worker runtime exception |

## Required regression scenarios

1. **Valid pair:** two independently published original articles report the same event and matching key facts. Expect one verified story and exactly two qualifying source records.
2. **Unrelated second article:** the second page is readable but reports another event. Expect rejection with `NO_STRONG_SAME_EVENT_MATCH`.
3. **Syndicated copy:** two domains reproduce the same wire story. Expect rejection as non-independent evidence.
4. **Unreadable page:** search result exists but page fetch fails or body is unavailable. Expect rejection; a snippet or RSS item is not page evidence.
5. **Bad HTTP status:** 403, 429, 5xx, timeout, or missing status. Expect rejection.
6. **Wrong page title:** fetched page title does not correspond to the candidate headline. Expect rejection.
7. **Conflicting fact:** the articles disagree on a key amount, date, location, person, or outcome. Expect rejection.
8. **Cross-primary leakage:** a secondary article matches a rejected/raw primary but not an accepted primary. Expect no assignment and no qualified pair.
9. **One valid story among several candidates:** display only the valid story; do not suppress it because unrelated candidates failed.
10. **No valid pairs:** display no news stories and explain that independent confirmation was not established.
11. **Freshness boundary:** an article outside the requested date/time window is rejected even if otherwise readable.
12. **Audit consistency:** counts in the user-facing log equal the structured diagnostics and final displayed stories.

## Release gates

- **Gate A — Static/unit:** JavaScript syntax checks and `node tests/sarathi-selftest.mjs` pass.
- **Gate B — News regression:** all deterministic scenarios above pass; no false-positive corroboration.
- **Gate C — Build:** Android APK build and required manifest/web-file checks pass.
- **Gate D — Live smoke:** deployed Worker health and a real app request succeed.
- **Gate E — Manual acceptance:** a tester inspects one valid pair and one deliberately invalid pair; confirms that the app displays only the valid pair and its audit is accurate.

## Result recording

For each run record: commit SHA, test group/scenario ID, environment, UTC/IST timestamp, expected result, actual result, pass/fail, error or rejection code, and relevant request/run ID. Never record secrets, passwords, access tokens, or private user data.

**Release rule:** all gates must pass on the exact commit being released. A successful APK build alone is not a release approval. A live news result is a pass only when both original article pages were opened, their bodies were read, and the event/fact comparison passed.
