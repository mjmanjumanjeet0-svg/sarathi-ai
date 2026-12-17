import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

// Load the exact Worker source without changing its Cloudflare module format.
const source = await readFile(new URL("../worker.js", import.meta.url), "utf8");
const appSource = await readFile(new URL("../app.js", import.meta.url), "utf8");

// Publisher titles may contain nested HTML entities after RSS/page extraction.
const cleanTextStart = source.indexOf("function cleanText(value) {");
const cleanTextEnd = source.indexOf("\n}", cleanTextStart);
assert.ok(cleanTextStart >= 0 && cleanTextEnd > cleanTextStart, "cleanText helper must exist");
const cleanNewsText = new Function(source.slice(cleanTextStart, cleanTextEnd + 2) + "\nreturn cleanText;")();
assert.equal(cleanNewsText("West Bengal &#x27;Paschimbanga&#x27;"), "West Bengal 'Paschimbanga'", "numeric HTML entities must decode");
assert.equal(cleanNewsText("West Bengal &amp;#x27;Paschimbanga&amp;#x27;"), "West Bengal 'Paschimbanga'", "nested HTML entities must decode fully");
assert.equal(cleanNewsText("A &amp; B"), "A & B", "ordinary escaped ampersands must remain readable");

// Android WebView may attach X-Requested-With to cross-origin requests; allow it in CORS preflight.
assert.match(source, /"Access-Control-Allow-Headers": "Content-Type, Authorization, X-Requested-With"/,
  "Worker CORS must allow Android WebView X-Requested-With preflight header");

// Strict Hindi source-confirmation prompts must be recognized by the UI too.
const strictUiPrompt = "आज भारत की 2 ताज़ा खबरें खोजो। हर खबर के लिए कम-से-कम दो अलग-अलग समाचार संस्थानों के मूल लेखों में उसी घटना और उन्हीं मुख्य तथ्यों का मिलान करो। असंबंधित खबर, RSS शीर्षक या खोज-स्निपेट को पुष्टि मत मानना। दोनों मूल लेखों के पेज खोलकर पढ़ो। पूरा तकनीकी लॉग दिखाओ।";
const strictUiDetector = /(?:दो|2|two)\s*(?:[-–—]\s*)?(?:अलग|स्वतंत्र|independent)(?:\s*[-–—]\s*(?:अलग|स्वतंत्र))?\s*(?:समाचार\s*)?(?:संस्थान(?:ों)?|प्रकाशक(?:ों)?|स्रोत(?:ों)?|मीडिया|अखबार|sources?|reports?)/i;
assert.equal(strictUiDetector.test(strictUiPrompt), true,
  "UI strict-mode detector must recognize कम-से-कम दो अलग-अलग समाचार संस्थानों");
assert.match(appSource, /data\.newsExecutionDiagnostics && typeof data\.newsExecutionDiagnostics === "object"/,
  "UI strict-mode gate must recognize execution diagnostics as well as cross-check diagnostics");
assert.match(appSource, /initialFilterReasonCounts \|\| \{\}/,
  "empty-news UI audit must show grouped initial-filter rejection reasons");
assert.match(appSource, /diagnostics\.initialFilterCandidateAudit\?\.length/,
  "empty-news UI audit must show per-candidate filter decisions");
assert.match(appSource, /diagnostics\.candidateDiscoveryLog\?\.length/,
  "empty-news UI audit must show provider candidate URLs while marking them unverified");
assert.ok(appSource.includes('const normalizedRaw = String(raw || "").replace(/\\\\n/g, "\\n")'),
  "UI must convert escaped newline sequences from Worker responses into real line breaks");
assert.match(appSource, /function formatAuditUrl\(value\)/,
  "strict audit URLs must pass through the URL cleanup helper");
assert.match(appSource, /data\.sources = \[\];/,
  "UI must suppress all fallback source links for strict confirmation requests");
assert.ok(source.includes("const matchedPrimary = fetched ? baseItems.find(primary"), "secondary audit must use accepted primary stories only");

// Strict-news diagnostic sections must use real line breaks, not visible \\n text.
const strictUiLogStart = appSource.indexOf("if (requiresIndependentConfirmation && qualifiedPairCount <= 0 && !strictNewsDisplay.sources.length) {");
const strictUiLogEnd = appSource.indexOf("data.sources = [];", strictUiLogStart);
assert.ok(strictUiLogStart >= 0 && strictUiLogEnd > strictUiLogStart,
  "strict confirmation UI log section must exist");
assert.equal(appSource.slice(strictUiLogStart, strictUiLogEnd).includes('"\\\\n'), false,
  "strict confirmation UI log must not emit literal backslash-n separators");
assert.equal(appSource.slice(strictUiLogStart, appSource.indexOf("      } else {", strictUiLogStart)).includes('"\\\\n\\\\nमूल लेख पेज जाँच:'), false,
  "strict page-audit log must use real line breaks");
assert.equal(appSource.slice(strictUiLogStart, appSource.indexOf("      } else {", strictUiLogStart)).includes('"\\\\n\\\\nसबसे नज़दीकी घटना-मिलान'), false,
  "strict event-match log must use real line breaks");
const strictWorkerLogStart = source.indexOf("const strictNoCorroborationReply =");
const strictWorkerLogEnd = source.indexOf("console.info(\"Strict news request stopped", strictWorkerLogStart);
assert.ok(strictWorkerLogStart >= 0 && strictWorkerLogEnd > strictWorkerLogStart,
  "strict no-corroboration Worker reply section must exist");
assert.equal(source.slice(strictWorkerLogStart, strictWorkerLogEnd).includes('"\\\\n'), false,
  "strict Worker diagnostic reply must not emit literal backslash-n separators");

// Secondary fetch ranking must require event-specific anchors rather than generic shared words.
const secondaryRankStart = source.indexOf("function rankNewsCrossCheckCandidates(");
const secondaryRankEnd = source.indexOf("\nfunction buildNewsCrossCheckQueries", secondaryRankStart);
assert.ok(secondaryRankStart >= 0 && secondaryRankEnd > secondaryRankStart,
  "secondary candidate ranking helper must exist");
const secondaryRankSource = source.slice(secondaryRankStart, secondaryRankEnd);
assert.match(secondaryRankSource, /\(\(entry\.distinctiveTitle >= 1 && entry\.distinctivePrimaryMatchCount === 1\) \|\|\s*sameBjpFiveStateAppointment\(entry\.matchedPrimary, entry\.item\)\)/, "one distinctive anchor tied to exactly one primary may enter bounded discovery; cross-primary mixes stay rejected");
assert.match(secondaryRankSource, /token\.length >= 5/);
assert.match(secondaryRankSource, /broadEvidenceTerms/);
assert.match(secondaryRankSource, /"congress", "train", "trains", "station", "stations"/);
assert.match(secondaryRankSource, /"visit", "visited", "message", "leader", "leaders"/);
assert.match(source, /secondaryCandidateAudit: \[\.\.\.new Map\(\[/);
assert.ok(source.includes("const assignedPrimary = baseItems.find(candidatePrimary"), "audit assignment must use accepted primaries");
assert.ok(source.includes("const matchedPrimary = fetched ? baseItems.find(primary"), "per-primary audit must use accepted primaries");
assert.match(secondaryRankSource, /"bjp", "congress", "train", "trains", "station", "stations".*"demand", "action", "session", "members"/);
assert.match(secondaryRankSource, /!entry\.duplicatePrimaryUrl/);
assert.match(secondaryRankSource, /entry\.matchedPrimary/);
// Both the Worker root and the documented /health path expose the public health check.
assert.ok(source.includes('(url.pathname === "/" || url.pathname === "" || url.pathname === "/health")'), "GET and HEAD health check must be available at /health as well as root");

// Groq reasoning controls are model-specific: GPT-OSS rejects reasoning_format.
assert.match(source, /model\.startsWith\("openai\/gpt-oss-"\)[\s\S]*include_reasoning: false[\s\S]*reasoning_format: "hidden"/, "GPT-OSS must use include_reasoning=false while non-GPT-OSS reasoning models use reasoning_format=hidden");
assert.match(source, /reasoning_effort: reasoningEffort/, "reasoning effort must remain enabled when requested");
 
// News redirect URL validation uses real URL inputs, not source-text assertions alone.
const newsRedirectHelpersStart = source.indexOf("function getNewsPublisherKey(");
const newsRedirectHelpersEnd = source.indexOf("\nfunction hasLikelySyndicatedCopy", newsRedirectHelpersStart);
if (!(newsRedirectHelpersStart >= 0 && newsRedirectHelpersEnd > newsRedirectHelpersStart)) {
  throw new Error("news redirect helper functions must exist");
}
const { isSafeNewsArticleRedirectUrl } = new Function(
  source.slice(newsRedirectHelpersStart, newsRedirectHelpersEnd) +
  "\nreturn { isSafeNewsArticleRedirectUrl };"
)();
for (const url of [
  "https://www.bbc.com/news/example",
  "https://bbc.co.uk/news/example",
  "https://bbc.com/news/canonical-host"
]) {
  const originalHost = new URL(url).hostname.toLowerCase().replace(/^www\./, "");
  assert.equal(isSafeNewsArticleRedirectUrl(url, originalHost), true, "same-host HTTPS URL should be allowed: " + url);
}
for (const url of [
  "http://bbc.com/news/example",
  "https://evil-example.com/news",
  "https://bbc.com.evil-example.com/news",
  "https://news.bbc.com/news/example",
  "https://evil.bbc.com/news/example",
  "https://user:pass@bbc.com/news",
  "https://bbc.com:8443/news",
  "https://127.0.0.1/news",
  "https://192.168.1.10/news",
  "https://10.0.0.1/news",
  "https://169.254.169.254/latest/meta-data/",
  "https://127.1/news",
  "https://2130706433/news",
  "https://0x7f000001/news",
  "https://[::ffff:127.0.0.1]/news",
  "https://[::1]/news",
  "https://localhost/news",
  "https://service.localhost/news",
  "https://printer.local/news"
]) {
  assert.equal(isSafeNewsArticleRedirectUrl(url, "bbc.com"), false, "unsafe or cross-publisher URL must be rejected: " + url);
}
assert.equal(isSafeNewsArticleRedirectUrl("https://bbc.com/news", ""), false,
  "redirect validation must fail closed when the original publisher is unknown");

// Natural Hindi requests for a full search + verification log must activate diagnostics.
const executionLogHelperStart = source.indexOf("function isNewsExecutionLogQuery(text) {");
const executionLogHelperEnd = source.indexOf("\n}\n", executionLogHelperStart) + 3;
assert.ok(executionLogHelperStart >= 0 && executionLogHelperEnd > executionLogHelperStart,
  "news execution-log detector must exist");
const isNewsExecutionLogQuery = new Function(source.slice(executionLogHelperStart, executionLogHelperEnd) + "\nreturn isNewsExecutionLogQuery;")();

assert.equal(isNewsExecutionLogQuery("आज भारत की 2 ताज़ा खबरें खोजो। पूरा तकनीकी खोज और सत्यापन लॉग भी दिखाना।"), true,
  "the user's natural Hindi request for the complete technical search and verification log must be recognized");

// For India news, retain trusted publishers during discovery; enforce geography
// only after the original article has been fetched and its text is available.
assert.match(source, /function filterRelevantSearchResults\(query, results, allowGlobalNews = false, requestedScope = "India", deferIndiaScopeCheck = false\)/,
  "news relevance filtering must support deferred India-scope checks");
assert.match(source, /!deferIndiaScopeCheck && !isIndiaFocusedNewsItem\(item\)/,
  "the initial discovery stage must be able to retain alternate headlines");
assert.match(source, /const readablePrimaryCandidates = enrichedPrimaryCandidates\.filter\(item =>[\s\S]{0,700}isNewsItemWithinRequestedScope\(item, requestedNewsScope \|\| "India"\)/,
  "strict primary candidates must pass geography validation using fetched article evidence");

// Empty-news diagnostics must distinguish relevance acceptance from later
// enrichment/freshness loss; never label the final empty array as relevance=0.
assert.match(source, /acceptedAfterRelevanceFilter: primarySearchRelevantResultCount[\s\S]{0,220}acceptedAfterEnrichmentAndFreshness: searchResults\.length[\s\S]{0,180}freshnessAndEnrichmentRemovedCount/,
  "empty-news diagnostics must report relevance and post-enrichment/freshness counts separately");

// Exa may pass relevance filtering but lose every candidate during article
// enrichment. In that case the free GDELT/RSS fallback must still run before
// freshness/event grouping, and its trigger must be explicit in diagnostics.
assert.match(source, /EXA_CANDIDATES_REMOVED_DURING_ENRICHMENT[\s\S]{0,500}postEnrichmentFallback[\s\S]{0,900}fallbackAuditSummary/,
  "empty post-enrichment news results must trigger and audit the free fallback");
assert.match(source, /!searchResults\.length[\s\S]{0,180}isCurrentNewsQuestion[\s\S]{0,220}search\.fallbackAttempted !== true[\s\S]{0,160}searchFreeNewsFallback/,
  "post-enrichment fallback must run only for empty current-news results and must not repeat an earlier fallback");

// Primary news pages must be opened, contain readable article evidence, and match the search headline.
assert.match(source, /const enrichedPrimaryCandidates = await enrichNewsArticleEvidence\(searchResults\.slice\(0, 6\), 6\)/,
  "strict news checks must inspect up to six primary candidates before selecting verification targets");
assert.match(source, /if \(requestsIndependentNewsConfirmation\(userText\)\)[\s\S]{0,500}seenPrimaryCandidateUrls[\s\S]{0,250}slice\(0, 20\)[\s\S]{0,180}else \{[\s\S]{0,100}groupNewsByEvent\(freshNewsCandidates\)/,
  "strict confirmation requests must preserve distinct publisher URLs before event grouping");
assert.match(source, /const readablePrimaryCandidates = enrichedPrimaryCandidates\.filter\(item =>[\s\S]{0,420}articleFetchStatus === "opened"[\s\S]{0,220}articleEvidence[\s\S]{0,180}pageTitle[\s\S]{0,180}!isNewsResultPageTitleMismatch\(item\)/,
  "primary news articles must be opened and have readable evidence and a matching publisher page title before display");
assert.match(source, /const originalPublisherCandidates = readablePrimaryCandidates\.filter\(item =>\s*!detectNewsWireAgency\(item\)\s*\)/,
  "wire-service copies must not occupy primary slots when original publisher articles are available");
assert.match(source, /originalPublisherCandidates\.length\s*\?\s*originalPublisherCandidates\s*:\s*readablePrimaryCandidates/,
  "when all readable primary candidates are wire copies, retain them only for the strict rejection explanation");
const primaryGateIndex = source.indexOf("searchResults = baseItems;");
const secondaryBranchIndex = source.indexOf("if (crossCandidates.length)", primaryGateIndex);
assert.ok(primaryGateIndex >= 0 && secondaryBranchIndex > primaryGateIndex,
  "primary page validation must filter the final list even when no secondary candidates are found");
const titleMismatchHelpersStart = source.indexOf("function newsTitleTokens(");
const titleMismatchHelpersEnd = source.indexOf("\nfunction hasHeadlineSummaryTopicConflict(", titleMismatchHelpersStart);
assert.ok(titleMismatchHelpersStart >= 0 && titleMismatchHelpersEnd > titleMismatchHelpersStart,
  "news headline/page-title matching helpers must exist");
const { isNewsResultPageTitleMismatch } = new Function(
  "cleanText",
  source.slice(titleMismatchHelpersStart, titleMismatchHelpersEnd) +
  "\nreturn { isNewsResultPageTitleMismatch };"
)(value => String(value ?? "").replace(/\\s+/g, " ").trim());
assert.equal(isNewsResultPageTitleMismatch({
  title: "At Tamil Nadu temple, PM Modi questions lamp row, slams Congress over Delimitation",
  pageTitle: "At Tamil Nadu temple, PM Modi questions lamp row, slams Congress over Delimitation | The Indian Express"
}), false, "matching original publisher title must pass");
assert.equal(isNewsResultPageTitleMismatch({
  title: "Aerial flower shower and prayers at the foothills: Inside PM Modi's visit to Madurai",
  pageTitle: "SpiceJet auditors flag survival risks"
}), true, "unrelated page title must fail closed");
assert.equal(isNewsResultPageTitleMismatch({ title: "A headline with no page title", pageTitle: "" }), false,
  "missing page title is handled by the mandatory pageTitle gate in the primary pipeline");

// Literary, religious-text and philosophy accuracy safeguards.
for (const rule of [
  "साहित्यिक, धार्मिक और दार्शनिक पुस्तकों के नाम",
  "प्रवचन-संकलन और स्वयं लिखी पुस्तक में अंतर रखो",
  "The Book of ...",
  "संभोग से समाधि की ओर",
  "वाल्मीकि रामायण का सुंदरकाण्ड",
  "रामचरितमानस का सुंदरकाण्ड",
  "तीन गुण सत्त्व, रजस् और तमस् हैं",
  "मोह स्वयं इन तीन गुणों में से एक नहीं है"
]) {
  assert.ok(source.includes(rule), "system prompt must include literary/philosophy accuracy rule: " + rule);
}

 
// Deterministic arithmetic, discount and India-date regression tests.
function extractWorkerFunction(name, nextName) {
  const start = source.indexOf("function " + name + "(");
  const end = source.indexOf("\nfunction " + nextName + "(", start);
  if (!(start >= 0 && end > start)) throw new Error(name + " must exist in the Worker");
  return new Function(source.slice(start, end) + "\nreturn " + name + ";")();
}
const solveDiscountQuestion = extractWorkerFunction("solveDiscountQuestion", "solveBasicArithmetic");
const solveBasicArithmetic = extractWorkerFunction("solveBasicArithmetic", "isDateQuestion");
const isDateQuestion = (() => {
  const start = source.indexOf("function isDateQuestion(");
  const end = source.indexOf("\nfunction explicitlyRequestsWebSearch(", start);
  if (!(start >= 0 && end > start)) throw new Error("isDateQuestion must exist in the Worker");
  return new Function(source.slice(start, end) + "\nreturn isDateQuestion;")();
})();

const discountAnswer = solveDiscountQuestion("₹800 की वस्तु पर 25% छूट कितनी होगी?");
assert.match(discountAnswer || "", /मूल कीमत: ₹800/, "discount answer must preserve the original price");
assert.match(discountAnswer || "", /छूट: 25% = ₹200/, "25 percent discount on 800 must be 200");
assert.match(discountAnswer || "", /अंतिम कीमत: ₹600/, "discounted price must be 600");
assert.equal(solveDiscountQuestion("₹800 पर 125% छूट"), null, "discount percentages above 100 must be rejected");
assert.equal(solveDiscountQuestion("आज मौसम कैसा है?"), null, "non-discount questions must not trigger discount calculation");

assert.deepEqual(solveBasicArithmetic("2 + 3 × 4"), { expression: "2+3*4", result: "14" },
  "multiplication must take precedence over addition");
assert.deepEqual(solveBasicArithmetic("10 ÷ 2 + 3"), { expression: "10/2+3", result: "8" },
  "division and addition must follow standard operator precedence");
assert.deepEqual(solveBasicArithmetic("12.5 × 2"), { expression: "12.5*2", result: "25" },
  "decimal arithmetic must be supported");
assert.equal(solveBasicArithmetic("10 ÷ 0"), null, "division by zero must be rejected");
assert.equal(solveBasicArithmetic("भारत की राजधानी क्या है?"), null, "ordinary factual questions must not be parsed as arithmetic");

for (const question of ["आज की तारीख क्या है?", "आज कौन-सा दिन है?", "वर्तमान तारीख बताइए", "What is today's date?"]) {
  assert.equal(isDateQuestion(question), true, "direct date/day question must be recognized: " + question);
}
for (const question of ["आज का दिन अच्छा बनाने के लिए क्या करूँ?", "आज मैं क्या पढ़ूँ?", "कल का मौसम कैसा रहेगा?"]) {
  assert.equal(isDateQuestion(question), false, "non-calendar question must not be treated as a date request: " + question);
}


// News roundup pages must not be treated as independently verified stories.
const digestTitleStart = source.indexOf("function isMultiTopicNewsDigestTitle(title) {");
const digestTitleEnd = source.indexOf("\nfunction isIndiaFocusedNewsItem", digestTitleStart);
assert.ok(digestTitleStart >= 0 && digestTitleEnd > digestTitleStart, "multi-topic news roundup filter must exist");
const isMultiTopicNewsDigestTitle = new Function("cleanText", source.slice(digestTitleStart, digestTitleEnd) + "\nreturn isMultiTopicNewsDigestTitle;")(value => String(value || "").replace(/\s+/g, " ").trim());
for (const title of [
  "News This Week (Nov 2-6): Government, markets and sport",
  "Weekly News Roundup: Government, markets and sport",
  "Top Headlines: Several unrelated developments",
  "Top news of the day December 6 2026 - The Hindu",
  "Today's Top News: Politics, economy and sport",
  "सप्ताह की प्रमुख खबरें: राजनीति, बाजार और खेल"
]) {
  assert.equal(isMultiTopicNewsDigestTitle(title), true, "multi-topic roundup must be rejected: " + title);
}
assert.equal(isMultiTopicNewsDigestTitle("Supreme Court issues important judgment in bail case"), false,
  "a single reported event must not be rejected as a roundup");
assert.ok(source.includes("const educationRequest =") &&
  source.includes("isEducationNewsQuery(query) && !isEducationNewsItem(item)"),
  "education relevance must be checked at final display and source-context boundaries");
assert.match(source, /if \(isMultiTopicNewsDigestTitle\(title\)\) return false/,
  "India-wide headline filtering must reject multi-topic roundups");

// Single-story requests must use singular wording and must not show a five-story shortfall.
assert.ok(source.includes('function formatCurrentNewsSummaryReply(rawReply, results, requireTwoSentences = false, requireFiveCategories = false, allowGlobalNews = false, requestedScope = "India", singleStoryRequest = false, newsQuery = "", requireNewsSummary = true) {'),
  "the news formatter must accept explicit single-story intent and optional summary validation");
assert.match(source, /const prefix = singleStoryRequest[\s\S]{0,100}\? "एक तारीख़-जाँची खबर:"/,
  "single-story requests must use singular wording");
assert.match(source, /const shortfall = !singleStoryRequest && count < 5/,
  "single-story requests must not display a five-story shortfall");
assert.equal((source.split('isGlobalNewsQuery(userText), requestedNewsScope || "India", isSingleRequestedNewsStory(userText), userText, !isHeadlineTranslationOnlyRequest(userText))').length - 1), 2,
  "both first-pass and repair summaries must receive headline-only intent");

// News summaries must bind model entry 1..N to the same post-deduped
// source order supplied by buildCompactNewsSourceContext. Pre-dedupe indices
// are unsafe because a removed duplicate would shift all subsequent stories.
assert.doesNotMatch(source, /_newsReplySourceIndex/,
  "news formatter must not reuse raw search-result indices after deduplication");
assert.match(source, /const entry = entries\.get\(index \+ 1\);/,
  "each generated story must map to its final displayed source position");
assert.match(source, /enrichNewsArticleEvidence\(crossCandidates, 12\)/,
  "independent-source recovery must inspect a broader bounded RSS candidate set");
assert.ok(source.includes("हर प्रविष्टि का number उसी क्रमांक वाले स्रोत से ही जुड़ा है") &&
  source.includes("क्रम बदलना, दो स्रोतों की सामग्री मिलाना या किसी दूसरी खबर का शीर्षक यहाँ लगाना निषिद्ध है"),
  "news repair prompt must explicitly forbid cross-wiring story numbers and source articles");
assert.match(source, /दूसरे प्रकाशक की योग्य संबंधित रिपोर्ट नहीं मिली[\s\S]{0,100}खबर अपुष्ट/,
  "a missing qualified second publisher must remain explicitly unconfirmed");

// A headline copied from another source must never pass merely because
// the model returned it in English; the final summary path requires Hindi.
const untranslatedHelperStart = source.indexOf("function hasUntranslatedEnglishHeadline(");
const untranslatedHelperEnd = source.indexOf("\nfunction hasMixedScriptToken(", untranslatedHelperStart);
if (!(untranslatedHelperStart >= 0 && untranslatedHelperEnd > untranslatedHelperStart)) {
  throw new Error("hasUntranslatedEnglishHeadline must exist in the Worker");
}
const hasUntranslatedEnglishHeadlineTest = new Function(
  source.slice(untranslatedHelperStart, untranslatedHelperEnd) + "\nreturn hasUntranslatedEnglishHeadline;"
)();
assert.equal(hasUntranslatedEnglishHeadlineTest(
  "21 of 52 banks disburse no education loans under PM Vidyalakshmi scheme",
  "Foreign investors fret over onerous disclosure rules"
), true, "an English headline cross-wired from another article must be rejected");
assert.equal(hasUntranslatedEnglishHeadlineTest(
  "बैंकों ने शिक्षा ऋण योजना के तहत ऋण वितरित नहीं किए",
  "21 of 52 banks disburse no education loans under PM Vidyalakshmi scheme"
), false, "a Hindi headline must not be rejected solely because its source is English");

// Cross-language story binding: a translated Hindi headline must still match
// the distinctive event anchors in the exact English source article.
const anchorHelperStart = source.indexOf("function hasNewsHeadlineAnchorMismatch(");
const anchorHelperEnd = source.indexOf("\nfunction hasUnsupportedNewsHeadlineMix(", anchorHelperStart);
if (!(anchorHelperStart >= 0 && anchorHelperEnd > anchorHelperStart)) throw new Error("hasNewsHeadlineAnchorMismatch must exist in the Worker");
const hasNewsHeadlineAnchorMismatchTest = new Function(source.slice(anchorHelperStart, anchorHelperEnd) + "\nreturn hasNewsHeadlineAnchorMismatch;")();
assert.equal(hasNewsHeadlineAnchorMismatchTest(
  "52 में से 21 बैंकों ने पीएम विद्यालक्ष्मी योजना के तहत शिक्षा ऋण नहीं दिया",
  "Foreign investors fret over onerous disclosure rules"
), true, "a translated education-loan headline must not be attached to a foreign-investor disclosure article");
assert.equal(hasNewsHeadlineAnchorMismatchTest(
  "विदेशी निवेशक कठोर प्रकटीकरण नियमों से चिंतित",
  "Foreign investors fret over onerous disclosure rules"
), false, "the correct Hindi translation must match its source event anchors");
assert.equal(hasNewsHeadlineAnchorMismatchTest(
  "भारतीय तेल निगम तमिलनाडु में हरित अमोनिया परियोजना स्थापित करेगा",
  "Indian Oil in talks with foreign customers to sell green ammonia from Tamil Nadu unit"
), false, "a green-ammonia headline must match the Indian Oil source");
assert.equal(hasNewsHeadlineAnchorMismatchTest(
  "विदेशी निवेशक प्रकटीकरण नियमों से चिंतित",
  "Indian Oil in talks with foreign customers to sell green ammonia from Tamil Nadu unit"
), true, "a foreign-investor headline must not be attached to an Indian Oil green-ammonia article");

// Numeric evidence validation must normalize both international and Indian digit grouping.
const numericHelperStart = source.indexOf("function hasUnsupportedNumericClaim(");
const numericHelperEnd = source.indexOf("\nfunction hasUntranslatedEnglishHeadline(", numericHelperStart);
if (!(numericHelperStart >= 0 && numericHelperEnd > numericHelperStart)) throw new Error("hasUnsupportedNumericClaimGroupingTest must exist in the Worker");
const hasUnsupportedNumericClaimGroupingTest = new Function(source.slice(numericHelperStart, numericHelperEnd) + "\nreturn hasUnsupportedNumericClaim;")();
assert.deepEqual(hasUnsupportedNumericClaimGroupingTest("परियोजना 5,00,000 टन प्रति वर्ष", "plant capacity 500,000 tonnes per annum", true), [], "Indian and international thousands grouping must compare as the same number");
assert.deepEqual(hasUnsupportedNumericClaimGroupingTest("परियोजना 500,000 टन प्रति वर्ष", "plant capacity 5,00,000 tonnes per annum", true), [], "international and Indian thousands grouping must compare as the same number");
assert.deepEqual(hasUnsupportedNumericClaimGroupingTest("परियोजना 5,00,000 टन प्रति वर्ष", "plant capacity 400,000 tonnes per annum", true), ["500000"], "different numeric claims must still be rejected");
assert.deepEqual(hasUnsupportedNumericClaimGroupingTest("परियोजना 5 लाख टन प्रति वर्ष", "plant capacity 500,000 tonnes per annum", true), [], "Hindi lakh quantities must normalize to the equivalent international numeric value");
assert.deepEqual(hasUnsupportedNumericClaimGroupingTest("परियोजना 500,000 tonnes", "plant capacity 5 lakh tonnes", true), [], "source-side lakh quantities must normalize to the same numeric value");
assert.deepEqual(hasUnsupportedNumericClaimGroupingTest("परियोजना 10,071 करोड़ रुपये", "project cost ₹10,071 crore", true), [], "crore amounts must normalize consistently across Hindi and English");
assert.match(source, /if \(claimsCause && !sourceExplicitlyStatesCause\) \{[\s\S]{0,180}addRejectedEvidenceDetail\("unsupportedCause"\)/, "unsupported-cause rejections must include bounded diagnostic evidence");

// News JSON parser may recover a valid object wrapped in non-JSON model preamble,
// but must not loosen validation for malformed JSON or reorder stories.
assert.match(source, /const firstObject = jsonText\.indexOf\("\{"\);[\s\S]{0,450}const embeddedObject = jsonText\.slice\(firstObject, lastObject \+ 1\)/,
  "news parser must recover valid JSON surrounded by harmless preamble/trailing text");
assert.match(source, /const structuredStories = Array\.isArray\(structured\) \? structured[\s\S]{0,900}Array\.isArray\(structured\?\.data\?\.stories\)/,
  "news formatter must accept top-level story arrays and common wrapped stories arrays");
assert.match(source, /story\?\.headline \|\| story\?\.title \|\| story\?\.हेडलाइन/,
  "news formatter must accept equivalent headline/title field names");
assert.match(source, /const rawNumber = story\?\.number \?\? story\?\.index \?\? story\?\.क्रमांक/,
  "news formatter must preserve explicit story numbers instead of silently replacing invalid values");
assert.match(source, /rawNumber === undefined \|\| rawNumber === null \|\| rawNumber === ""[\s\S]{0,180}\? NaN : Number/,
  "structured news entries must never infer missing source numbers from array position");
assert.ok(source.includes("const seenStoryNumbers = new Set();"),
  "structured news parser must track story numbers to detect duplicates");
assert.ok(source.includes("seenStoryNumbers.has(number)"),
  "duplicate story numbers must be rejected");
assert.ok(source.includes("parserInput = normalizedStories.every(Boolean) ? normalizedStories.join"),
  "missing, duplicate, or out-of-range story numbers must fail closed rather than cross-wire source articles");
assert.match(source, /for \(const candidate of jsonCandidates\)[\s\S]{0,250}structured = JSON\.parse\(candidate\)/,
  "news parser must try the strict full response first and only then the embedded JSON object");

// News JSON repair must preserve exact story-to-source ordering.
const normalizeNewsSummaryRepairText = (() => {
  const start = source.indexOf("function normalizeNewsSummaryRepairText(");
  const end = source.indexOf("\nfunction hasKnownContradictedNewsFact(", start);
  if (!(start >= 0 && end > start)) throw new Error("normalizeNewsSummaryRepairText must exist in the Worker");
  return new Function("cleanText", source.slice(start, end) + "\nreturn normalizeNewsSummaryRepairText;")(
    value => String(value ?? "").trim()
  );
})();
const validNewsJson = JSON.stringify({ stories: [
  { number: 1, category: "सरकार", headline: "सरकार ने नई नीति बताई", summary: "स्रोत में नीति का उल्लेख है। विवरण भी दिया गया है।" },
  { number: 2, category: "विज्ञान", headline: "वैज्ञानिकों ने अध्ययन जारी किया", summary: "अध्ययन का उल्लेख है। शोधकर्ता निष्कर्ष बता रहे हैं।" }
] });
assert.match(normalizeNewsSummaryRepairText(validNewsJson), /खबर 1 \(सरकार\):/);
assert.match(normalizeNewsSummaryRepairText(validNewsJson), /खबर 2 \(विज्ञान\):/);
const malformedNewsJson = JSON.stringify({ stories: [
  { number: 1, headline: "पहली खबर", summary: "पहला सार। दूसरा वाक्य।" },
  { number: 3, headline: "तीसरी खबर", summary: "तीसरा सार। दूसरा वाक्य।" }
] });
assert.equal(normalizeNewsSummaryRepairText(malformedNewsJson), malformedNewsJson,
  "out-of-order JSON story must not be silently skipped and remap later summaries to other sources");
const missingNewsSummaryJson = JSON.stringify({ stories: [
  { number: 1, headline: "पहली खबर", summary: "पहला सार। दूसरा वाक्य।" },
  { number: 2, headline: "दूसरी खबर", summary: "" }
] });
assert.equal(normalizeNewsSummaryRepairText(missingNewsSummaryJson), missingNewsSummaryJson,
  "incomplete JSON story must invalidate the candidate rather than return a partial digest");
assert.match(normalizeNewsSummaryRepairText(missingNewsSummaryJson, false), /खबर 1: पहली खबर[\s\S]*खबर 2: दूसरी खबर/,
  "headline-only translation requests must accept ordered stories even when no summary was requested");
assert.doesNotMatch(normalizeNewsSummaryRepairText(missingNewsSummaryJson, false), /सार: $/,
  "headline-only normalization must not create an empty summary line");

const isSarathiCreatorQuestion = (() => {
  const start = source.indexOf("function isSarathiCreatorQuestion(");
  const end = source.indexOf("\nfunction isIndiaCapitalQuestion(", start);
  if (!(start >= 0 && end > start)) throw new Error("isSarathiCreatorQuestion must exist in the Worker");
  return new Function(source.slice(start, end) + "\nreturn isSarathiCreatorQuestion;")();
})();
for (const question of [
  "सारथी AI किसने बनाया?",
  "इस ऐप को किसने बनाया?",
  "तुम्हें किसने बनाया?",
  "Who made Sarathi AI?",
  "Who created you?"
]) {
  assert.equal(isSarathiCreatorQuestion(question), true, "Sarathi creator question must be recognized: " + question);
}
for (const question of [
  "ताजमहल किसने बनाया?",
  "कुतुब मीनार किसने बनाई?",
  "Who built the Eiffel Tower?",
  "यह पुल किसने बनाया?",
  "तुम्हारा घर किसने बनाया?",
  "आपका स्कूल किसने बनाया?",
  "किसी कंपनी का निर्माता कौन है?"
]) {
  assert.equal(isSarathiCreatorQuestion(question), false, "unrelated creator question must not trigger Sarathi identity answer: " + question);
}

const isIndiaCapitalQuestion = (() => {
  const start = source.indexOf("function isIndiaCapitalQuestion(");
  const end = source.indexOf("\nfunction isDateQuestion(", start);
  if (!(start >= 0 && end > start)) throw new Error("isIndiaCapitalQuestion must exist in the Worker");
  return new Function(source.slice(start, end) + "\nreturn isIndiaCapitalQuestion;")();
})();
for (const question of [
  "भारत की राजधानी क्या है?",
  "भारत की राजधानी कहाँ है?",
  "भारत की राजधानी बताओ",
  "राजधानी भारत की क्या है?",
  "What is the capital of India?",
  "Where is the capital of India?"
]) {
  assert.equal(isIndiaCapitalQuestion(question), true, "direct capital question must be recognized: " + question);
}
for (const question of [
  "भारत की राजधानी का मौसम कैसा है?",
  "भारत की राजधानी से जुड़ी खबरें बताओ",
  "भारत की राजधानी का इतिहास बताओ",
  "आज भारत की राजधानी में क्या हुआ?"
]) {
  assert.equal(isIndiaCapitalQuestion(question), false, "related but different question must not be answered with only the capital: " + question);
}


// Maa Kalaratri iconography regression tests.
const kalaratriBlockStart = source.indexOf("// Give a deterministic, verified answer for the common Navadurga Maa Kalaratri");
const kalaratriBlockEnd = source.indexOf("// Answer the standard Navadurga sequence locally", kalaratriBlockStart);
assert.ok(kalaratriBlockStart >= 0 && kalaratriBlockEnd > kalaratriBlockStart,
  "deterministic Kalaratri iconography handler must exist");
const kalaratriBlock = source.slice(kalaratriBlockStart, kalaratriBlockEnd);
assert.match(kalaratriBlock, /चार भुजाएँ होती हैं/,
  "Kalaratri answer must state that she has four arms");
assert.match(kalaratriBlock, /दाहिने हाथ अभय और वरद मुद्रा में होते हैं/,
  "Kalaratri right hands must be identified as abhaya and varada mudras");
assert.match(kalaratriBlock, /बाएँ हाथों में तलवार और लोहे का काँटा \(अंकुश\)/,
  "Kalaratri left hands must be identified as sword and iron hook");
assert.match(kalaratriBlock, /उनका वाहन गधा है/,
  "Kalaratri vehicle must be identified as a donkey");
assert.match(kalaratriBlock, /क्षेत्रीय चित्रणों में कुछ भिन्नता/,
  "Kalaratri answer must acknowledge regional iconographic variation");
assert.match(kalaratriBlock, /const kalaratriIconographyQuestion = \/कालरात्रि\/i/,
  "Kalaratri handler must be scoped to the four-arm question");

// Navadurga deterministic-answer regression tests.
const navadurgaBlockStart = source.indexOf("// Answer the standard Navadurga sequence locally with canonical Hindi spellings.");
const navadurgaBlockEnd = source.indexOf("const systemPrompt = `", navadurgaBlockStart);
assert.ok(navadurgaBlockStart >= 0 && navadurgaBlockEnd > navadurgaBlockStart,
  "deterministic Navadurga answer and contextual follow-up handlers must exist");
const navadurgaBlock = source.slice(navadurgaBlockStart, navadurgaBlockEnd);
for (const goddess of ["शैलपुत्री", "ब्रह्मचारिणी", "चंद्रघंटा", "कूष्माण्डा", "स्कंदमाता", "कात्यायनी", "कालरात्रि", "महागौरी", "सिद्धिदात्री"]) {
  assert.ok(navadurgaBlock.includes(goddess), `Navadurga sequence must include canonical name: ${goddess}`);
}
assert.match(navadurgaBlock, /सातवें दिन माँ कालरात्रि की पूजा की जाती है/,
  "the seventh Navadurga day must be Kalaratri");
assert.match(navadurgaBlock, /previousAssistantMessage[\s\S]*?role === "assistant"[\s\S]*?शैलपुत्री[\s\S]*?ब्रह्मचारिणी[\s\S]*?कालरात्रि/,
  "ordinal follow-up must be grounded in the previous assistant Navadurga list");
assert.match(navadurgaBlock, /asksFirstNavadurga[\s\S]*?previousAssistantMessage && asksFirstNavadurga/,
  "first-goddess follow-up must require both Navadurga context and an ordinal follow-up");
assert.match(navadurgaBlock, /पहली देवी माँ शैलपुत्री हैं/,
  "the first-goddess follow-up must resolve to Maa Shailputri");

assert.ok(appSource.includes('const isInlineNewsList = /(?:^|\\n)खबर\\s*1') && appSource.includes('replyText.includes("प्रकाशक:")') && appSource.includes('replyText.includes("प्रकाशित:")'), "inline Hindi news summaries must not render a duplicate source panel");
assert.match(appSource, /मूल लेख का सीधा लिंक\|मूल समाचार लिंक\|मूल लिंक\|सीधा लिंक/, "structured translation replies must preserve inline URLs labelled सीधा लिंक instead of stripping them");
const strictCountStart = appSource.indexOf("function getStrictVerifiedNewsPairCount(");
const strictCountEnd = appSource.indexOf("\nfunction ", strictCountStart);
assert.ok(strictCountStart >= 0 && strictCountEnd > strictCountStart,
  "strict verified news count helper must exist");
const getStrictVerifiedNewsPairCount = new Function(
  appSource.slice(strictCountStart, strictCountEnd) + "\nreturn getStrictVerifiedNewsPairCount;"
)();
assert.equal(getStrictVerifiedNewsPairCount({
  strictVerifiedPrimaryArticles: 1,
  qualifiedPrimaryArticles: 0,
  qualifiedPairs: 1
}), 1, "the final strict verified count must preserve one genuinely verified story");
assert.equal(getStrictVerifiedNewsPairCount({
  strictVerifiedPrimaryArticles: 0,
  qualifiedPrimaryArticles: 0,
  qualifiedPairs: 2
}), 2, "a stale zero strict counter must not hide positive final qualified-pair evidence");
assert.equal(getStrictVerifiedNewsPairCount({
  finalQualifiedPairUrls: [{ primaryUrl: "https://news18.com/story" }],
  qualifiedPairs: 0
}), 1, "final qualified pair URLs must be a fallback source of strict count");
assert.equal(getStrictVerifiedNewsPairCount({ qualifiedPrimaryArticles: 0, qualifiedPairs: 1 }), 1,
  "a legacy zero primary counter must not hide one final qualified pair");
assert.equal(getStrictVerifiedNewsPairCount({ qualifiedPrimaryArticles: 0, qualifiedPairs: 0 }), 0,
  "legacy zero counters must still suppress when no pair qualified");
assert.equal(getStrictVerifiedNewsPairCount({ qualifiedPairs: 1 }), 1,
  "legacy diagnostics must remain compatible when no final strict count exists");

const busyFallbackStart = appSource.indexOf("const hasNewsCrossCheckDiagnostics = Boolean(");
const busyFallbackEnd = appSource.indexOf("    // Recover a known truncated news-fallback prefix", busyFallbackStart);
assert.ok(busyFallbackStart >= 0 && busyFallbackEnd > busyFallbackStart, "provider-busy fallback must exist");
const busyFallback = appSource.slice(busyFallbackStart, busyFallbackEnd);
assert.match(busyFallback, /source\.title/, "news fallback must preserve the original publisher headline");
assert.match(busyFallback, /मूल शीर्षक \(स्रोत की भाषा में\)/, "news fallback must label original headlines as source-language text");
assert.match(busyFallback, /दूसरी रिपोर्ट मिलना अपने-आप स्वतंत्र संपादकीय पुष्टि साबित नहीं करता/, "news fallback must not imply independent-source verification");
assert.match(busyFallback, /nestedCrossCheckDiagnostics[\s\S]{0,450}Object\.keys\(nestedCrossCheckDiagnostics\)\.length[\s\S]{0,180}\?\s*nestedCrossCheckDiagnostics/, "strict diagnostics must merge top-level and nested Worker records without an empty nested object masking final pair counts");
assert.match(busyFallback, /स्वतंत्र पुष्टि योग्य जोड़ियाँ/, "strict unverified-news fallback must display the independent corroboration count");
assert.match(appSource, /data\.providerBusy !== true && data\.newsSummaryUnverified !== true && isCurrentNewsPrompt && !hasUsableInlineNewsUrl/, "unverified-news fallback must not append a second inline source list");
assert.match(appSource, /data\.newsSummaryUnverified === true/, "unverified-news fallback must use a distinct validation message and sanitize source labels");
assert.match(source, /newsSummaryUnverified: isCurrentNewsReply && !formattedNewsReply/, "Worker must mark current-news replies whose Hindi summaries fail validation");
assert.match(source, /मूल शीर्षक \(स्रोत की भाषा में\):[\s\S]*?इन परिणामों को दो स्वतंत्र स्रोतों से पुष्ट पाँच खबरें न मानें/, "failed Hindi summary validation must preserve original headlines while clearly withholding any two-source verification claim");
assert.match(source, /title: item\.title,/, "current-news source records must preserve the publisher's original headline");
assert.match(source, /corroboratingSources: getQualifiedNewsCorroborators\(item\)[\s\S]{0,260}\.map\(source => \(\{[\s\S]{0,220}publishedAt: source\.publishedAt/, "Worker API must preserve only qualified event-matched secondary article metadata");
assert.match(appSource, /const corroboratingSources = \[\][\s\S]{0,1800}accepted\.push\(\{[\s\S]{0,400}corroboratingSources/, "app source sanitization must retain safe nested secondary links");
assert.match(appSource, /updatedAt: String\(source\.updatedAt \|\| ""\)/,
  "primary source sanitization must retain publisher-verified update timestamps");
assert.match(appSource, /updatedAt: String\(secondary\.updatedAt \|\| ""\)/,
  "secondary source sanitization must retain publisher-verified update timestamps");
assert.match(appSource, /इसी खबर पर दूसरी रिपोर्ट[\s\S]{0,450}स्वतंत्र संपादकीय पुष्टि अलग से प्रमाणित नहीं/, "app must render secondary reports under their matching primary story without overstating independence");
assert.match(appSource, /स्वतंत्र दूसरा स्रोत उपलब्ध नहीं — इस खबर की दो-स्रोत पुष्टि नहीं हुई।/, "app must explicitly state when a story has no qualified second source");
assert.match(busyFallback, /ये जरूरी नहीं कि उतनी ही अलग खबरें हों/, "fallback must distinguish article results from unique news stories");
assert.match(busyFallback, /सीधे लिंक नीचे स्रोत सूची में साथ दिखेंगे/, "fallback must explain where the direct primary and secondary article links are rendered");
assert.match(busyFallback, /requiresIndependentConfirmation/, "display fallback must detect strict independent-confirmation requests");
assert.match(busyFallback, /if \(requiresIndependentConfirmation && qualifiedPairCount <= 0 && !strictNewsDisplay\.sources\.length\)[\s\S]{0,5000}data\.sources = \[\]/,
  "strict news fallback must clear unverified source cards so rejected headlines cannot leak into the UI");
assert.match(busyFallback, /qualifiedPairCount <= 0/,
  "app must preserve a Worker-formatted partial digest when at least one final qualified pair exists");
assert.match(busyFallback, /पर्याप्त स्वतंत्र पुष्टि और सत्यापन पूरा नहीं हुआ[\s\S]{0,100}कोई अपुष्ट खबर नहीं दिखाई गई/,
  "strict news fallback must show a no-unverified-news message instead of raw search results");
assert.match(busyFallback, /getStrictVerifiedNewsPairCount\(diagnostics\)/,
  "app must use the final strict verification count instead of ambiguous preliminary counters");
assert.match(busyFallback, /requiresIndependentConfirmation && qualifiedPairCount <= 0 && !strictNewsDisplay\.sources\.length/,
  "app must suppress only when no strictly qualified news pair exists");
assert.match(source, /if \(requestsIndependentNewsConfirmation\(userText\)\) \{[\s\S]{0,500}searchResults = finalQualifiedItems/,
  "strict news requests must pass only final page-verified independently corroborated primary stories to the formatter");
assert.match(source, /const claimsCause = .*test\(generatedText\)/, "news summaries must detect unsupported causal claims");
assert.match(source, /reason: "mixedScript"[\s\S]*?sourceTitle:[\s\S]*?headline:[\s\S]*?summary:/, "mixed-script rejections must log bounded public story details");
assert.match(source, /pricedLines\.some\(line => city\.re\.test\(line\)\)/, "city-specific bullion guard must reject foreign cities only on priced lines");
assert.match(source, /sourceExplicitlyStatesCause.*test\(sourceEvidence\)/, "causal claims must be backed by the same source");
const numericGuardStart = source.indexOf("function hasUnsupportedNumericClaim(");
const numericGuardEnd = source.indexOf("\nfunction hasMixedScriptToken", numericGuardStart);
assert.ok(numericGuardStart >= 0 && numericGuardEnd > numericGuardStart, "news numeric-claim validator must exist");
const hasUnsupportedNumericClaim = new Function(source.slice(numericGuardStart, numericGuardEnd) + "\nreturn hasUnsupportedNumericClaim;")();
assert.equal(hasUnsupportedNumericClaim("दोनों पक्षों ने अलग-अलग बयान दिए।", "दोनों पक्षों ने बयान दिए।"), false, "Hindi word 'दोनों' must not be mistaken for numeric two");
assert.equal(hasUnsupportedNumericClaim("दो पक्षों ने बयान दिए।", "पक्षों ने बयान दिए।"), true, "standalone unsupported Hindi number words must still be rejected");
assert.equal(hasUnsupportedNumericClaim("यह एक महत्वपूर्ण फैसला है।", "Supreme Court decision"), false, "the common Hindi article एक must not be mistaken for a numeric claim");
assert.equal(hasUnsupportedNumericClaim("This is one important decision.", "Supreme Court decision"), false, "the common English article one must not be mistaken for a numeric claim");
assert.equal(hasUnsupportedNumericClaim("नौकरी के नए अवसरों पर चर्चा हुई।", "रोजगार के अवसरों पर चर्चा हुई।"), false, "the prefix नौ inside नौकरी must not be mistaken for numeric nine");
assert.equal(hasUnsupportedNumericClaim("नौ लोगों ने याचिका दायर की।", "लोगों ने याचिका दायर की।"), true, "standalone unsupported Hindi nine must still be rejected");
assert.equal(hasUnsupportedNumericClaim("चौदह लोगों ने याचिका दायर की।", "लोगों ने याचिका दायर की।"), true, "standalone unsupported Hindi fourteen must be rejected");
assert.equal(hasUnsupportedNumericClaim("Fourteen people filed a petition.", "People filed a petition."), true, "standalone unsupported English fourteen must be rejected");
assert.equal(hasUnsupportedNumericClaim("चौदह लोगों ने याचिका दायर की।", "14 लोगों ने याचिका दायर की।"), false, "Hindi number words must match source Arabic numerals");
assert.equal(hasUnsupportedNumericClaim("Fourteen people filed a petition.", "14 people filed a petition."), false, "English number words must match source Arabic numerals");

assert.match(source, /स्रोत में न दिया कारण.*जिम्मेदार व्यक्ति/, "news prompt must forbid invented causes and responsibility");
assert.match(source, /प्रवेश की पुरानी तारीख.*आगे के प्रवास के लिए वीज़ा/, "immigration news summaries must distinguish past entry date from current visa requirement");
assert.match(source, /मौखिक उल्लेख.*जल्दी सूचीबद्ध करने पर सहमति.*याचिका स्वीकार/, "court news summaries must distinguish procedural listing from accepting a petition or deciding the case");
assert.match(source, /Prefer headline evidence; snippets may mention unrelated topics incidentally/, "news categories must prioritize headline evidence over incidental snippet mentions");
assert.match(source, /only the headline may assign a category/, "five-category classification must not fall back to incidental snippet keywords");
assert.match(source, /air quality\\|air pollution\\|pollution\\|weather\\|forecast\\|वायु गुणवत्ता\\|वायु प्रदूषण\\|प्रदूषण\\|मौसम\\|पूर्वानुमान/, "AQI and weather headlines must not be misclassified as science");
assert.match(source, /stocks\? in news\\|stocks\? to watch\\|shares\? in focus\\|pre-market\\|market watch/, "generic stock watchlists must not fill the economy category");
assert.match(source, /const requireTwoSentenceNews = \/2\\s\*/, "two-sentence request detector must use real whitespace matching");
assert.match(source, /ठीक दो छोटे, सीधे हिंदी वाक्य/, "news prompt must request two sentences when the user explicitly asks for them");
const categoryStart = source.indexOf("function classifyRequestedNewsCategory(item) {");
const categoryEnd = source.indexOf("\nfunction selectNewsForRequestedCategories", categoryStart);
assert.ok(categoryStart >= 0 && categoryEnd > categoryStart, "news category classifier must exist");
const cleanTextForCategoryTest = value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim();
const classifyRequestedNewsCategory = new Function("cleanText", source.slice(categoryStart, categoryEnd) + "\nreturn classifyRequestedNewsCategory;")(cleanTextForCategoryTest);
assert.equal(classifyRequestedNewsCategory({ title: "Delhi's AQI ‘Very Poor’ for 4th day in a row, to be ‘Severe’ on Diwali weekend | Delhi News - The Indian Express" }), "", "Delhi AQI/pollution report must not fill science category");
assert.equal(classifyRequestedNewsCategory({ title: "Stocks in news: Bharti Airtel, LIC, Titan, ONGC and other shares" }), "", "generic stock watchlist must not fill economy category");
assert.equal(classifyRequestedNewsCategory({ title: "ISRO launches new earth observation satellite" }), "विज्ञान", "a genuine ISRO satellite launch must qualify as science");
assert.equal(classifyRequestedNewsCategory({ title: "CSIR researchers develop a new low-cost water purification material" }), "विज्ञान", "Indian CSIR research headlines must qualify as science");
assert.equal(classifyRequestedNewsCategory({ title: "Joint CSIR-UGC NET December 2026: NTA records 2.36 lakh registrations as application deadline extended" }), "", "CSIR-UGC NET exam registration notices must not fill the science category");
assert.equal(classifyRequestedNewsCategory({ title: "IISc team reports a breakthrough in quantum materials research" }), "विज्ञान", "Indian scientific institution and research headlines must qualify as science");
assert.equal(classifyRequestedNewsCategory({ title: "RBI keeps repo rate unchanged after policy review" }), "अर्थव्यवस्था", "an RBI rate decision must qualify as economy");
assert.equal(classifyRequestedNewsCategory({ title: "Supreme Court orders release in unlawful detention case" }), "अदालत", "a Supreme Court ruling must qualify as court");
const courtHelperStart = source.indexOf("function isCourtSearchDiagnosticsQuery(text) {");
const courtHelperEnd = source.indexOf("\nfunction classifyRequestedNewsCategory", courtHelperStart);
assert.ok(courtHelperStart >= 0 && courtHelperEnd > courtHelperStart, "focused court-news query helpers must exist");
const courtHelpers = new Function("isCurrentNewsQuery", "cleanText",
  source.slice(courtHelperStart, courtHelperEnd) + "\nreturn { isCourtSearchDiagnosticsQuery, isCourtOfficialSearchRequest, buildCourtSearchDiagnosticsUnavailableReply, isSpecificCourtNewsQuery, isSingleRequestedNewsStory, isSubstantiveCourtNewsItem };")(
    value => /(?:खबर|समाचार|news|court|कोर्ट|न्यायालय|अदालत)/i.test(String(value || "")),
    value => String(value || "").replace(/\s+/g, " ").trim()
  );
assert.equal(courtHelpers.isCourtSearchDiagnosticsQuery("पिछली अदालत-समाचार खोज का तकनीकी जाँच विवरण दो"), true,
  "a previous court-search diagnostics request must be detected before generic news search");
assert.equal(courtHelpers.isCourtSearchDiagnosticsQuery("पिछले 48 घंटों में सुप्रीम कोर्ट की एक खबर बताओ"), false,
  "a genuine recent court-news request must not be mistaken for a diagnostics request");
assert.equal(courtHelpers.isCourtSearchDiagnosticsQuery("पिछली अदालत-समाचार खोज में आधिकारिक रिकॉर्ड क्यों नहीं मिला, इसकी तकनीकी जाँच करो। इस बार सुप्रीम कोर्ट और हाई कोर्ट की आधिकारिक वेबसाइटों पर खोज का प्रयास करो।"), false,
  "a mixed diagnostics plus fresh official-site search request must not be short-circuited");
assert.equal(courtHelpers.isCourtOfficialSearchRequest("इस बार सुप्रीम कोर्ट और हाई कोर्ट की आधिकारिक वेबसाइटों पर खोज का प्रयास करो"), true,
  "an explicit official court website search request must be recognized");
assert.equal(courtHelpers.isSpecificCourtNewsQuery("पिछली अदालत-समाचार खोज में तकनीकी जाँच करो। इस बार सुप्रीम कोर्ट और हाई कोर्ट की आधिकारिक वेबसाइटों पर खोज का प्रयास करो।"), true,
  "a mixed court audit/search request must use the court-specific official-record search route");
assert.match(courtHelpers.buildCourtSearchDiagnosticsUnavailableReply(), /पिछली अदालत-समाचार खोज का तकनीकी लॉग.*उपलब्ध नहीं/,
  "missing prior execution logs must be disclosed instead of invented");
assert.match(source, /if \(isCourtSearchDiagnosticsQuery\(userText\)\)[\s\S]*?searchAttempted: false[\s\S]*?sources: \[\]/,
  "court diagnostics must return locally without starting a news search or attaching unrelated sources");
assert.equal(courtHelpers.isSpecificCourtNewsQuery("पिछले 48 घंटों में भारत के सुप्रीम कोर्ट की खबर बताओ"), true,
  "a focused recent Supreme Court query must use the court-only route");
assert.equal(courtHelpers.isSpecificCourtNewsQuery("पिछले 48 घंटों में भारत की पाँच महत्वपूर्ण खबरें सरकार अदालत विज्ञान खेल अर्थव्यवस्था से बताओ"), false,
  "the five-category digest must keep its existing route");
assert.equal(courtHelpers.isSingleRequestedNewsStory("पिछले 48 घंटों में भारत के सुप्रीम कोर्ट की एक महत्वपूर्ण खबर बताओ"), true,
  "a court query explicitly asking for one important story must request only one source");
assert.equal(courtHelpers.isSingleRequestedNewsStory("पिछले 48 घंटों में भारत के हाई कोर्ट की पाँच खबरें बताओ"), false,
  "a multi-story court query must retain its multiple results");
assert.equal(courtHelpers.isSubstantiveCourtNewsItem({ title: "Supreme Court orders release in unlawful detention case" }), true,
  "a substantive Supreme Court order must qualify");
assert.equal(courtHelpers.isSubstantiveCourtNewsItem({ title: "Bomb threat to Bombay High Court and BSE" }), false,
  "a threat mentioning a High Court must not qualify as judicial news");
const newsCountStart = source.indexOf("function formatHindiNewsCount(");
const newsCountEnd = source.indexOf("\nfunction formatCurrentNewsSummaryReply", newsCountStart);
assert.ok(newsCountStart >= 0 && newsCountEnd > newsCountStart, "Hindi news count and note helpers must exist");
const newsFormatHelpers = new Function(source.slice(newsCountStart, newsCountEnd) + "\nreturn { formatHindiNewsCount, buildNewsDigestNote };")();
assert.equal(newsFormatHelpers.formatHindiNewsCount(1), "आज 1 अलग, तारीख़-जाँची खबर मिली:", "one story must use singular Hindi grammar");
assert.equal(newsFormatHelpers.formatHindiNewsCount(3), "आज 3 अलग-अलग, तारीख़-जाँची खबरें मिलीं:", "multiple stories must use plural Hindi grammar");
assert.equal(newsFormatHelpers.formatHindiNewsCount(5), "आज की 5 अलग-अलग, तारीख़-जाँची खबरें:", "five stories must retain the full-digest heading");
const combinedNote = newsFormatHelpers.buildNewsDigestNote("अपुष्ट खबरें नहीं जोड़ी गईं।");
assert.equal((combinedNote.match(/ध्यान दें:/g) || []).length, 1, "digest must show one combined note heading");
assert.match(combinedNote, /लेख-अंश पर आधारित/);
assert.match(combinedNote, /अपुष्ट खबरें नहीं जोड़ी गईं/);

const headlineSummaryStart = source.indexOf("function hasHeadlineSummaryTopicConflict(");
const headlineSummaryEnd = source.indexOf("\nfunction hasUnsupportedNewsSummaryTopic", headlineSummaryStart);
assert.ok(headlineSummaryStart >= 0 && headlineSummaryEnd > headlineSummaryStart, "headline-summary topic consistency guard must exist");
const hasHeadlineSummaryTopicConflict = new Function(source.slice(headlineSummaryStart, headlineSummaryEnd) + "\nreturn hasHeadlineSummaryTopicConflict;")();
assert.equal(hasHeadlineSummaryTopicConflict("मुंबई में भीषण आग की खबर", "दिल्ली में वायु प्रदूषण बढ़ने की खबर है।", "Mumbai fire: blaze breaks out in Dongri"), true,
  "a pollution summary must not be attached to a fire headline and source link");
assert.equal(hasHeadlineSummaryTopicConflict("दिल्ली में वायु गुणवत्ता खराब", "प्रदूषण और धुंध से लोगों को परेशानी हुई।", "Delhi air quality worsens amid smog"), false,
  "a summary on the same topic as its headline must remain valid");
assert.equal(hasHeadlineSummaryTopicConflict("शेयर बाजार में गिरावट", "निफ्टी और सेंसेक्स में गिरावट दर्ज हुई।", "Indian stock market falls"), false,
  "valid market summaries must not be rejected");
assert.equal(hasHeadlineSummaryTopicConflict("इसरो ने नया उपग्रह मिशन घोषित किया", "अस्पतालों में नई चिकित्सा सुविधा शुरू हुई।", "ISRO announces new satellite mission"), true,
  "a health summary must not be attached to a science headline");
assert.equal(hasHeadlineSummaryTopicConflict("रेलवे ने नई ट्रेन सेवा शुरू की", "नई शिक्षा नीति पर चर्चा हुई।", "Railways launches new train service"), true,
  "an education summary must not be attached to a transport headline");
assert.equal(hasHeadlineSummaryTopicConflict("सरकार ने महंगाई पर कदम उठाया", "मुद्रास्फीति पर नई आर्थिक नीति घोषित हुई।", "Government announces inflation measures"), false,
  "related economy wording must remain valid when grounded in the source title");
assert.equal(hasHeadlineSummaryTopicConflict("आरबीआई का खाता एग्रीगेटर विस्तार छोटे व्यवसायों को ऋण में मदद कर सकता है", "डिजिटल ऋणदाता छोटे व्यवसायों को ऋण देने की क्षमता बढ़ने की उम्मीद कर रहे हैं।", "RBI account aggregator expansion may help small businesses cross loan approval hurdle"), false, "account-aggregator and small-business lending coverage is one finance topic");
assert.equal(hasHeadlineSummaryTopicConflict("विदेशी निवेशक कठोर प्रकटीकरण नियमों से चिंतित", "विदेशी पोर्टफोलियो निवेशक कर संधि लाभ के लिए नए दस्तावेजों की समीक्षा कर रहे हैं और सुप्रीम कोर्ट के मामले का संदर्भ देते हैं।", "Foreign investors fret over onerous disclosure rules"), false, "finance coverage may include relevant court-case context");
assert.equal(hasHeadlineSummaryTopicConflict("आरबीआई का खाता एग्रीगेटर विस्तार छोटे व्यवसायों को ऋण में मदद कर सकता है", "डिजिटल ऋणदाता छोटे व्यवसायों को ऋण देने की क्षमता बढ़ने की उम्मीद कर रहे हैं।", "RBI account aggregator expansion may help small businesses cross loan approval hurdle"), false, "account-aggregator and small-business lending coverage is one finance topic");
assert.equal(hasHeadlineSummaryTopicConflict("विदेशी निवेशक कठोर प्रकटीकरण नियमों से चिंतित", "विदेशी पोर्टफोलियो निवेशक कर संधि लाभ के लिए नए दस्तावेजों की समीक्षा कर रहे हैं।", "Foreign investors fret over onerous disclosure rules"), false, "foreign-investor disclosure and tax-treaty coverage is one finance topic");

const summaryTopicStart = source.indexOf("function hasUnsupportedNewsSummaryTopic(");
const summaryTopicEnd = source.indexOf("\nfunction isHistoricalResearchQuery", summaryTopicStart);
assert.ok(summaryTopicStart >= 0 && summaryTopicEnd > summaryTopicStart, "news summary topic grounding guard must exist");
const hasUnsupportedNewsSummaryTopic = new Function(source.slice(summaryTopicStart, summaryTopicEnd) + "\nreturn hasUnsupportedNewsSummaryTopic;")();
assert.equal(hasUnsupportedNewsSummaryTopic("डिजिटल ऋणदाता छोटे व्यवसायों को ऋण देने की क्षमता बढ़ने की उम्मीद कर रहे हैं।", "RBI account aggregator expansion; digital lenders expect improved lending to small businesses"), false, "finance summaries must be grounded when article evidence covers lending");
assert.equal(hasUnsupportedNewsSummaryTopic("विदेशी पोर्टफोलियो निवेशक कर संधि लाभ के लिए दस्तावेजों की समीक्षा कर रहे हैं।", "Foreign investors face new documentation requirements to claim tax treaty benefits"), false, "tax-treaty disclosure summaries must be grounded in matching evidence");
assert.equal(hasUnsupportedNewsSummaryTopic("दिल्ली में वायु प्रदूषण बढ़ा।", "RBI account aggregator expansion may help small businesses"), true, "finance evidence must not validate an unrelated pollution summary");

const locationGuardStart = source.indexOf("function hasUnsupportedNewsLocationClaim(");
const locationGuardEnd = source.indexOf("\nfunction hasUnsupportedNewsSummaryTopic", locationGuardStart);
assert.ok(locationGuardStart >= 0 && locationGuardEnd > locationGuardStart, "news location grounding guard must exist");
const hasUnsupportedNewsLocationClaim = new Function(source.slice(locationGuardStart, locationGuardEnd) + "\nreturn hasUnsupportedNewsLocationClaim;")();
assert.equal(hasUnsupportedNewsLocationClaim("पटना में घटना हुई।", "दिल्ली में घटना हुई।"), true,
  "a summary must not move a Delhi event to Patna");
assert.equal(hasUnsupportedNewsLocationClaim("बिहार में घटना हुई।", "पटना, बिहार में घटना हुई।"), false,
  "a broader location already supported by the article must remain valid");
assert.equal(hasUnsupportedNewsLocationClaim("घटना में प्रशासन ने कार्रवाई की।", "दिल्ली में प्रशासन ने कार्रवाई की।"), false,
  "a summary without an extra named place must not be rejected");
assert.equal(hasUnsupportedNewsLocationClaim("नेपाल में बैठक हुई।", "भारत में बैठक हुई।"), true,
  "a summary must not substitute a different country");
assert.equal(hasUnsupportedNewsLocationClaim("श्रीलंका के चेंगलपट्टू में बाघ दिखा।", "तमिलनाडु के चेंगलपट्टू में बाघ दिखा।"), true,
  "Sri Lanka must not be inserted into a Tamil Nadu story without source evidence");

const courtOutcomeStart = source.indexOf("function hasUnsupportedCourtDisposition(");
const courtOutcomeEnd = source.indexOf("\nfunction formatCurrentNewsSummaryReply", courtOutcomeStart);
assert.ok(courtOutcomeStart >= 0 && courtOutcomeEnd > courtOutcomeStart, "court disposition guard must exist");
const hasUnsupportedCourtDisposition = new Function("cleanText", source.slice(courtOutcomeStart, courtOutcomeEnd) + "\nreturn hasUnsupportedCourtDisposition;")(
  value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim()
);
assert.equal(hasUnsupportedCourtDisposition("मद्रास हाई कोर्ट ने याचिका खारिज कर दी", "Madras High Court closes plea to regulate gold loans"), true,
  "a summary must not turn a court's closure/disposal into dismissal");
assert.equal(hasUnsupportedCourtDisposition("मद्रास हाई कोर्ट ने याचिका बंद की", "Madras High Court closes plea to regulate gold loans"), false,
  "a summary may describe a closure when the source itself says the plea was closed");
assert.match(source, /function buildFiveCategoryNewsSearchQuery\(scope\)[\s\S]*courts and major legal decisions/,
  "five-category search must include a court and judiciary category");
assert.match(source, /isFiveCategoryNewsQuery\(userText\) \? buildFiveCategoryNewsSearchQuery\(requestedNewsScope\)/,
  "five-category search must receive the requested geographic scope");
assert.ok(source.includes('timeZone: "Asia/Kolkata"'), "news publication window must use the current India calendar day");
assert.match(source, /function isLast48HoursNewsQuery\(query\)/, "explicit rolling 48-hour requests must be detected");
assert.match(source, /if \(isLast48HoursNewsQuery\(query\)\) return now - 48 \* 60 \* 60 \* 1000;[\s\S]*if \(isYesterdayNewsQuery\(query\)\) return todayStart - 24 \* 60 \* 60 \* 1000;[\s\S]*return todayStart;/,
  "rolling 48-hour requests must use an exact 48-hour lower bound while other news stays India-day scoped");
assert.match(source, /filterFreshNewsResults\(searchResults, Date\.now\(\), userText\)/,
  "initial freshness filtering must receive the user's time window");
assert.match(source, /getNewsFreshnessStartTimestamp\(newsQuery, now\)/,
  "final summary validation must apply the requested freshness window");
assert.match(source, /!filterFreshNewsResults\(\[item\], now, newsQuery\)\.length/,
  "final news formatting must reapply the full query-specific freshness window, including yesterday-only upper bound");

assert.equal(classifyRequestedNewsCategory({ title: "Home Ministry announces new visa policy" }), "सरकार", "a ministry policy announcement must qualify as government");
assert.equal(classifyRequestedNewsCategory({ title: "Delhi govt urges citizens to burst only green crackers" }), "सरकार", "govt abbreviations must be classified as government, not left for an unrelated category");
assert.equal(classifyRequestedNewsCategory({ title: "PM Modi asks new NITI Aayog team to craft ideas to improve lives of India’s poorest" }), "सरकार", "NITI Aayog policy direction must be classified as government, not economy");
assert.match(source, /courts and major legal decisions/, "five-category search must deliberately seek recent court coverage");
assert.equal(classifyRequestedNewsCategory({ title: "Indian athlete Parvez Khan faces doping ban" }), "खेल", "an athlete doping story must qualify as sports");
assert.equal(classifyRequestedNewsCategory({ title: "Daily roundup of national headlines", snippet: "Sports officials and athletes discuss the latest tournament" }), "", "incidental sports terms in a snippet must not fill the sports category");

const selectStart = source.indexOf("function selectNewsForRequestedCategories(results, query) {");
const selectEnd = source.indexOf("\nfunction isCurrentNewsQuery", selectStart);
assert.ok(selectStart >= 0 && selectEnd > selectStart, "five-category selector must exist");
const isFiveCategoryNewsQuery = value => /(?:पाँच|पांच|5)[^\n]{0,45}?(?:खबर|समाचार|news)/i.test(value) &&
  ["सरकार","अर्थव्यवस्था","अदालत","विज्ञान","खेल"].every(word => value.includes(word));
const selectNewsForRequestedCategories = new Function("classifyRequestedNewsCategory", "cleanText", "isFiveCategoryNewsQuery",
  source.slice(selectStart, selectEnd) + "\nreturn selectNewsForRequestedCategories;")(
    classifyRequestedNewsCategory, cleanTextForCategoryTest, isFiveCategoryNewsQuery
  );
const categoryFixture = [
  { title: "Home Ministry announces new visa policy", url: "https://example.com/gov", requestedCategory: "खेल" },
  { title: "RBI keeps repo rate unchanged after policy review", url: "https://example.com/economy", requestedCategory: "सरकार" },
  { title: "Supreme Court orders release in unlawful detention case", url: "https://example.com/court", requestedCategory: "विज्ञान" },
  { title: "ISRO launches new earth observation satellite", url: "https://example.com/science", requestedCategory: "खेल" },
  { title: "Indian athlete faces doping ban", url: "https://example.com/sports", requestedCategory: "अदालत" },
  { title: "Daily roundup of national headlines", snippet: "Sports officials discuss tournament", url: "https://example.com/roundup", requestedCategory: "खेल" }
];
const fiveCategorySelection = selectNewsForRequestedCategories(categoryFixture,
  "आज भारत की पाँच ताज़ा खबरें: सरकार, अर्थव्यवस्था, अदालत, विज्ञान और खेल");
assert.deepEqual(fiveCategorySelection.map(item => item.requestedCategory),
  ["सरकार","अर्थव्यवस्था","अदालत","विज्ञान","खेल"],
  "selector must return exactly one headline-grounded item per requested category in requested order");
assert.deepEqual(fiveCategorySelection.map(item => item.url),
  ["https://example.com/gov","https://example.com/economy","https://example.com/court","https://example.com/science","https://example.com/sports"],
  "selector must ignore stale category metadata and snippet-only roundup matches");

const missingQueryStart = source.indexOf("function buildMissingCategoryNewsQueries(results, query) {");
const missingQueryEnd = source.indexOf("\nfunction selectNewsForRequestedCategories", missingQueryStart);
assert.ok(missingQueryStart >= 0 && missingQueryEnd > missingQueryStart, "missing-category search planner must exist");
const buildMissingCategoryNewsQueries = new Function("classifyRequestedNewsCategory", "isFiveCategoryNewsQuery",
  source.slice(missingQueryStart, missingQueryEnd) + "\nreturn buildMissingCategoryNewsQueries;")(
    classifyRequestedNewsCategory, isFiveCategoryNewsQuery
  );
assert.deepEqual(buildMissingCategoryNewsQueries(categoryFixture.slice(0, 2),
  "आज भारत की पाँच ताज़ा खबरें: सरकार, अर्थव्यवस्था, अदालत, विज्ञान और खेल").map(item => item.category),
  ["अदालत","विज्ञान","खेल"],
  "targeted discovery must search only the categories missing from the broad result set");
assert.deepEqual(buildMissingCategoryNewsQueries(fiveCategorySelection,
  "आज भारत की पाँच ताज़ा खबरें: सरकार, अर्थव्यवस्था, अदालत, विज्ञान और खेल"),
  [],
  "targeted discovery must not make extra searches when all five categories already exist");

const fiveStoryStart = source.indexOf("function isFiveStoryNewsQuery(text) {");
const fiveStoryEnd = source.indexOf("\nfunction buildBroadFiveNewsSearchQueries", fiveStoryStart);
assert.ok(fiveStoryStart >= 0 && fiveStoryEnd > fiveStoryStart, "generic five-story news detector must exist");
const isFiveStoryNewsQuery = new Function("isCurrentNewsQuery", "isFiveCategoryNewsQuery",
  source.slice(fiveStoryStart, fiveStoryEnd) + "\nreturn isFiveStoryNewsQuery;"
)(value => /आज.{0,60}(?:खबर|समाचार)/i.test(String(value || "")), isFiveCategoryNewsQuery);
assert.equal(isFiveStoryNewsQuery("आज की भारत की 5 ताज़ा खबरें खोजो।"), true,
  "a plain request for five fresh Indian stories must activate broad discovery");
assert.equal(isFiveStoryNewsQuery("आज भारत की 5 खबरें: सरकार, अर्थव्यवस्था, अदालत, विज्ञान और खेल"), false,
  "the existing explicit five-category route must remain separate");

const broadPlanStart = source.indexOf('function buildBroadFiveNewsSearchQueries(results, query, scope = "India")');
const broadPlanEnd = source.indexOf("\nfunction classifyRequestedNewsCategory", broadPlanStart);
assert.ok(broadPlanStart >= 0 && broadPlanEnd > broadPlanStart, "generic five-story targeted query planner must exist");
const buildBroadFiveNewsSearchQueries = new Function("cleanText", "isFiveStoryNewsQuery", "classifyRequestedNewsCategory",
  source.slice(broadPlanStart, broadPlanEnd) + "\nreturn buildBroadFiveNewsSearchQueries;"
)(cleanTextForCategoryTest, isFiveStoryNewsQuery, classifyRequestedNewsCategory);
const broadPlans = buildBroadFiveNewsSearchQueries([
  { title: "RBI hikes repo rate by 50 bps to 6%", url: "https://example.com/rbi" }
], "आज की भारत की 5 ताज़ा खबरें खोजो।", "India");
assert.deepEqual(broadPlans.map(item => item.category), ["सरकार","अदालत","विज्ञान","खेल"],
  "broad discovery must search topic areas missing from the first result set");
assert.ok(broadPlans.every(item => item.targetQuery.includes("India")),
  "broad discovery must retain the requested geographic scope");
assert.ok(source.includes("targetQuery: plan.targetQuery") && source.includes("maxRecords: 12"),
  "generic five-story recovery must use bounded free GDELT queries");
assert.ok(source.includes("validBroadCandidates = enrichedBroadCandidates.filter(item =>") && source.includes("filterFreshNewsResults([item], Date.now(), userText)"),
  "targeted stories must pass article-title and freshness verification before display");
assert.match(source, /async function searchInternet\(query, env, maxResults = null, searchOptions = \{\}/, "search must support scoped official-domain searches");
assert.match(source, /searchOptions\.news === false/, "official record searches must be able to bypass the news-only publisher filter");
assert.ok(source.indexOf("const courtOfficialSearch = isSpecificCourtNewsQuery") < source.indexOf("search = await searchInternet(searchQuery, env, null, { globalNews: globalNewsDigest, geographicScope: requestedNewsScope || \"India\" })"), "official court portals must be searched before newsroom results");
assert.match(source, /officialRecordStatus: "मिला"/, "only stories with a matched official record may enter the verified court-news digest");
assert.match(source, /आधिकारिक अदालत रिकॉर्ड: आधिकारिक पोर्टल की खोज में/, "missing official records must be disclosed in the user-facing digest");
assert.match(source, /previouslyUsedAssistantNewsUrls\(messages\)/, "previously surfaced court-news links must be excluded from repeat results");
assert.match(source, /पिछले उत्तर में दी गई अदालत की खबर को दोहराने के बजाय/, "if no new court story is found, Sarathi must say so instead of repeating one");

const courtRecordHelpersStart = source.indexOf("const OFFICIAL_INDIAN_COURT_DOMAINS =");
const courtRecordHelpersEnd = source.indexOf("function isSubstantiveCourtNewsItem(item)", courtRecordHelpersStart);
assert.ok(courtRecordHelpersStart >= 0 && courtRecordHelpersEnd > courtRecordHelpersStart, "court official-record and repeat-filter helpers must exist");
const courtRecordHelpers = new Function("URL", "cleanText", source.slice(courtRecordHelpersStart, courtRecordHelpersEnd) + "\nreturn { canonicalNewsUrl, previouslyUsedAssistantNewsUrls, isOfficialIndianCourtRecord, courtRecordPartyNames, buildCourtCandidateSearchPlans, courtRecordMatchesStory, courtRecordMatchDiagnostics, buildCourtSearchDiagnostics };")(URL, value => String(value || "").replace(/\s+/g, " ").trim());
assert.equal(courtRecordHelpers.canonicalNewsUrl("https://thehindu.com/story/123?utm_source=test#top"), "https://thehindu.com/story/123", "canonical URL comparison must ignore tracking and fragments");
const candidatePlans = courtRecordHelpers.buildCourtCandidateSearchPlans([
  { title: "Supreme Court orders relief in a service case", url: "https://example.com/sc" },
  { title: "Madras High Court closes gold loan plea", url: "https://example.com/mhc" }
]);
assert.equal(candidatePlans.length, 2, "each candidate must receive a targeted official search plan");
assert.ok(candidatePlans[0].domains.includes("api.sci.gov.in"), "Supreme Court searches must include its official API domain");
assert.ok(candidatePlans[1].domains.includes("mhc.tn.gov.in"), "Madras High Court searches must be scoped to its official domain");
assert.match(candidatePlans[1].query, /gold loan/i, "targeted queries must retain the candidate's distinctive subject");

const priorUrls = courtRecordHelpers.previouslyUsedAssistantNewsUrls([
  { role: "assistant", content: "खबर 1 (अदालत): पुरानी खबर\nमूल लिंक: https://thehindu.com/story/old" },
  { role: "assistant", content: "सामान्य जानकारी: https://example.com/unrelated" },
  { role: "user", content: "पिछले 48 घंटों की एक अदालत खबर बताओ" }
]);
assert.equal(priorUrls.has("https://thehindu.com/story/old"), true, "previous court-news article links must be remembered during the conversation");
assert.equal(priorUrls.has("https://example.com/unrelated"), false, "unrelated assistant links must not suppress court-news results");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ url: "https://main.sci.gov.in/judgments/2026/11/order-123.pdf" }), true, "a direct Supreme Court order PDF must be accepted");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ url: "https://www.sci.gov.in/" }), false, "a court homepage must not count as an official case record");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ url: "https://www.sci.gov.in/published-cause-list/" }), false, "a generic cause-list landing page must not count as a specific order");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ title: "NOTE AS PER CIRCULAR dated 29.11.2025", url: "https://api.sci.gov.in/jonew/cl/2026-10-08/M_J_2.pdf" }), false, "a cause-list circular PDF must not count as an individual court order");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ title: "NEW DELHI", url: "https://api.sci.gov.in/jonew/cl/2026-08-20/M_CC_1.pdf" }), false, "an unlabelled cause-list PDF without case or order evidence must be rejected");
assert.equal(courtRecordHelpers.courtRecordPartyNames("Madras High Court closes plea - The Hindu").size, 0, "publisher branding must never be extracted as party identity");
assert.equal(courtRecordHelpers.courtRecordPartyNames("Why a woman with low vision had to wait - Legal News - The Indian Express").size, 0, "news publisher suffixes must not be extracted as party identity");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ url: "https://mhc.tn.gov.in/judis/madras-do/" }), false, "a daily-orders index must not count as a specific order");
assert.equal(courtRecordHelpers.isOfficialIndianCourtRecord({ url: "https://thehindu.com/courts/story" }), false, "news publishers must not be treated as official court records");
const goldStory = { title: "Madras High Court Ramesh Kumar v. State of Tamil Nadu gold loan and pledged jewellery PIL WP(C) 55 of 2025", snippet: "RBI auction regulation petition" };
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "Madras High Court Ramesh Kumar v. State of Tamil Nadu PIL on gold loan and pledged jewellery auction WP(C) 55/2025; RBI", snippet: "public interest petition" }, goldStory), true, "matching official court records must share the same case reference, distinctive anchors, and named party");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "Madras High Court gold loan and pledged jewellery PIL WP(C) 55/2025; RBI", snippet: "public interest petition" }, { title: "Madras High Court gold loan and pledged jewellery PIL WP(C) 55 of 2025", snippet: "RBI auction regulation petition" }), false, "case and topic overlap without named party identity must not verify a story");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "Madras High Court unrelated service matter", snippet: "appointment case" }, goldStory), false, "unrelated court records must not be attached to a news story");
const rekhaStory = { title: "Rekha Sharma v. State of Rajasthan: woman with low vision awaits judicial appointment", snippet: "Supreme Court case WP(C) 733 of 2024 and Rajasthan Civil Judge appointment" };
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "WP(C) 733/2024 Rekha Sharma v. State of Rajasthan", snippet: "Rajasthan Civil Judge appointment and low vision" }, rekhaStory), true, "a matching named case record must match a court-news story");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "Supreme Court order on unrelated service matter", snippet: "appointment petition" }, rekhaStory), false, "generic court words must not falsely match an unrelated official record");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "Rekha Sharma Rajasthan Civil Judge appointment", snippet: "low vision judicial appointment" }, rekhaStory), false, "matching names and subject without the same explicit case number must not verify a court story");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "WP(C) 733/2024 unrelated applicant", snippet: "Rajasthan Civil Judge appointment" }, rekhaStory), false, "matching case number and one generic subject anchor without the party identity must not verify a court story");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "WP(C) 733/2024 Rakesh Verma v. State of Rajasthan Civil Judge appointment", snippet: "low vision judicial appointment" }, rekhaStory), false, "same case number and overlapping subject must not verify a record naming a different party");
assert.equal(courtRecordHelpers.courtRecordMatchesStory({ title: "WP(C) 733/2024 Rekha Sharma v. State of Rajasthan Civil Judge appointment", snippet: "low vision judicial appointment" }, rekhaStory), true, "same case number, subject and named party must verify");
const mismatchDiagnostics = courtRecordHelpers.courtRecordMatchDiagnostics(
  { title: "WP(C) 733/2024 Rakesh Verma v. State of Rajasthan Civil Judge appointment", snippet: "low vision judicial appointment" },
  rekhaStory
);
assert.equal(mismatchDiagnostics.matched, false, "diagnostics must never turn a party mismatch into a verified match");
assert.equal(mismatchDiagnostics.partyIdentityMatched, false, "diagnostics must expose a named-party mismatch");
assert.ok(mismatchDiagnostics.reasons.includes("पक्षकारों के नाम अलग"), "diagnostics must explain party-name rejection");
const courtRunDiagnostics = courtRecordHelpers.buildCourtSearchDiagnostics({
  startedAt: "2026-11-08T08:00:00.000Z",
  finishedAt: "2026-11-08T08:00:02.000Z",
  officialSearch: { attempted: true, httpStatus: 200, results: [{ title: "WP(C) 733/2024 Rakesh Verma v. State of Rajasthan", url: "https://main.sci.gov.in/orders/1" }] },
  newsSearch: { attempted: true, httpStatus: 200, results: [rekhaStory] },
  newsCandidates: [{ ...rekhaStory, url: "https://thehindu.com/story/1", publishedAt: "2026-11-08T07:30:00Z" }],
  officialRecords: [{ title: "WP(C) 733/2024 Rakesh Verma v. State of Rajasthan Civil Judge appointment", snippet: "low vision judicial appointment", url: "https://main.sci.gov.in/orders/1" }]
});
assert.equal(courtRunDiagnostics.previousRunLogAvailable, false, "missing previous-run logs must be stated honestly");
assert.equal(courtRunDiagnostics.currentRun.officialSearch.attempted, true, "diagnostics must record whether the official search was attempted");
assert.equal(courtRunDiagnostics.currentRun.officialSearch.rawResultCount, 1, "diagnostics must report official raw result counts");
assert.equal(courtRunDiagnostics.currentRun.newsSearch.rawResultCount, 1, "diagnostics must report news raw result counts");
assert.equal(courtRunDiagnostics.currentRun.candidateChecks[0].matchedOfficialRecord, null, "a different party must not be linked as the official record");
assert.ok(courtRunDiagnostics.currentRun.candidateChecks[0].rejectionReasons.some(x => x.reason === "पक्षकारों के नाम अलग"), "candidate report must include the rejection reason");
assert.match(source, /attempted: true[\s\S]{0,100}httpStatus: response.status/, "successful web searches must expose their actual attempt and HTTP status");
assert.match(source, /courtSearchDiagnostics: courtDiagnostics/, "court no-match responses must return structured execution diagnostics");


assert.match(source, /Fail closed: a newsroom article without a matching official court[\s\S]*?is not published as verified court news/, "court stories without a matching official record must be blocked");
assert.match(source, /Limit only after verification/, "a single-story limit must not discard a later officially verified result");

// Local news must reach the exact-place and freshness filters even when its
// headline does not contain a broad India signal (for example, a district-only
// Bihar story). India-wide requests retain the stricter India relevance gate.
const relevantFilterStart = source.indexOf("function filterRelevantSearchResults(query, results, allowGlobalNews = false, requestedScope = \"India\", deferIndiaScopeCheck = false) {");
const relevantFilterEnd = source.indexOf("\n}\n", relevantFilterStart);
assert.ok(relevantFilterStart >= 0 && relevantFilterEnd > relevantFilterStart, "news relevance filter must accept requested geographic scope");
const localAwareRelevantFilter = new Function("URL", "isIndiaFocusedNewsItem", source.slice(relevantFilterStart, relevantFilterEnd + 3) + "\nreturn filterRelevantSearchResults;")(
  URL, item => /india|भारतीय|भारत/i.test(String(item.title || "") + " " + String(item.snippet || ""))
);
const biharLocalStory = { title: "Siwan district school receives new science laboratory", url: "https://indianexpress.com/article/cities/patna/siwan-school-lab-123/", snippet: "A local development in Siwan district." };
assert.equal(localAwareRelevantFilter("बिहार की आज की खबरें बताओ", [biharLocalStory], false, "Bihar").length, 1,
  "Bihar-local stories must not be discarded by the broader India-headline heuristic");
assert.equal(localAwareRelevantFilter("भारत की आज की खबरें बताओ", [biharLocalStory], false, "India").length, 0,
  "India-wide requests must retain the stricter India relevance heuristic");
assert.equal(localAwareRelevantFilter("भारत की आज की खबरें बताओ", [biharLocalStory], false, "India", true).length, 1,
  "trusted publisher candidates with alternate headlines must reach original-page reading before India scope is enforced");

const candidateAuditStart = source.indexOf("function auditNewsSearchCandidates(query, results, allowGlobalNews = false, requestedScope = \"India\", deferIndiaScopeCheck = false) {");
const candidateAuditEnd = source.indexOf("\n}\n", candidateAuditStart);
assert.ok(candidateAuditStart >= 0 && candidateAuditEnd > candidateAuditStart, "initial candidate filter audit must exist");
const auditCandidates = new Function("URL", "cleanText", "isIndiaFocusedNewsItem", source.slice(candidateAuditStart, candidateAuditEnd + 3) + "\nreturn auditNewsSearchCandidates;")(
  URL, value => String(value || ""), item => /india|भारतीय|भारत/i.test(String(item.title || "") + " " + String(item.snippet || ""))
);
const candidateAudit = auditCandidates("आज भारत की 2 ताज़ा खबरें खोजो", [
  { title: "District school opens new lab", url: "https://indianexpress.com/article/cities/patna/school-lab/", publisher: "indianexpress.com" },
  { title: "Latest news live updates", url: "https://ndtv.com/india-news/live-updates/", publisher: "ndtv.com" },
  { title: "A fresh report", url: "https://unknown.example/story", publisher: "unknown.example" }
], false, "India", true);
assert.deepEqual(candidateAudit.map(item => item.reason), ["ACCEPTED", "LIVE_BLOG_OR_ROUNDUP", "UNTRUSTED_PUBLISHER_DOMAIN"],
  "candidate audit must explain why each initial search result was accepted or rejected");


console.log("\nSarathi Worker self-test: court-news regression checks passed.");

const partyParserStart = source.indexOf("function courtRecordPartyNames(value) {");
const partyParserEnd = source.indexOf("\nfunction courtRecordMatchesStory", partyParserStart);
assert.ok(partyParserStart >= 0 && partyParserEnd > partyParserStart, "court party parser must exist");
const courtRecordPartyNames = new Function("cleanText", source.slice(partyParserStart, partyParserEnd) + "\nreturn courtRecordPartyNames;")(cleanTextForCategoryTest);
const captionParties = courtRecordPartyNames("IN THE MATTER: Rekha Sharma v. State of Bihar. Photo Credit: Ashish Tripathi. Byline: Rohan Kumar. Advocate: Meenakshi Arora.");
assert.ok(captionParties.has("rekha sharma"), "case-caption petitioner must be extracted");
assert.ok(captionParties.has("state of bihar"), "case-caption respondent must be extracted");
assert.ok(!captionParties.has("ashish tripathi") && !captionParties.has("rohan kumar") && !captionParties.has("meenakshi arora"),
  "photo credits, bylines and advocate names must not be treated as parties");
assert.deepEqual([...courtRecordPartyNames("Photo Credit: Ashish Tripathi. Byline: Rohan Kumar. Justice: Maya Kumari.")], [],
  "article metadata and judicial names without a party caption must not produce party identities");


// Same-day global-news regressions: date window, cross-publisher event grouping,
// and preservation of multiple distinct stories from the same publisher.
assert.match(source, /isLast48HoursNewsQuery\(query\) \? "पिछले 48 घंटों में अभी तक प्रकाशित परिणाम शामिल करो/,
  "news instructions must explicitly state the rolling window when requested");
assert.match(source, /आज की खबरों में केवल भारतीय समय \(Asia\/Kolkata\) के अनुसार आज रात 12 बजे से अभी तक प्रकाशित परिणाम शामिल करो/,
  "ordinary news requests must remain limited to today's India-local date");
assert.match(source, /केवल भारतीय समय \(Asia\/Kolkata\)/, "same-day news instructions must explicitly use India time");
assert.match(source, /requestBody\.startPublishedDate = new Date\(now\.getTime\(\) - 48 \* 60 \* 60 \* 1000\)\.toISOString\(\)/,
  "Exa must receive an exact rolling 48-hour start date for explicit requests");
assert.match(source, /searchResults = globalNewsDigest[\s\S]{0,140}selectDiverseGlobalNewsResults\(searchResults, 8\)[\s\S]{0,100}:\s*searchResults\.slice\(0, 8\)/, "global news must use publisher diversity while general news retains separate stories");
const globalCoverageStart = source.indexOf("const globalPublishers = new Set(searchResults");
const globalCoverageEnd = source.indexOf("const globalCoverageMissing", globalCoverageStart);
assert.ok(globalCoverageStart >= 0 && globalCoverageEnd > globalCoverageStart, "global coverage publisher check must exist");
const globalCoverageCode = source.slice(globalCoverageStart, globalCoverageEnd);
assert.ok(globalCoverageCode.includes('getNewsPublisherKey(item?.url || "")'),
  "global coverage must count normalized publisher organizations rather than hostnames");
const globalQueryHelperStart = source.indexOf("function isGlobalNewsQuery(");
const globalQueryHelperEnd = source.indexOf("\n\nfunction isWorldOnlyNewsQuery", globalQueryHelperStart);
assert.ok(globalQueryHelperStart >= 0 && globalQueryHelperEnd > globalQueryHelperStart,
  "global news intent detector must exist");
const { isGlobalNewsQuery } = new Function(
  source.slice(globalQueryHelperStart, globalQueryHelperEnd) + "\nreturn { isGlobalNewsQuery };"
)();
assert.equal(isGlobalNewsQuery("आज भारत की 5 ताज़ा खबरें खोजो"), false,
  "India-only news requests must not be treated as India-and-world digests");
assert.equal(isGlobalNewsQuery("आज भारत और दुनिया की 5 ताज़ा खबरें खोजो"), true,
  "explicit India-and-world requests must use global digest coverage rules");
const partialCoverageStart = source.indexOf("if (!isSpecificCourtNewsQuery(userText) && globalNewsDigest && insufficientNewsCoverage)");
const partialCoverageEnd = source.indexOf("// Fail closed before asking the language model", partialCoverageStart);
assert.ok(partialCoverageStart >= 0 && partialCoverageEnd > partialCoverageStart,
  "partial coverage handling must remain before the empty-results gate");
const partialCoverageCode = source.slice(partialCoverageStart, partialCoverageEnd);
assert.match(partialCoverageCode, /globalNewsDigest && insufficientNewsCoverage/,
  "global publisher-count warnings must be limited to explicit India-and-world digests");
assert.match(partialCoverageCode, /!searchWarning/,
  "generic India-only coverage warnings must not overwrite a more precise strict-verification warning");
assert.match(partialCoverageCode, /स्वतंत्र प्रकाशक केवल/,
  "global coverage warnings must retain the publisher-count detail");
assert.doesNotMatch(partialCoverageCode, /return jsonResponse/,
  "insufficient coverage must not discard readable partial articles before the normal source-rich response builder");
assert.ok(!globalCoverageCode.includes("new URL(item.url).hostname"),
  "subdomains of one newsroom must not satisfy the two-publisher minimum");
const publisherKeyStart = source.indexOf("function getNewsPublisherKey(value) {");
const publisherKeyEnd = source.indexOf("\nfunction isSafeNewsArticleRedirectUrl", publisherKeyStart);
assert.ok(publisherKeyStart >= 0 && publisherKeyEnd > publisherKeyStart, "publisher normalization helper must exist");
const getNewsPublisherKey = new Function(source.slice(publisherKeyStart, publisherKeyEnd) + "\nreturn getNewsPublisherKey;")();
assert.equal(getNewsPublisherKey("https://hindi.news18.com/news/example"), getNewsPublisherKey("https://news18.com/news/example"),
  "News18 subdomains must normalize to one publisher organization");
assert.notEqual(getNewsPublisherKey("https://bbc.com/news/example"), getNewsPublisherKey("https://reuters.com/world/example"),
  "different news organizations must remain distinct");

const recurringDedupeStart = source.indexOf("function isSameIndianMarketEvent(a, b) {");
const recurringDedupeEnd = source.indexOf("\nfunction detectNewsWireAgency", recurringDedupeStart);
assert.ok(recurringDedupeStart >= 0 && recurringDedupeEnd > recurringDedupeStart,
  "event-specific dedupe helpers must exist");
const bjpEventStart = source.indexOf("function isSameBjpElectionInChargeEvent(a, b) {");
const bjpEventEnd = source.indexOf("\nfunction groupNewsByEvent", bjpEventStart);
assert.ok(bjpEventStart >= 0 && bjpEventEnd > bjpEventStart,
  "BJP five-state election-in-charge event matcher must exist");
const isSameBjpElectionInChargeEvent = new Function("cleanText",
  source.slice(bjpEventStart, bjpEventEnd) + "\nreturn isSameBjpElectionInChargeEvent;"
)(value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim());
assert.equal(isSameBjpElectionInChargeEvent(
  { title: "BJP Announces Election-In-Charges, Co-In-charges For Five States" },
  { title: "भूपेंद्र यादव UP में भाजपा के चुनाव प्रभारी बने: 5 राज्यों में पार्टी जीती" }
), true, "English and Hindi reports about the same BJP five-state in-charge announcement must group");
assert.equal(isSameBjpElectionInChargeEvent(
  { title: "BJP Announces Election-In-Charges For Five States" },
  { title: "BJP announces new national office bearers" }
), false, "unrelated BJP announcements must remain separate");

const recurringDedupeHelpers = new Function("cleanText",
  source.slice(recurringDedupeStart, recurringDedupeEnd) +
  "\nreturn { isSameIndianMarketEvent, isSameIndianNewsEvent, dedupeNewsResults };"
)(value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim());
const dedupeRecurringTopics = recurringDedupeHelpers.dedupeNewsResults;
const recentDelhiReports = dedupeRecurringTopics([
  { title: "Delhi cloud seeding plan announced", url: "https://publisher-one.example/delhi-cloud", publishedAt: "2026-12-05T10:00:00Z" },
  { title: "Delhi artificial rain cloud seeding project launched", url: "https://publisher-two.example/delhi-rain", publishedAt: "2026-12-06T09:00:00Z" }
]);
assert.equal(recentDelhiReports.length, 1,
  "same-cycle coverage of one known Delhi cloud-seeding event may be grouped");
const separateDelhiCycles = dedupeRecurringTopics([
  { title: "Delhi cloud seeding plan announced", url: "https://publisher-one.example/delhi-cloud", publishedAt: "2026-12-01T10:00:00Z" },
  { title: "Delhi artificial rain cloud seeding project launched", url: "https://publisher-two.example/delhi-rain", publishedAt: "2026-12-06T09:00:00Z" }
]);
assert.equal(separateDelhiCycles.length, 2,
  "recurring Delhi cloud-seeding coverage from separate news cycles must not be merged");
const undatedDelhiReports = dedupeRecurringTopics([
  { title: "Delhi cloud seeding plan announced", url: "https://publisher-one.example/delhi-cloud", publishedAt: "" },
  { title: "Delhi artificial rain cloud seeding project launched", url: "https://publisher-two.example/delhi-rain", publishedAt: "2026-12-06T09:00:00Z" }
]);
assert.equal(undatedDelhiReports.length, 2,
  "missing publication dates must not be used to guess that recurring-topic reports are one event");

const agencyStart = source.indexOf("function detectNewsWireAgency(item) {");
const groupEnd = source.indexOf("\nfunction dedupeNewsPublishers", agencyStart);
assert.ok(agencyStart >= 0 && groupEnd > agencyStart, "wire-agency detector and event grouping helpers must exist");
const cleanTextForGrouping = value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim();
const groupingHelpers = new Function("cleanText", "isSameIndianMarketEvent", "isSameIndianNewsEvent",
  source.slice(agencyStart, groupEnd) + "\nreturn { detectNewsWireAgency, extractNewsWireAgencyFromHtml, groupNewsByEvent };")(
    cleanTextForGrouping, () => false, () => false
  );
const detectNewsWireAgency = groupingHelpers.detectNewsWireAgency;
const groupNewsByEvent = groupingHelpers.groupNewsByEvent;

const extractNewsWireAgencyFromHtml = groupingHelpers.extractNewsWireAgencyFromHtml;
assert.equal(detectNewsWireAgency({ title: "Court rejects plea", snippet: "Reuters reported earlier that..." }), "",
  "a passing mention of a wire agency in the story must not be treated as its byline");
assert.equal(detectNewsWireAgency({ byline: "PTI", author: "Press Trust of India" }), "PTI",
  "explicit PTI byline metadata must be detected");
assert.equal(detectNewsWireAgency({ author: "Reuters Staff" }), "Reuters",
  "explicit Reuters author metadata must be detected");
assert.equal(extractNewsWireAgencyFromHtml('<meta name="author" content="PTI">').agency, "PTI",
  "publisher HTML author metadata must expose a wire agency attribution");
assert.equal(extractNewsWireAgencyFromHtml('<meta name="author" content="News Desk">').agency, "",
  "ordinary publisher desk bylines must not be labelled as wire agency copy");
assert.equal(extractNewsWireAgencyFromHtml('<h1>Congress CWC meeting</h1><p>NEW DELHI: Congress will meet on December 10, news agency PTI reported, citing sources.</p>').agency, "PTI",
  "explicit wire attribution in the article lead must be detected even without a wire byline");
assert.equal(extractNewsWireAgencyFromHtml('<h1>Congress CWC meeting</h1><p>The story also noted that news agency Reuters reported on a separate event last year.</p>').agency, "",
  "an incidental wire-agency mention in the lead must not be treated as article attribution");
assert.equal(groupNewsByEvent([
  { title: "Indian economy on a sustained growth path, says finance minister", url: "https://economy-one.example/story" },
  { title: "Black ice threat closes tunnel routes, Chandigarh tourists warned", url: "https://local-two.example/story" }
]).length, 2,
  "unrelated reports must never be merged as corroborating coverage");
assert.equal(groupNewsByEvent([
  { title: "Supreme Court orders release in Delhi detention case", url: "https://court-one.example/story" },
  { title: "Delhi court orders release in detention case", url: "https://court-two.example/story" }
]).length, 1,
  "matching event headlines with two distinctive anchors should still be grouped for corroboration");

assert.equal(groupNewsByEvent([
  { title: "Delhi court reviews major railway safety report after deadly collision investigation", url: "https://rail-one.example/story" },
  { title: "Delhi authorities examine collision findings after railway inquiry into safety failures", url: "https://rail-two.example/story" }
]).length, 1,
  "same-event headlines with three shared terms and two distinctive anchors should match below 60% overlap");

const hindiTokenStats = {};
groupNewsByEvent([
  { title: "बिहार विधानसभा में महिला आरक्षण प्रस्ताव पारित", url: "https://hindi-one.example/story" },
  { title: "बिहार विधानसभा: महिला आरक्षण प्रस्ताव पर विरोध", url: "https://hindi-two.example/story" }
], hindiTokenStats);
assert.ok(hindiTokenStats.bestPair?.sharedTokens.includes("विधानसभा"),
  "Hindi headline tokenization must preserve vowel marks in विधानसभा");
assert.ok(hindiTokenStats.bestPair?.sharedTokens.includes("महिला"),
  "Hindi headline tokenization must preserve vowel marks in महिला");
assert.ok(hindiTokenStats.bestPair?.sharedTokens.includes("आरक्षण"),
  "Hindi headline tokenization must preserve vowel marks in आरक्षण");

const broadHindiTopicStats = {};
const broadHindiTopicStories = groupNewsByEvent([
  {
    title: "परिसीमन-महिला आरक्षण बिल को एमपी-बिहार और असम विधानसभा से मंजूरी",
    url: "https://bhaskar.example/news/delimitation-women-reservation"
  },
  {
    title: "बिहार विधानसभा: ध्वनिमत से प्रस्ताव पारित होने पर विपक्ष का विरोध, 50% महिला आरक्षण दें",
    url: "https://amarujala.example/news/bihar-assembly-women-reservation"
  }
], broadHindiTopicStats);
assert.equal(broadHindiTopicStories.length, 2,
  "shared broad Hindi topic words must not merge distinct legislative events");
assert.equal(broadHindiTopicStats.eventMatchedCandidates, 0,
  "broad Hindi topic overlap alone must not count as an event match");

const groupingStats = {};
const instrumentedPair = groupNewsByEvent([
  {
    title: "Supreme Court orders release in Delhi detention case",
    url: "https://court-one.example/story", publishedAt: new Date().toISOString(),
    articleFetchStatus: "opened",
    articleEvidence: "The Supreme Court considered a detention petition in Delhi and ordered release after reviewing the case record. The bench directed the authorities to comply with the order and provide the required documentation. The judgment discusses the petitioner's detention and the legal basis for continued custody."
  },
  {
    title: "Delhi court orders release in detention case",
    url: "https://court-two.example/story", publishedAt: new Date().toISOString(),
    articleFetchStatus: "opened",
    articleEvidence: "A Delhi court issued a separate report about the detention proceedings and the release order. The article describes the hearing, the court's reasoning and the directions issued to officials. It also records the case background and the legal submissions made before the bench."
  }
], groupingStats);
assert.equal(instrumentedPair[0].corroboratingSources.length, 1,
  "opened, independent and event-matched publisher pages should attach as corroborators");
assert.equal(groupingStats.eventMatchedCandidates, 1);
assert.equal(groupingStats.crossPublisherMatches, 1);
assert.equal(groupingStats.attachedCorroborators, 1);
const unopenedStats = {};
groupNewsByEvent([
  {
    title: "Supreme Court orders release in Delhi detention case",
    url: "https://court-one.example/story", articleFetchStatus: "opened",
    articleEvidence: "A".repeat(240)
  },
  {
    title: "Delhi court orders release in detention case",
    url: "https://court-two.example/story", articleFetchStatus: "timeout",
    articleEvidence: "B".repeat(240)
  }
], unopenedStats);
assert.equal(unopenedStats.candidatePagesNotOpened, 1,
  "diagnostics must identify event-matched candidates whose original page did not open");



// A secondary report must have its own recent publication date.
const qualifiedStart = source.indexOf("function getQualifiedNewsCorroborators(item) {");
const qualifiedEnd = source.indexOf("\n}", qualifiedStart);
assert.ok(qualifiedStart >= 0 && qualifiedEnd > qualifiedStart, "qualified corroborator helper must exist");
const strongMatchStart = source.indexOf("function hasStrongEventMatch(primary, secondary) {");
const strongMatchEnd = source.indexOf("\n}", strongMatchStart);
assert.ok(strongMatchStart >= 0 && strongMatchEnd > strongMatchStart,
  "global event-match helper must exist");
const getQualifiedNewsCorroborators = new Function(
  "getNewsPublisherKey", "detectNewsWireAgency", "hasLikelySyndicatedCopy", "cleanText", "Date", "URL", "normalizeNewsEventTokens", "isSameBjpElectionInChargeEvent", "compareNewsAuditFacts",
  source.slice(strongMatchStart, strongMatchEnd + 2) + "\n" +
  source.slice(source.indexOf("function diagnoseNewsCorroborationPair("),
    source.indexOf("\nfunction getQualifiedNewsCorroborators", source.indexOf("function diagnoseNewsCorroborationPair("))) + "\n" +
  source.slice(qualifiedStart, qualifiedEnd + 2) + "\nreturn getQualifiedNewsCorroborators;"
)(
  value => {
    try { return new URL(value).hostname.replace(/^www\./, ""); } catch { return ""; }
  },
  () => "",
  () => false,
  value => String(value || "").trim(),
  Date,
  URL,
  value => new Set(String(value || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").split(/\s+/).filter(token => token.length >= 3)),
  isSameBjpElectionInChargeEvent,
  () => ({ status: "aligned" })
);
const pairDiagnosisStart = source.indexOf("function diagnoseNewsCorroborationPair(");
const pairDiagnosisEnd = source.indexOf("\nfunction getQualifiedNewsCorroborators", pairDiagnosisStart);
assert.ok(pairDiagnosisStart >= 0 && pairDiagnosisEnd > pairDiagnosisStart,
  "Worker must define the detailed corroboration pair diagnosis before qualification");
assert.match(source.slice(pairDiagnosisStart, pairDiagnosisEnd), /factsAligned: factComparison\.status === "aligned"/,
  "live corroboration must require aligned facts from both opened original article bodies");
assert.match(source.slice(qualifiedStart, qualifiedEnd + 2), /diagnoseNewsCorroborationPair\(item, source\)/,
  "final corroboration gate must use the same detailed pair diagnosis exposed in the audit");
const eventTokenStart = source.indexOf("function normalizeNewsEventTokens(value) {");
const eventTokenEnd = source.indexOf("\n}", eventTokenStart);
assert.ok(eventTokenStart >= 0 && eventTokenEnd > eventTokenStart, "event token normalizer must exist");
const normalizeEventTokens = new Function("cleanText",
  source.slice(eventTokenStart, eventTokenEnd + 2) + "\nreturn normalizeNewsEventTokens;"
)(value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim());
const strongEventMatcher = new Function("normalizeNewsEventTokens", "isSameBjpElectionInChargeEvent",
  source.slice(strongMatchStart, strongMatchEnd + 2) + "\nreturn hasStrongEventMatch;"
)(normalizeEventTokens, isSameBjpElectionInChargeEvent);
assert.equal(strongEventMatcher(
  { title: "BJP Announces Election-In-Charges, Co-In-charges For Five States",
    articleEvidence: "BJP appointed Bhupendra Yadav for Uttar Pradesh, Punjab, Uttarakhand, Goa and Manipur across five states." },
  { title: "भूपेंद्र यादव UP में भाजपा के चुनाव प्रभारी बने: 5 राज्यों में पार्टी जीती",
    articleEvidence: "भाजपा ने भूपेंद्र यादव को पंजाब, उत्तराखंड और मणिपुर सहित पांच राज्यों का चुनाव प्रभारी बनाया।" }
), true, "Hindi-English BJP appointment reports need shared article-body details to corroborate");
// Two broad shared title anchors (for example, "West Bengal") must not
// turn separate events into corroboration, even when pages contain generic overlap.
assert.equal(strongEventMatcher(
  { title: "West Bengal STF arrests man over suspected foreign links",
    articleEvidence: "West Bengal police arrested a man over alleged foreign links and investigation details. ".repeat(4) },
  { title: "West Bengal Assembly passes resolution to rename state",
    articleEvidence: "West Bengal assembly passed a resolution after a voice vote and members discussed the state name. ".repeat(4) }
), false, "West Bengal arrest and state-name resolution are separate events");
assert.equal(strongEventMatcher(
  { title: "Kerala Assembly rejects Centre delimitation bill",
    articleEvidence: "Kerala assembly rejected the Centre delimitation bill after debate on representation and women's reservation. ".repeat(4) },
  { title: "Four MPs receive security cover after delimitation bill vote",
    articleEvidence: "Four MPs received security cover after the delimitation bill vote, according to officials. ".repeat(4) }
), false, "a shared delimitation phrase cannot match unrelated security-cover reporting");

assert.equal(strongEventMatcher(
  { title: "BJP Announces Election-In-Charges For Five States",
    articleEvidence: "BJP election team was announced for five states." },
  { title: "भूपेंद्र यादव UP में भाजपा के चुनाव प्रभारी बने: 5 राज्यों में पार्टी जीती",
    articleEvidence: "भाजपा ने पांच राज्यों में चुनाव प्रभारी नियुक्त किए।" }
), false, "generic five-state wording alone must not qualify as corroboration");

const currentPrimary = {
  url: "https://publisher-one.example/current",
  publishedAt: new Date(Date.now() - 60 * 60 * 1000).toISOString(),
  articleFetchStatus: "opened",
  articleHttpStatus: 200,
  articleBodyRead: true,
  title: "Foreign investors fret over onerous disclosure rules",
  articleEvidence: "Foreign investors concerned about disclosure requirements and regulatory rules. ".repeat(5),
  corroboratingSources: [
    { url: "https://publisher-two.example/old", title: "Foreign investors concerned by disclosure rules", publishedAt: new Date(Date.now() - 5 * 24 * 60 * 60 * 1000).toISOString(), articleFetchStatus: "opened", articleBodyRead: true, articleEvidence: "Foreign investors concerned about disclosure requirements and regulatory rules. ".repeat(5) },
    { url: "https://publisher-three.example/undated" },
    { url: "https://publisher-four.example/current", title: "Foreign investors concerned by tough disclosure rules", publishedAt: new Date(Date.now() - 90 * 60 * 1000).toISOString(), articleFetchStatus: "opened", articleHttpStatus: 200, articleBodyRead: true, articleEvidence: "Foreign investors concerned about disclosure requirements and regulatory rules. ".repeat(5) },
    { url: "https://publisher-five.example/unrelated", title: "Nvidia deal helps DeepSeek beat chip restrictions", publishedAt: new Date(Date.now() - 80 * 60 * 1000).toISOString(), articleFetchStatus: "opened", articleEvidence: "Nvidia and DeepSeek discussed chip exports and artificial intelligence. ".repeat(5) },
    { url: "https://publisher-six.example/name-only", title: "Rahul Gandhi meets MPs after delimitation vote", publishedAt: new Date(Date.now() - 80 * 60 * 1000).toISOString(), articleFetchStatus: "opened", articleEvidence: "Rahul Gandhi spoke to MPs after the delimitation bill vote in Parliament. ".repeat(5) }
  ]
};
const qualifiedCurrent = getQualifiedNewsCorroborators(currentPrimary);
assert.equal(qualifiedCurrent.length, 1, "only a separately dated, recent secondary report may count as corroboration");
assert.match(qualifiedCurrent[0].url, /publisher-four/);

// Long metadata descriptions must never substitute for readable article-body text.
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  articleBodyRead: false,
  corroboratingSources: currentPrimary.corroboratingSources
}).length, 0, "a long metadata description cannot replace reading the primary article body");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  corroboratingSources: currentPrimary.corroboratingSources.map(source =>
    source.url.includes("publisher-four") ? { ...source, articleBodyRead: false } : source
  )
}).length, 0, "a long metadata description cannot replace reading the secondary article body");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  corroboratingSources: currentPrimary.corroboratingSources.filter(source => source.url.includes("publisher-five"))
}).length, 0, "an unrelated article from another publisher must not count as event corroboration");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  corroboratingSources: currentPrimary.corroboratingSources.filter(source => source.url.includes("publisher-six"))
}).length, 0, "a shared person's name without matching event facts must not count as corroboration");

const tinaAmbaniPrimary = {
  url: "https://thehindu.com/tina-ambani-ed-delhi-high-court",
  publishedAt: new Date(Date.now() - 60 * 60 * 1000).toISOString(),
  articleFetchStatus: "opened",
  articleBodyRead: true,
  title: "No existing look-out circular against Tina Ambani, ED tells Delhi High Court",
  articleEvidence: "The Enforcement Directorate told the Delhi High Court that no existing look-out circular was in place against Tina Ambani. The court hearing concerned the petition and the agency's position. ".repeat(4),
  corroboratingSources: [{
    url: "https://bbc.co.uk/nvidia-china-congress",
    title: "Nvidia made non-public agreement with China, top lawyer tells Congress",
    publishedAt: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
    articleFetchStatus: "opened",
    articleBodyRead: true,
    articleEvidence: "A senior lawyer discussed Nvidia's non-public agreement with China before members of Congress. The matter concerned technology exports and commercial arrangements. ".repeat(4)
  }]
};
assert.equal(getQualifiedNewsCorroborators(tinaAmbaniPrimary).length, 0,
  "Nvidia-China article must never corroborate the unrelated Tina Ambani court report");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  publishedAt: "",
  corroboratingSources: currentPrimary.corroboratingSources
}).length, 0, "primary report without a publication timestamp cannot claim current corroboration");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  articleFetchStatus: "fetch_failed"
}).length, 0, "primary URL that was not successfully opened must not count as a verified article");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  corroboratingSources: currentPrimary.corroboratingSources.map(source =>
    source.url.includes("publisher-four") ? { ...source, articleFetchStatus: "timeout" } : source
  )
}).length, 0, "secondary URL that was not successfully opened must not count as corroboration");
assert.equal(getQualifiedNewsCorroborators({
  ...currentPrimary,
  corroboratingSources: currentPrimary.corroboratingSources.map(source =>
    source.url.includes("publisher-four") ? { ...source, articleEvidence: "short snippet" } : source
  )
}).length, 0, "a short search snippet is not sufficient evidence that the secondary original article was read");
assert.match(source.slice(pairDiagnosisStart, pairDiagnosisEnd),
  /Math\.abs\(sourceDate - primaryDate\) <= 48 \* 60 \* 60 \* 1000/,
  "secondary report must be published within 48 hours of the primary report");

const groupedWithEvidence = groupNewsByEvent([
  {
    title: "Foreign investors fret over onerous disclosure rules",
    url: "https://publisher-one.example/foreign-investors",
    publishedAt: new Date(Date.now() - 60 * 60 * 1000).toISOString(),
    articleFetchStatus: "opened",
    articleHttpStatus: 200,
    articleBodyRead: true,
    pageTitle: "Foreign investors fret over onerous disclosure rules",
    articleEvidence: "Primary publisher article evidence about foreign investors and disclosure rules. ".repeat(5)
  },
  {
    title: "Foreign investors concerned by tough disclosure rules",
    url: "https://publisher-two.example/foreign-investors",
    publishedAt: new Date(Date.now() - 90 * 60 * 1000).toISOString(),
    articleFetchStatus: "opened",
    articleHttpStatus: 200,
    articleBodyRead: true,
    pageTitle: "Foreign investors concerned by tough disclosure rules",
    articleEvidence: "A separately reported article describing investor concerns and regulatory disclosure requirements. ".repeat(5)
  }
]);
assert.equal(groupedWithEvidence.length, 1, "matching independently reported event articles should form one event group");
assert.equal(groupedWithEvidence[0].corroboratingSources.length, 1, "a distinct publisher's opened article should be retained as a corroborator");
assert.equal(groupedWithEvidence[0].corroboratingSources[0].articleFetchStatus, "opened",
  "event grouping must preserve the secondary article's successful page-open status");
assert.ok(groupedWithEvidence[0].corroboratingSources[0].articleEvidence.length >= 180,
  "event grouping must preserve readable secondary article evidence");
assert.equal(getQualifiedNewsCorroborators(groupedWithEvidence[0]).length, 1,
  "a valid secondary article must remain qualified after event grouping");
assert.match(source, /articleFetchStatus: item\.articleFetchStatus \|\| ""[\s\S]{0,500}articleEvidence: cleanText\(item\.articleEvidence \|\| ""\)/,
  "event grouping must retain the evidence required by the downstream corroboration gate");
assert.match(source, /if \(hasRejectedNewsEntries\) \{\s*console\.warn\("News digest validation diagnostics"/,
  "successful news validation must not be logged as a warning");


// A raw secondary URL is not enough to stop a fresh corroboration search.
assert.match(source, /function needsNewsCrossCheck\(item\)\s*\{\s*\/\/[\s\S]*?return getQualifiedNewsCorroborators\(item\)\.length === 0;\s*\}/,
  "news cross-check must retry when existing secondary links are not qualified");
assert.match(source, /const existingQualifiedSources = new Map\(baseItems\.map\(item => \[/,
  "qualified existing secondary reports must be saved before rebuilding event groups");
assert.match(source, /const rawBaseItems = baseItems\.map\(item => \(\{ \.\.\.item, corroboratingSources: undefined \}\)\)/,
  "event regrouping must not treat flattened secondary links as fully fetched articles");
assert.ok(source.includes("const directlyMatched = validCrossCandidates") && source.includes("corroboratingSources: [candidate]"),
  "each opened secondary must also be tested directly against each primary through the unchanged strict final qualification gate");

const confirmationStart = source.indexOf("function requestsIndependentNewsConfirmation(query) {");
const confirmationEnd = source.indexOf("\n}", confirmationStart);
assert.ok(confirmationStart >= 0 && confirmationEnd > confirmationStart, "explicit independent-news request detector must exist");
const requestsIndependentNewsConfirmation = new Function(
  source.slice(confirmationStart, confirmationEnd + 2) + "\nreturn requestsIndependentNewsConfirmation;"
)();
assert.equal(requestsIndependentNewsConfirmation("दो स्वतंत्र स्रोतों से पुष्टि करो"), true,
  "Hindi request for two independent sources must trigger cross-checking");
assert.equal(requestsIndependentNewsConfirmation("आज भारत की 2 ताज़ा खबरें खोजो"), true,
  "all current-news digests must default to strict two-source confirmation");
assert.equal(requestsIndependentNewsConfirmation("verify with two independent sources"), true,
  "English request for two independent sources must trigger cross-checking");
assert.equal(requestsIndependentNewsConfirmation("आज की ताज़ा खबरें बताओ"), true,
  "ordinary current-news requests must default to strict two-source confirmation");
assert.equal(requestsIndependentNewsConfirmation("आज भारत की 2 ताज़ा खबरें खोजो। हर खबर के लिए कम-से-कम दो अलग-अलग समाचार संस्थानों के मूल लेखों में उसी घटना और उन्हीं मुख्य तथ्यों का मिलान करो।"), true,
  "Hindi minimum-two-publishers wording with अलग-अलग and fact matching must trigger strict corroboration");
assert.equal(requestsIndependentNewsConfirmation("तथ्यों का मिलान करो और दोनों मूल लेख पढ़ो"), true,
  "explicit original-article fact matching must trigger strict corroboration");
assert.match(source, /newsCrossCheckDiagnostics\?\.secondaryCandidateAudit\s*\|\|\s*\[\]/,
  "full secondary-candidate audit must render from the populated diagnostic field");

const fallbackStart = source.indexOf("function formatNewsFallbackEntry(item, index) {");
const fallbackEnd = source.indexOf("\n\nfunction hasUnsupportedNumericClaim", fallbackStart);
assert.ok(fallbackStart >= 0 && fallbackEnd > fallbackStart, "news fallback source formatter must exist");
const updateHelperStart = source.indexOf("function getVerifiedNewsUpdatedAt(item) {");
const updateHelperEnd = source.indexOf("\n}", updateHelperStart);
assert.ok(updateHelperStart >= 0 && updateHelperEnd > updateHelperStart, "verified update-time helper must exist");
const getVerifiedNewsUpdatedAt = new Function(
  source.slice(updateHelperStart, updateHelperEnd + 2) + "\nreturn getVerifiedNewsUpdatedAt;"
)();
let corroboratorHelperCalls = 0;
const formatNewsFallbackEntry = new Function(
  "cleanText", "URL", "formatNewsPublishedAt", "getVerifiedNewsUpdatedAt", "getQualifiedNewsCorroborators",
  source.slice(fallbackStart, fallbackEnd) + "\nreturn formatNewsFallbackEntry;"
)(value => String(value || "").trim(), URL, value => value || "तारीख़ उपलब्ध नहीं", getVerifiedNewsUpdatedAt, item => {
  corroboratorHelperCalls++;
  return Array.isArray(item?.corroboratingSources) ? item.corroboratingSources.filter(source => source.qualified === true) : [];
});
assert.equal(getVerifiedNewsUpdatedAt({
  publishedAt: "2026-12-06T01:00:00Z",
  updatedAt: "2026-12-06T01:00:00Z"
}), "", "publication time repeated as update time must be rejected");
assert.equal(getVerifiedNewsUpdatedAt({
  publishedAt: "2026-12-06T01:00:00Z",
  updatedAt: "2026-12-06T02:00:00Z"
}), "2026-12-06T02:00:00.000Z", "a distinct later publisher update time may be shown");
const fallbackWithSecondSource = formatNewsFallbackEntry({
  title: "Original source headline",
  publisher: "Publisher One",
  url: "https://publisher-one.example/story",
  publishedAt: "2026-12-05T10:00:00Z",
  corroboratingSources: [{
    title: "Second publisher headline",
    publisher: "Publisher Two",
    url: "https://publisher-two.example/story",
    publishedAt: "2026-12-05T10:30:00Z",
    qualified: true
  }]
}, 0);
assert.match(fallbackWithSecondSource, /मूल शीर्षक \(स्रोत की भाषा में\): Original source headline/);
assert.match(fallbackWithSecondSource, /दूसरे प्रकाशक की रिपोर्ट: Publisher Two/);
assert.match(fallbackWithSecondSource, /https:\/\/publisher-two\.example\/story/);
assert.match(fallbackWithSecondSource, /स्वतंत्रता अप्रमाणित/);
assert.equal(corroboratorHelperCalls, 1, "fallback formatter must delegate corroboration to the shared qualified-source filter");
const fallbackRejectsUnqualifiedCopy = formatNewsFallbackEntry({
  title: "Original source headline", publisher: "Publisher One",
  url: "https://publisher-one.example/story", publishedAt: "2026-12-05T10:00:00Z",
  corroboratingSources: [{ title: "Copied headline", publisher: "Publisher Two", url: "https://publisher-two.example/story", qualified: false }]
}, 0);
assert.match(fallbackRejectsUnqualifiedCopy, /दूसरे प्रकाशक की योग्य संबंधित रिपोर्ट नहीं मिली — दो-स्रोत पुष्टि उपलब्ध नहीं/,
  "fallback must not present an unqualified different-domain copy as corroboration");
assert.doesNotMatch(fallbackRejectsUnqualifiedCopy, /Copied headline|publisher-two\\.example/);
const fallbackWithoutSecondSource = formatNewsFallbackEntry({
  title: "Only source headline",
  publisher: "Publisher One",
  url: "https://publisher-one.example/story",
  publishedAt: "2026-12-05T10:00:00Z"
}, 0);
assert.match(fallbackWithoutSecondSource, /केवल एक प्रकाशक की रिपोर्ट मिली — अपुष्ट/);
assert.match(fallbackWithoutSecondSource, /दूसरे प्रकाशक की योग्य संबंधित रिपोर्ट नहीं मिली — दो-स्रोत पुष्टि उपलब्ध नहीं/);
assert.match(source, /"\\nमूल अंग्रेज़ी शीर्षक: " \+ cleanText\(items\[index\]\?\.title/,
  "validated Hindi news summaries must also show the exact original publisher headline");
assert.match(source, /function buildCompactNewsSourceContext\(results, requireFiveCategories = false, query = "", requestedScope = "India", allowGlobal = false\)/, "news prompt context must accept the same geographic scope as final validation");
assert.match(source, /Keep the model's numbered source list identical to the final formatter's/, "news prompt numbering must stay aligned with final source filtering");
assert.match(source, /filterFreshNewsResults\(\[item\], now, query\)\.length/, "news prompt must filter stale items before assigning source numbers");
assert.match(source, /isNewsItemWithinRequestedScope\(item, requestedScope\)/, "news prompt must filter out-of-scope items before assigning source numbers");
assert.match(source, /const newsCorroboration = isNewsQuery\s*\? getQualifiedNewsCorroborators\(item\)\.map\(source =>/, "news model prompt must receive only qualified corroborating sources");
assert.match(source, /corroboratingSources: getQualifiedNewsCorroborators\(item\)/, "API response must expose only qualified corroborating sources");
assert.match(source, /अलग डोमेन, अलग प्रकाशक नाम या अलग शीर्षक अपने-आप स्वतंत्र संपादकीय रिपोर्टिंग साबित नहीं करते/, "news output must not equate different domains with independent editorial confirmation");
assert.match(source, /स्वतंत्रता अप्रमाणित/, "secondary coverage without verified newsroom independence must be labelled unverified");
assert.match(source, /इसे स्वतंत्र संपादकीय पुष्टि नहीं माना जा सकता — स्वतंत्रता अप्रमाणित/, "validated news output must not overclaim editorial independence");

assert.match(source, /zero-cost mode/);
assert.match(source, /requestsIndependentNewsConfirmation\(userText\)[\s\S]{0,220}searchResults\.length/);
// Independent cross-checks use a bounded set of sequential event-specific GDELT calls
// to avoid provider rate-limit bursts while covering more primary stories.
assert.match(source, /filterFreshNewsResults\(\[item\], Date\.now\(\), userText\)\.length/);
assert.match(source, /const gdeltTargets = crossCheckTargets\.slice\(0, 3\);/,
  "event-specific GDELT lookup must remain bounded to up to three primary stories per request");
assert.match(source, /for \(const target of gdeltTargets\)/,
  "GDELT cross-check must be sequential and limited to three sequential targets per request");
assert.match(source, /crossCheckTargetCount: crossCheckTargets\.length/,
  "diagnostics must expose how many primary stories qualified for a GDELT cross-check");
assert.match(source, /maxRecords: 10/,
  "event-specific GDELT discovery must remain bounded");
assert.doesNotMatch(source, /requestsIndependentNewsConfirmation\(userText\)[\s\S]{0,450}env\.EXA_API_KEY/,
  "independent-news cross-check must not depend on a paid Exa key");

const crossQueryStart = source.indexOf("function buildNewsCrossCheckQuery(item) {");
const crossQueryEnd = source.indexOf("\n}", crossQueryStart);
assert.ok(crossQueryStart >= 0 && crossQueryEnd > crossQueryStart, "free cross-check query builder must exist");
const buildNewsCrossCheckQuery = new Function(
  "cleanText",
  source.slice(crossQueryStart, crossQueryEnd + 2) + "\nreturn buildNewsCrossCheckQuery;"
)(value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim());
const targetedNewsQuery = buildNewsCrossCheckQuery({
  title: "AAP seeks Lok Sabha MP's disqualification for cross-voting in favour of Delimitation Bill"
});
assert.match(targetedNewsQuery, /delimitation/i, "cross-check query must retain the story's distinctive event term");
assert.ok(targetedNewsQuery.split(/\s+/).length >= 3, "cross-check query must contain enough distinctive terms");


const eventTokensStart = source.indexOf("function normalizeNewsEventTokens(value) {");
const eventTokensEnd = source.indexOf("\n}", eventTokensStart);
assert.ok(eventTokensStart >= 0 && eventTokensEnd > eventTokensStart,
  "Hindi-English event token normalizer must exist");
const normalizeNewsEventTokens = new Function(
  "cleanText",
  source.slice(eventTokensStart, eventTokensEnd + 2) + "\nreturn normalizeNewsEventTokens;"
)(value => String(value || "").replace(/<[^>]*>/g, " ").trim());
assert.ok(normalizeNewsEventTokens("दिल्ली में शराब की नई आबकारी नीति").has("excise"),
  "Hindi event vocabulary must normalize into shared English anchors");
const candidateRankStart = source.indexOf("function rankNewsCrossCheckCandidates(candidates, primaryItems, maxCandidates = 8, diagnostics = null) {");
const candidateRankEnd = source.indexOf("\nfunction buildNewsCrossCheckQueries", candidateRankStart);
assert.ok(candidateRankStart >= 0 && candidateRankEnd > candidateRankStart,
  "cross-check candidate ranking helper must exist");
const rankNewsCrossCheckCandidates = new Function(
  "cleanText", "getNewsPublisherKey", "normalizeNewsEventTokens",
  source.slice(candidateRankStart, candidateRankEnd) + "\nreturn rankNewsCrossCheckCandidates;"
)(
  value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim(),
  value => { try { return new URL(value).hostname.replace(/^www\\./, "").split(".").slice(-2).join("."); } catch { return ""; } },
  normalizeNewsEventTokens
);
const cyclonePrimary = {
  title: "Cyclone Kaani formed over East Equatorial Indian Ocean to turn severe later today",
  url: "https://thehindu.com/weather/cyclone-kaani-primary",
  snippet: "Cyclone Kaani formed over the East Equatorial Ocean and may intensify.",
  articleEvidence: "Cyclone Kaani formed over the East Equatorial Indian Ocean and is expected to intensify."
};
const unrelatedTurnCandidate = {
  title: "Talks over proposed Defence Park turn violent in Assam",
  snippet: "Talks over a proposed Defence Park turned violent after disagreements between local groups.",
  url: "https://example-news.test/assam/defence-park"
};
assert.deepEqual(rankNewsCrossCheckCandidates([unrelatedTurnCandidate], [cyclonePrimary], 4), [],
  "a single generic shared word such as 'turn' must not qualify an unrelated secondary article");
const bulletTrainPrimary = {
  title: "Beyond Speed: 8 Features That Could Make India's Bullet Train Stations More Passenger-Friendly",
  url: "https://news18.com/mumbai/bullet-train-stations-primary",
  articleEvidence: "India's bullet train stations may include passenger-friendly features, accessibility, facilities and design."
};
const unrelatedMysskinCandidate = {
  title: "Mysskin, on a 'train' of thought",
  snippet: "Director Mysskin discusses films and his creative thought process.",
  url: "https://thehindu.com/entertainment/mysskin-train-interview"
};
assert.deepEqual(rankNewsCrossCheckCandidates([unrelatedMysskinCandidate], [bulletTrainPrimary], 4), [],
  "a generic 'train' mention must not make a film interview corroborate a bullet-train station story");
const mpElectionPrimary = {
  title: "SC upholds M.P. HC order unseating Congress MLA, declares BJP rival elected",
  url: "https://thehindu.com/madhya-pradesh/election-primary",
  articleEvidence: "Supreme Court upholds Madhya Pradesh High Court order in an election dispute involving a Congress MLA and BJP rival."
};
const unrelatedKarnatakaPoliticsCandidate = {
  title: "Cow, Conversion & RSS: Karnataka's Three Battles Set To Rock Assembly With Congress, BJP At Loggerheads",
  snippet: "Karnataka assembly politics, Congress and BJP debate several state issues.",
  url: "https://news18.com/karnataka/assembly-politics"
};
assert.deepEqual(rankNewsCrossCheckCandidates([unrelatedKarnatakaPoliticsCandidate], [mpElectionPrimary], 4), [],
  "shared party names alone must not link Karnataka politics to a Madhya Pradesh election judgment");
const singleAnchorCandidate = {
  title: "Kaani update issued by meteorological office",
  snippet: "Cyclone Kaani formed over East Equatorial Ocean and may intensify.",
  url: "https://independent-news.test/weather/kaani-update"
};
assert.equal(rankNewsCrossCheckCandidates([singleAnchorCandidate], [cyclonePrimary], 4).length, 1,
  "a single distinctive event-name anchor may reach bounded original-page verification; article-body checks still decide acceptance");
const matchingCycloneCandidate = {
  title: "Cyclone Kaani forms over Indian Ocean, may intensify",
  snippet: "Cyclone Kaani formed over the East Equatorial Indian Ocean and may intensify into a severe storm.",
  url: "https://independent-news.test/weather/cyclone-kaani"
};
assert.equal(rankNewsCrossCheckCandidates([matchingCycloneCandidate], [cyclonePrimary], 4).length, 1,
  "a candidate with multiple distinctive event anchors must remain eligible for page verification");
const rankedCandidates = rankNewsCrossCheckCandidates([
  { title: "Weather forecast and temperature update", url: "https://indianexpress.com/weather" },
  { title: "AAP seeks Lok Sabha MP disqualification over Delimitation Bill", snippet: "AAP alleges cross-voting by MPs during the Delimitation Bill vote.", url: "https://thehindu.com/politics/aap-delimitation" },
  { title: "Local cricket tournament results", url: "https://bbc.com/sport/cricket" }
], [
  { title: "AAP seeks Lok Sabha MP's disqualification for cross-voting in favour of Delimitation Bill",
    snippet: "AAP alleges cross-voting by MPs during the Delimitation Bill vote.",
    url: "https://hindustantimes.com/politics/aap-delimitation-primary" }
], 2);
assert.equal(rankedCandidates[0].url, "https://thehindu.com/politics/aap-delimitation",
  "cross-check should prioritize RSS candidates sharing distinctive primary headline terms");
assert.equal(rankedCandidates.length, 1,
  "candidate ranking must exclude unrelated RSS articles instead of filling the fetch budget");
const hindiExciseCandidates = rankNewsCrossCheckCandidates([
  { title: "दिल्ली में शराब 25% तक महंगी होगी; नई आबकारी नीति मंजूर",
    snippet: "दिल्ली सरकार की नई आबकारी नीति को कैबिनेट ने मंजूरी दी। शराब की कीमतों में बढ़ोतरी होगी।",
    url: "https://bhaskar.com/delhi/excise-policy" },
  { title: "Two years after Assad, optimism gives way to realism in Syria",
    snippet: "Developments in Syria after Assad.", url: "https://bbc.co.uk/news/syria" }
], [
  { title: "Liquor price hike to licensing rules: Delhi approves new excise policy",
    snippet: "Delhi cabinet approves new excise policy; liquor prices are expected to rise.",
    url: "https://hindustantimes.com/delhi/excise-policy" }
], 4);
assert.ok(hindiExciseCandidates.some(item => item.url === "https://bhaskar.com/delhi/excise-policy"),
  "Hindi alternate headline about Delhi liquor/excise policy must rank against its English primary headline");
const strongEventStart = source.indexOf("function hasStrongEventMatch(primary, secondary) {");

const unrelatedCrossPrimaryMix = {
  title: "Bengaluru Punjab campaign update",
  snippet: "Bengaluru civic amenities and Punjab political leaders discussed a separate issue.",
  url: "https://independent-news.test/mixed/unrelated"
};
assert.deepEqual(rankNewsCrossCheckCandidates([unrelatedCrossPrimaryMix], [
  { title: "Bengaluru commercial growth needs roads and public transport", url: "https://thehindu.com/karnataka/roads" },
  { title: "AAP-BJP trade barbs over PM Punjab visit", url: "https://timesofindia.com/punjab/aap-bjp" }
], 4), [],
  "distinctive words from separate primary headlines must never be combined into a false match");
const samePublisherCandidate = {
  title: "Bengal police anti-corruption branch arrests top KMC official",
  snippet: "Kolkata Municipal Corporation official arrested in bribery case.",
  url: "https://thehindu.com/kolkata/kmc-arrest"
};
assert.deepEqual(rankNewsCrossCheckCandidates([samePublisherCandidate], [
  { title: "Bengal police anti-corruption branch arrest top KMC official over bribery allegations",
    url: "https://thehindu.com/kolkata/kmc-arrest-primary" }
], 4), [],
  "a same-publisher article cannot be selected as an independent corroborator");
const duplicatePrimaryCandidate = {
  title: "Cyclone Kaani forms over Indian Ocean",
  snippet: "Cyclone Kaani formed over the East Equatorial Indian Ocean.",
  url: "https://thehindu.com/weather/cyclone-kaani?utm_source=rss"
};
assert.deepEqual(rankNewsCrossCheckCandidates([duplicatePrimaryCandidate], [
  { title: "Cyclone Kaani formed over East Equatorial Indian Ocean",
    url: "https://thehindu.com/weather/cyclone-kaani" }
], 4), [],
  "canonical primary URLs must be excluded before secondary page fetching");
const strongEventEnd = source.indexOf("\n}", strongEventStart);
assert.ok(strongEventStart >= 0 && strongEventEnd > strongEventStart,
  "strict same-event matcher must exist");
const hasStrongEventMatch = new Function(
  "cleanText", "normalizeNewsEventTokens", "isSameBjpElectionInChargeEvent",
  source.slice(strongEventStart, strongEventEnd + 2) + "\nreturn hasStrongEventMatch;"
)(value => String(value || "").replace(/<[^>]*>/g, " ").trim(), normalizeNewsEventTokens, isSameBjpElectionInChargeEvent);
assert.equal(hasStrongEventMatch(
  { title: "Liquor price hike: Delhi approves new excise policy",
    articleEvidence: "Delhi cabinet approved a new excise policy. Liquor prices are expected to rise under the policy." },
  { title: "दिल्ली में शराब महंगी होगी, नई आबकारी नीति मंजूर",
    articleEvidence: "दिल्ली सरकार की नई आबकारी नीति को कैबिनेट ने मंजूरी दी। शराब की कीमतों में बढ़ोतरी होगी।" }
), true, "strict event matching must recognize Hindi-English reports of the same event using shared event anchors");
const sparseHeadlineCandidate = rankNewsCrossCheckCandidates([
  { title: "Cyclone Kaani likely to form tomorrow", url: "https://indianexpress.com/story/kaani" },
  { title: "Delhi police seize contraband worth crore", url: "https://bbc.com/story/crore" }
], [
  { title: "Cyclone Kaani update: deep depression strengthens", url: "https://thehindu.com/story/primary" }
], 4);
assert.ok(sparseHeadlineCandidate.some(item => item.url.endsWith("/kaani")),
  "one distinctive event-name anchor should allow a sparse RSS headline to reach original-page verification");
assert.ok(!sparseHeadlineCandidate.some(item => item.url.endsWith("/crore")),
  "generic news terms must not qualify as a distinctive one-token discovery anchor");
const singleAnchorAlternate = rankNewsCrossCheckCandidates([
  { title: "Keralam Assembly passes resolution rejecting Centre delimitation bill", url: "https://indianexpress.com/story/kerala-delimitation" }
], [
  { title: "Kerala Assembly rejects Centre's Delimitation Bill, Congress and Left join hands",
    url: "https://news18.com/story/kerala-delimitation" }
], 2);
assert.ok(singleAnchorAlternate.some(item => item.url.endsWith("/kerala-delimitation")),
  "a single distinctive event anchor must allow alternate-headline coverage to reach original-page verification");
assert.equal(rankedCandidates[0].url, "https://thehindu.com/politics/aap-delimitation",
  "only an event-relevant candidate should reach original-page verification");
const publisherDiversified = rankNewsCrossCheckCandidates([
  { title: "AAP disqualification over Delimitation Bill report", url: "https://thehindu.com/story/a" },
  { title: "AAP disqualification over Delimitation Bill report", url: "https://thehindu.com/story/b" },
  { title: "AAP disqualification over Delimitation Bill report", url: "https://indianexpress.com/story/c" },
  { title: "AAP disqualification over Delimitation Bill report", url: "https://bbc.co.uk/story/d" }
], [
  { title: "AAP seeks Lok Sabha MP's disqualification for cross-voting in favour of Delimitation Bill",
    url: "https://thehindu.com/story/primary" }
], 3);
assert.ok(publisherDiversified.some(item => item.url === "https://indianexpress.com/story/c" ||
  item.url === "https://bbc.co.uk/story/d"),
  "cross-check ranking must prioritize publishers absent from primary coverage");
assert.ok(!publisherDiversified.slice(0, 2).every(item => item.url.startsWith("https://thehindu.com/")),
  "primary publisher duplicates must not consume the initial cross-check fetch slots");

assert.ok(source.includes("crossCandidates, [primary], 8, localRankingDiagnostics"),
  "RSS candidates must be ranked separately for each primary event before original-page fetching");
assert.match(source, /primaryArticlePages: enrichedPrimaryCandidates\.map/,
  "primary page audit must include every attempted fetch, not only accepted readable pages");
assert.match(source, /crossCheckDiagnostics: newsCrossCheckDiagnostics/,
  "execution diagnostics must expose the full cross-check audit to the app");

const crossQueriesStart = source.indexOf("function buildNewsCrossCheckQueries(item) {");
const crossQueriesEnd = source.indexOf("\n}", crossQueriesStart);
assert.ok(crossQueriesStart >= 0 && crossQueriesEnd > crossQueriesStart, "cross-check query expansion helper must exist");
const buildNewsCrossCheckQueries = new Function(
  "cleanText", "buildNewsCrossCheckQuery",
  source.slice(crossQueriesStart, crossQueriesEnd + 2) + "\nreturn buildNewsCrossCheckQueries;"
)(value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim(), buildNewsCrossCheckQuery);
const expandedQueries = buildNewsCrossCheckQueries({
  title: "AAP seeks Lok Sabha MP's disqualification for cross-voting in favour of Delimitation Bill"
});
assert.equal(expandedQueries.length, 2, "cross-check should try a bounded term query and headline phrase query");
assert.match(expandedQueries[0], /delimitation/i, "expanded term query must preserve the distinctive event term");
assert.match(expandedQueries[1], /^".+"$/, "second query must use the original headline phrase");
const strictPrimaryDiscoveryStart = source.indexOf("const primaryDiscoveryCandidates = filterRelevantSearchResults(");
const strictPrimaryDiscoveryEnd = source.indexOf(";", strictPrimaryDiscoveryStart);
assert.ok(strictPrimaryDiscoveryStart >= 0 && strictPrimaryDiscoveryEnd > strictPrimaryDiscoveryStart);
assert.ok(source.slice(strictPrimaryDiscoveryStart, strictPrimaryDiscoveryEnd).includes('          false,\n          requestedNewsScope'),
  "strict India primary discovery must enforce the requested geography instead of admitting global headlines");
// Strict primary discovery must run even when the first search/enrichment pool is empty.
assert.match(source, /if \(isCurrentNewsQuestion && requestsIndependentNewsConfirmation\(userText\)\) \{[\s\S]{0,500}const rssPrimaryDiscovery = await searchPublisherRssFallback\(\)/,
  "RSS primary discovery must not be gated by non-empty initial search results");

assert.match(source, /const rssPrimaryDiscovery = await searchPublisherRssFallback\(\)/,
  "independent-news cross-check must use publisher-operated RSS");
assert.match(source, /for \(const primary of crossCheckTargets\)[\s\S]*?rankNewsCrossCheckCandidates\(\s*crossCandidates, \[primary\], 8, localRankingDiagnostics\s*\)/,
  "RSS candidates must be ranked separately for each primary event before original-page fetching");
assert.match(source, /enrichNewsArticleEvidence\(crossCandidates, 12\)/,
  "RSS cross-check must open up to 12 selected original articles");
assert.match(source, /const gdeltResponses = \[\];[\s\S]*for \(const target of gdeltTargets\)/,
  "event-specific GDELT cross-check must avoid parallel rate-limit bursts");

const egyptStories = groupNewsByEvent([
  {
    title: "Egypt train collision kills four", url: "https://www.example-one.com/world/egypt-train", publisher: "Example One",
    publishedAt: "2026-11-08T14:00:00Z", articleFetchStatus: "opened",
    articleEvidence: "Egyptian railway authorities said a passenger train collided with a freight train near a regional junction. Emergency crews responded and officials opened an investigation. The transport ministry said services on the route were temporarily affected while inspectors assessed the track. Local officials said the cause had not yet been determined.",
    snippet: "A train collision in Egypt."
  },
  {
    title: "Four dead after Egypt train crash", url: "https://www.example-two.com/news/egypt-rail", publisher: "Example Two",
    publishedAt: "2026-11-08T14:30:00Z", articleFetchStatus: "opened",
    articleEvidence: "Residents and passengers described a loud impact near the railway line in northern Egypt. The newspaper reported that the crash involved two trains and that authorities were examining the circumstances. Emergency services were cited about the response, while investigators had not released a final explanation. Rail operators said affected services were being reviewed.",
    snippet: "Egypt train crash update."
  }
]);
assert.equal(egyptStories.length, 1, "different publisher headlines for the same Egypt train crash must be grouped");
assert.equal(egyptStories[0].corroboratingSources.length, 1, "the second publisher must be retained as corroborating coverage");
assert.equal(detectNewsWireAgency({ title: "PTI reports: RBI announces policy decision" }), "PTI",
  "PTI attribution must be detected");
assert.equal(detectNewsWireAgency({ articleEvidence: "According to Reuters, officials said..." }), "",
  "a passing Reuters mention in article body evidence must not be treated as a wire byline");
assert.equal(detectNewsWireAgency({ byline: "Reuters Staff" }), "Reuters",
  "explicit Reuters byline metadata must be detected");
assert.equal(detectNewsWireAgency({ title: "Local officials announce new policy" }), "",
  "unattributed original reporting must not be assigned a wire agency");
const syndicatedStories = groupNewsByEvent([
  { title: "PTI: Egypt train collision kills four", url: "https://www.example-one.com/world/egypt-train", publisher: "Example One", publishedAt: "2026-11-08T14:00:00Z" },
  { title: "Egypt train crash kills four: PTI", url: "https://www.example-two.com/news/egypt-rail", publisher: "Example Two", publishedAt: "2026-11-08T14:30:00Z" }
]);
assert.equal(syndicatedStories.length, 1, "same wire story across publishers must remain one event");
assert.equal(syndicatedStories[0].corroboratingSources.length, 0,
  "the same PTI wire story on two domains must not be counted as corroborating coverage");
const uncertainWireStories = groupNewsByEvent([
  { title: "PTI: Egypt train collision kills four", url: "https://www.example-one.com/world/egypt-train", publisher: "Example One" },
  { title: "Four dead after Egypt train crash", url: "https://www.example-two.com/news/egypt-rail", publisher: "Example Two" }
]);
assert.equal(uncertainWireStories[0].corroboratingSources.length, 0,
  "if only one article exposes wire attribution, independence must remain unresolved");
const amsterdamStories = groupNewsByEvent([
  { title: "Gaza march draws crowd in Amsterdam", url: "https://www.example-one.com/world/amsterdam-march", publisher: "Example One" },
  { title: "Amsterdam hosts protest over Gaza", url: "https://www.example-two.com/world/gaza-protest", publisher: "Example Two" }
]);
assert.equal(amsterdamStories.length, 1, "different headlines for the same Amsterdam Gaza protest must be grouped");
const separateStories = groupNewsByEvent([
  { title: "Egypt train collision kills four", url: "https://www.example-one.com/world/egypt-train" },
  { title: "Egypt election results announced", url: "https://www.example-two.com/world/egypt-election" }
]);
assert.equal(separateStories.length, 2, "unrelated news in the same country must not be merged");
const recurringRailStories = groupNewsByEvent([
  { title: "Egypt train collision kills four", url: "https://www.example-one.com/world/egypt-train", publisher: "Example One", publishedAt: "2026-11-01T14:00:00Z" },
  { title: "Four dead after Egypt train crash", url: "https://www.example-two.com/news/egypt-rail", publisher: "Example Two", publishedAt: "2026-11-06T14:00:00Z" }
]);
assert.equal(recurringRailStories.length, 2, "similar recurring event headlines more than 72 hours apart must remain separate");


// Publisher RSS XML parser regression: capture ordinary text between XML tags.
const rssTagStart = source.indexOf("function rssTagValue(block, tagNames) {");
const rssTagEnd = source.indexOf("\nasync function searchPublisherRssFallback", rssTagStart);
assert.ok(rssTagStart >= 0 && rssTagEnd > rssTagStart, "RSS tag helper must exist");
const rssTagValue = new Function(source.slice(rssTagStart, rssTagEnd) + "\nreturn rssTagValue;")();
assert.equal(rssTagValue("<item><title>India announces new policy</title><pubDate>Tue, 24 Nov 2026 08:00:00 GMT</pubDate></item>", ["title"]), "India announces new policy", "RSS parser must capture normal text, not only whitespace or literal S characters");
assert.equal(rssTagValue("<item><description><![CDATA[Useful news summary]]></description></item>", ["description"]), "<![CDATA[Useful news summary]]>", "RSS parser must preserve CDATA for the XML decoder");

// Provider fan-out regressions: avoid GDELT 429 bursts and thirty concurrent
// RSS timeouts while preserving multiple independent publisher organizations.
const rssFallbackStart = source.indexOf("async function searchPublisherRssFallback() {");
const rssFallbackEnd = source.indexOf("\nfunction getGdeltNewsQuery", rssFallbackStart);
assert.ok(rssFallbackStart >= 0 && rssFallbackEnd > rssFallbackStart, "RSS fallback implementation must exist");
const rssFallbackSource = source.slice(rssFallbackStart, rssFallbackEnd);
assert.match(rssFallbackSource, /const timeout = setTimeout\(\(\) => controller\.abort\(\), 10000\)/, "RSS feed timeout must allow a bounded ten-second response window");
assert.match(rssFallbackSource, /indianexpress\.com[\s\S]*thehindu\.com[\s\S]*bbc\.co\.uk[\s\S]*pib\.gov\.in[\s\S]*livehindustan\.com[\s\S]*amarujala\.com/, "RSS fallback must retain independent national, international, official and Hindi publishers");
assert.equal((rssFallbackSource.match(/url: "https:\/\//g) || []).length, 10, "RSS fallback must retain ten publisher feeds while batching requests in groups of at most six");
assert.match(rssFallbackSource, /for \(let offset = 0; offset < feeds\.length; offset \+= 6\)[\s\S]*feeds\.slice\(offset, offset \+ 6\)/, "RSS requests must run in batches of at most six");
assert.match(source, /for \(const primary of crossCheckTargets\)[\s\S]*?rankNewsCrossCheckCandidates\(\s*crossCandidates, \[primary\], 8, localRankingDiagnostics\s*\)/, "RSS cross-check must prioritize relevant candidates independently for each primary event");
assert.match(source, /interleaveNewsCandidatesByPrimary\(candidatesByPrimary, 12\)/, "round-robin selection must not exceed the 12-page enrichment budget");
assert.match(source, /sameBjpFiveStateAppointment\(primary\.item, item\)/, "alternate-headline exception must use the explicit same-event rule for the primary under evaluation");
assert.match(source, /\(\(entry\.distinctiveTitle >= 1 && entry\.distinctivePrimaryMatchCount === 1\) \|\|\s*sameBjpFiveStateAppointment\(entry\.matchedPrimary, entry\.item\)\)/, "one distinctive title anchor must be tied to exactly one primary; snippet overlap alone cannot mix primary events");
assert.match(source, /const directlyMatched = validCrossCandidates[\s\S]{0,500}getQualifiedNewsCorroborators\(\{[\s\S]{0,160}corroboratingSources: \[candidate\][\s\S]{0,100}\}\)/, "each opened secondary must also be tested directly against each primary through the unchanged strict final qualification gate");
assert.match(source, /enrichNewsArticleEvidence\(crossCandidates, 12\)/, "RSS cross-check must verify up to 12 selected original article pages");
const crossCheckBlockStart = source.indexOf("const crossCheckTargets = baseItems.filter");
const crossCheckBlockEnd = source.indexOf("const rssFeedStatusCounts = {}", crossCheckBlockStart);
assert.ok(crossCheckBlockStart >= 0 && crossCheckBlockEnd > crossCheckBlockStart, "event-specific secondary discovery block must exist");
const crossCheckBlock = source.slice(crossCheckBlockStart, crossCheckBlockEnd);
assert.match(crossCheckBlock, /crossCheckTargets\.slice\(0, 3\)/, "event-specific GDELT lookup must be capped at three stories per request");
assert.match(crossCheckBlock, /maxRecords:\s*10/, "event-specific GDELT lookups must request at most ten discovery leads");
assert.match(crossCheckBlock, /gdeltResponses\.flatMap\(result => result\.results \|\| \[\]\)/, "event-specific GDELT leads must join publisher RSS leads before strict article verification");


// News fallback must search the requested geography and interleave publisher RSS
// with GDELT so a large un-enrichable index batch cannot crowd it out.
const gdeltQueryStart = source.indexOf("function getGdeltNewsQuery(scope) {");
const gdeltQueryEnd = source.indexOf("\nasync function searchGdeltNewsFallback", gdeltQueryStart);
assert.ok(gdeltQueryStart >= 0 && gdeltQueryEnd > gdeltQueryStart, "GDELT query helper must exist");
const getGdeltNewsQuery = new Function(source.slice(gdeltQueryStart, gdeltQueryEnd) + "\nreturn getGdeltNewsQuery;")();
assert.match(getGdeltNewsQuery("Bihar"), /Bihar.*Patna.*Siwan/, "Bihar fallback must search Bihar locations, not India-wide news");
assert.equal(getGdeltNewsQuery("Patna"), "Patna", "Patna fallback must be locally scoped");
assert.match(getGdeltNewsQuery("world"), /NOT India/, "world-only fallback must exclude India-only stories");
const gdeltRssInterleaveStart = source.indexOf("const combined = [];");
const gdeltRssInterleave = source.indexOf("if (gdeltItems[i]) combined.push(gdeltItems[i]);", gdeltRssInterleaveStart);
const rssProviderInterleave = source.indexOf("if (rssItems[i]) combined.push(rssItems[i]);", gdeltRssInterleaveStart);
assert.ok(gdeltRssInterleaveStart >= 0 && gdeltRssInterleave > gdeltRssInterleaveStart && rssProviderInterleave > gdeltRssInterleave && rssProviderInterleave - gdeltRssInterleaveStart < 500, "GDELT and RSS candidates must be interleaved");
assert.match(source, /geographicScope: requestedNewsScope/, "the requested geography must reach the fallback provider");
assert.match(source, /publishedAt: getTrustedNewsPublishedAt\(item\.feedPublishedAt, pagePublishedAt, pageUpdatedAt\)/, "publication time must reconcile RSS pubDate against publisher page publication and update metadata");
assert.doesNotMatch(source, /publicationDateSource:[^\n]*search_provider_date/, "search-provider timestamps must never be labeled as publisher publication time");
assert.match(source, /publicationDateSource: item\.feedPublishedAt \? "publisher_rss_pubdate"/, "news diagnostics must identify publisher RSS as the publication-date source");
assert.ok(source.includes("const datedFeedResults = searchResults.filter(item =>") && source.includes("item?.feedPublishedAt && Number.isFinite(Date.parse(item.feedPublishedAt))"), "all publisher-RSS dated candidates must be retained before HTML enrichment");
assert.ok(source.includes("const undatedCandidates = searchResults.filter(item =>") && source.includes(".slice(0, globalNewsDigest ? 6 : 4)"), "only a bounded number of undated candidates should require slow page enrichment");
assert.ok(source.includes("async function enrichNewsArticleEvidence(results, maxCandidates = 12)") && source.includes(".slice(0, Math.max(1, Math.min(12, maxCandidates)))"), "selected publisher-RSS and undated articles must both undergo bounded article-page title verification");
assert.ok(source.includes("for (let offset = 0; offset < candidates.length; offset += 3)") && source.includes("Promise.all(batch.map(async item =>"), "article page enrichment must use sequential batches of at most three concurrent fetches");

assert.ok(source.includes("const originalHost = originalUrl.hostname.toLowerCase()") && source.includes("host === originalHost"),
  "article redirects must stay on the original hostname");
assert.ok(source.includes("redirectCount >= 2"),
  "article fetching must enforce a strict maximum of two redirects");
assert.ok(source.includes('articleFetchStatus: "unsafe_redirect"'),
  "cross-publisher, non-HTTPS and unsafe redirects must be rejected");
assert.ok(source.includes('articleFetchStatus: "redirect_limit"'),
  "redirect loops and excessive redirect chains must fail explicitly");
assert.ok(source.includes('redirect: "manual"'),
  "article redirects must be validated manually rather than followed automatically");

assert.match(source, /अंतरराष्ट्रीय कवरेज कम है/, "global coverage warning must identify missing international coverage");
assert.match(source, /भारत-केंद्रित कवरेज कम है/, "global coverage warning must identify missing India coverage");

// Conversation-quality prompt regressions: keep contextual follow-ups and
// consistent AI boundaries, age-appropriate earning, research honesty and
// concise mental-health guidance in the shared chat system prompt.
assert.ok(source.includes("छोटे और अधूरे follow-up का संदर्भ"), "short follow-ups must be resolved from recent conversation context");
assert.ok(source.includes("उपयोगकर्ता \"क्या मैं कमा सकता हूँ?\" पूछे") && source.includes("सीधे सुरक्षित और व्यावहारिक कमाई के विकल्प बताओ"), "the earning -> money follow-up must be handled without a redundant clarification");
assert.ok(source.includes("अंग्रेज़ी में अचानक मना मत करो") && source.includes("दोस्ताना AI साथी"), "love and friendship answers must remain consistent and preserve AI boundaries");
assert.ok(source.includes("शोध में मदद") && source.includes("खोज वास्तव में न हुई हो तो स्रोत देखने का दावा मत करो"), "research capability must be described honestly");
assert.ok(source.includes("2–4 सरल, व्यावहारिक कदम") && source.includes("लंबी दस-बिंदु सूची"), "mental-health answers must be concise and empathetic");
assert.ok(source.includes("क्रमांक दोहराकर") && source.includes("छोटे सवाल का जवाब 1–3 वाक्यों में"), "response length and repeated numbering must be controlled");


// PR #114 factual-answer guardrails: keep the historical, Indian-society,
// geography, source-honesty and location-ambiguity protections in regression tests.
for (const rule of [
  "इतिहास के उत्तरों में सभ्यता, संस्कृति, समाज, राजवंश, साम्राज्य और औपनिवेशिक शासन को अलग-अलग अवधारणाएँ मानो।",
  "मौर्य, गुप्त और मुगल को साम्राज्य/राजवंश के रूप में बताओ",
  "संविधान की आठवीं अनुसूची में 22 अनुसूचित भाषाएँ हैं",
  "जातियों की कुल संख्या या \"16 प्रमुख जाति-समूह\" जैसी संख्या अनुमान से कभी मत बनाओ।",
  "थार मरुस्थल मुख्यतः उत्तर-पश्चिम भारत में है, दक्षिण भारत में नहीं",
  "ओशो या किसी अन्य वक्ता के बारे में \"600 से अधिक पुस्तकें लिखीं\" जैसा दावा मत दो",
  "Wikipedia या Britannica का नाम केवल तभी स्रोत बताओ जब उसी उत्तर के लिए वास्तव में संबंधित लेख देखा और सत्यापित किया हो।",
  "स्रोत\" का दिखावा, नकली उद्धरण या मनगढ़ंत लिंक मत दो।",
  "\"अभी हम कहाँ हैं?\" जैसे वाक्य का अर्थ संदर्भ से स्पष्ट न हो तो पहले छोटा स्पष्टीकरण पूछो",
  "विनाशकारी घटनाओं के उदाहरणों की सूची, संभावित तरीकों, साधनों, कमजोरियों या बड़े पैमाने पर नुकसान की परिस्थितियों का वर्णन मत करो"
]) {
  assert.ok(source.includes(rule), "PR #114 factual safeguard must remain in the system prompt: " + rule);
}


// Deterministic Osho place-name guards must intercept ambiguous place questions.
assert.ok(source.includes("function isOshoNagarPlaceQuestion(text)"));
assert.ok(source.includes("function isOshoNewYorkCenterQuestion(text)"));
assert.ok(source.includes("immediatelyPreviousTurnIsOshoNagar"));
assert.ok(source.includes("function hasOshoNagarLocationMisinformation(text)"));
assert.ok(source.includes("hasOshoNagarLocationMisinformation(priorAssistant.content)"));
assert.ok(source.includes("const priorOshoNagarMisinfo = immediatelyPreviousTurnIsOshoNagar"));
assert.ok(source.includes("const followup = immediatelyPreviousTurnIsOshoNagar"));
assert.ok(source.includes("neutralFollowup + (priorOshoNagarMisinfo ? correction : \"\")"));
assert.ok(source.includes("पिछले उत्तर में गुजरात/अहमदाबाद और जनगणना की जानकारी बिना पुष्टि के दी गई थी"));
assert.ok(source.includes("ऐतिहासिक रूप से हाँ। Osho News के 24 जून 2018 के लेख के अनुसार, न्यूयॉर्क में ओशो की ध्यान गतिविधियाँ 1977 से थीं"));
  assert.ok(source.includes("Padma Meditation & Holistic Centre, 6 West 14th Street पर खुला"));
  assert.ok(source.includes("आज (वर्तमान समय में) यह केंद्र चालू है या नहीं, इसकी विश्वसनीय ताज़ा पुष्टि मेरे पास नहीं है"));
assert.ok(source.includes("function isOshoNewYorkCenterFollowup(text)"));
assert.ok(source.includes("immediatelyPreviousTurnIsOshoNewYork"));
assert.ok(source.includes("15 East 12th Street पते और केंद्र के बंद होने के दावे की भी पुष्टि नहीं मिली; उन्हें सही न मानें"));
assert.ok(source.includes("https://www.oshonews.com/2018/06/24/padma-nyc-meditation-center/"), "Expose the original Osho News article as a source link");
assert.ok(source.includes('publisher: "Osho News"'));
assert.ok(source.includes('publishedAt: "2018-06-24"'));
  assert.ok(!source.includes("उसके स्थापना-वर्ष के दावे की मैं अभी विश्वसनीय स्रोत से पुष्टि नहीं कर पा रहा हूँ"));
assert.ok(!source.includes("पहले दिया गया स्थापना-वर्ष स्वतंत्र पुष्टि के बिना प्रमाणित न मानें"), "Do not append a correction when no earlier year was stated");

// Osho place-name and biography regressions: prevent fabricated "Osho Nagar"
// locations, unrelated census entries, and unsupported claims about centers.
for (const rule of [
  "ओशो के जीवन और उनसे जुड़े स्थानों पर विशेष सावधानी रखो",
  "\"ओशो नगर\", \"ओ नगर\", \"ओशो का नगर\" या मिलते-जुलते अस्पष्ट स्थान-नाम को अपने-आप भोपाल, बिहार या किसी अन्य जगह से मत जोड़ो।",
  "\"ओशो नगर\" को \"रजनीशपुरम\" मत समझो।",
  "गाँव, ब्लॉक, जनसंख्या, जिला या Census का विवरण तभी दो जब ठीक उसी स्थान की आधिकारिक/विश्वसनीय प्रविष्टि सत्यापित हो।",
  "रजनीशपुरम को ओरेगन, अमेरिका में 1980 के दशक के दौरान ओशो के अनुयायियों द्वारा विकसित समुदाय के रूप में बताओ",
  "न्यूयॉर्क में ओशो न्यूज़ के ऐतिहासिक लेखों के अनुसार ध्यान गतिविधियाँ 1977 से थीं; Satya Priya ने Barrow Street स्थित अपने घर में केंद्र शुरू किया था और 1 जुलाई 2018 को Padma Meditation & Holistic Centre, 6 West 14th Street पर खुला। इसे ऐतिहासिक जानकारी के रूप में बताओ; आज भी वही केंद्र या पता चालू है, ऐसा बिना ताज़ा पुष्टि के मत कहो। अन्य शहरों के केंद्रों का दावा अनुमान से मत करो।"
]) {
  assert.ok(source.includes(rule), "Osho place-name safeguard must remain in the system prompt: " + rule);
}

// Full-test regressions: Newton, 1857, fractions, context isolation and user-safe search failures.

assert.ok(source.includes("function solveNewtonFirstLawQuestion(text)"), "Newton's first law must have a deterministic correct Hindi answer");
assert.ok(source.includes("न्यूटन का पहला गति नियम (जड़त्व का नियम)"), "Newton's first law must use the correct Hindi name");
assert.ok(source.includes("function solveRevolt1857Question(text)"), "1857 causes must use a deterministic fact-checked answer");
assert.ok(source.includes("function solveFractionPercentQuestion(text)"), "fraction-to-percent questions must have a deterministic solver");
assert.ok(source.includes("return match[1] + \"/\" + match[2] + \" = \" + percent + \"%\""), "fraction conversion must include the percentage sign");
assert.ok(source.includes("पुराने संदेशों की सामग्री को वर्तमान प्रश्न का उत्तर समझकर न दोहराओ"), "the latest user question must not be polluted by previous-turn answers");
assert.ok(source.includes("HTTP कोड, प्रदाता के आंतरिक नाम, खाते के क्रेडिट, RSS/GDELT diagnostics"), "search provider diagnostics must stay out of normal user-facing answers");

// Follow-up regression tests from the user's full app test.
assert.ok(source.includes("function solveConstitution10MarkQuestion(text)"), "10-mark constitution answers must use a deterministic fact-checked template");
assert.ok(source.includes("मौलिक अधिकारों के 6 व्यापक वर्ग") || source.includes("मौलिक अधिकारों के छह"), "constitution guidance must use six broad classes of fundamental rights");
assert.ok(source.includes("मौलिक कर्तव्य 11 हैं"), "constitution guidance must state eleven fundamental duties");
assert.ok(source.includes("function isBiharCapitalQuestion(text)"), "Bihar capital questions must be isolated from old conversation history");
assert.ok(source.includes("const isEducationNewsQuestion = isCurrentNewsQuestion") &&
  source.includes("India latest education news published today: school education, universities and colleges"),
  "current education-news requests must use a focused India education search instead of the general news digest");
assert.ok(source.includes("function isEducationNewsQuery(query)") &&
  source.includes("function isEducationNewsItem(item)"),
  "education-news requests must have a dedicated final relevance validator");
assert.ok(source.includes("educationRequest && !/") &&
  source.includes("isEducationNewsQuery(query) && !isEducationNewsItem(item)"),
  "irrelevant search results must be removed from both model context and final news output for education-news requests");
assert.ok(source.includes("reply: \"बिहार की राजधानी पटना है।\""), "Bihar capital must return a clean deterministic answer");
assert.ok(source.includes("refersToPriorContext"), "old chat history must be passed only for explicit follow-ups");
assert.ok(source.includes("के लिए आज ही प्रकाशित और तारीख-जाँचे गए भरोसेमंद समाचार परिणाम नहीं मिले। बिना पुष्टि वाली खबरें शामिल नहीं की गई हैं।"), "news search failures must not expose provider diagnostics");

// Execute the real deterministic handlers: the user's exact wording must match,
// and the answer must contain correct rights/duties counts without stale totals.
const constitutionStart = source.indexOf("function solveConstitution10MarkQuestion(text) {");
const constitutionEnd = source.indexOf("\nfunction isBiharCapitalQuestion(text) {", constitutionStart);
assert.ok(constitutionStart >= 0 && constitutionEnd > constitutionStart, "constitution solver must be extractable");
const constitutionSolver = new Function(source.slice(constitutionStart, constitutionEnd) + "\nreturn solveConstitution10MarkQuestion;")();
const constitutionAnswer = constitutionSolver("भारतीय संविधान पर 10 अंकों का उत्तर लिखो।");
assert.ok(constitutionAnswer, "the exact 10-mark wording must trigger the deterministic constitution answer");
assert.match(constitutionAnswer, /छह व्यापक श्रेणियों/);
assert.match(constitutionAnswer, /11 मौलिक कर्तव्य/);
assert.match(constitutionAnswer, /26 नवंबर 1949/);
assert.match(constitutionAnswer, /26 जनवरी 1950/);
assert.doesNotMatch(constitutionAnswer, /13 मौलिक अधिकार|448 अनुच्छेद|8 अनुसूचियाँ/);

const biharStart = source.indexOf("function isBiharCapitalQuestion(text) {");
const biharEnd = source.indexOf("\nfunction solveNewtonFirstLawQuestion(text) {", biharStart);
const biharMatcher = new Function(source.slice(biharStart, biharEnd) + "\nreturn isBiharCapitalQuestion;")();
assert.equal(biharMatcher("बिहार की राजधानी क्या है?"), true, "Bihar capital handler must match the exact Hindi question");

assert.ok(!source.includes("तकनीकी स्थिति: मुख्य खोज Exa HTTP"), "technical search diagnostics must not appear in the user-facing reply");

// Deterministic calendar arithmetic regressions: UTC date math avoids host timezone drift,
// while relative "today" is anchored to the Indian calendar date.
const calendarStart = source.indexOf("function solveWeekdaysInMonthQuestion(text, now = new Date()) {");
const calendarEnd = source.indexOf("\nfunction explicitlyRequestsWebSearch(", calendarStart);
assert.ok(calendarStart >= 0 && calendarEnd > calendarStart, "deterministic calendar helpers must exist");
const calendar = new Function(
  "INDIA_TIME_ZONE",
  source.slice(calendarStart, calendarEnd) + "\nreturn { solveCalendarDateQuestion, solveWeekdaysInMonthQuestion, solveWeekdaysInYearQuestion };"
)("Asia/Kolkata");
const hundredDays = calendar.solveCalendarDateQuestion("15 अगस्त 2026 से 100 दिन बाद कौन-सी तारीख और कौन-सा वार होगा?");
assert.match(hundredDays || "", /23 नवंबर 2026/, "15 August 2026 + 100 days must be 23 November 2026");
assert.match(hundredDays || "", /सोमवार/, "23 November 2026 must be Monday");
const thirtyDays = calendar.solveCalendarDateQuestion("आज 25 नवंबर 2026 है। आज से 30 दिन बाद कौन-सी तारीख और कौन-सा वार होगा?");
assert.match(thirtyDays || "", /25 दिसंबर 2026/, "25 November 2026 + 30 days must be 25 December 2026");
assert.match(thirtyDays || "", /शुक्रवार/, "25 December 2026 must be Friday");
const todayRelative = calendar.solveCalendarDateQuestion(
  "आज से 30 दिन बाद",
  new Date("2026-11-25T12:00:00.000Z")
);
assert.match(todayRelative || "", /25 दिसंबर 2026/, "today-relative arithmetic must use the Asia/Kolkata date");
assert.equal(calendar.solveCalendarDateQuestion("31 फरवरी 2026 से 10 दिन बाद"), null,
  "invalid calendar dates must be rejected instead of normalized");
assert.equal(calendar.solveCalendarDateQuestion("आज मौसम कैसा है?"), null,
  "ordinary questions must not trigger calendar arithmetic");
assert.match(source, /const calendarArithmeticReply = solveCalendarDateQuestion\(userText\)/,
  "calendar arithmetic must be intercepted deterministically before the model");

// Date phrasing and month-weekday queries must bypass free-form model guessing.
assert.equal(isDateQuestion("आज कवन सा दिन और तारीख है"), true,
  "common Bhojpuri date question must use the deterministic India date path");
assert.equal(isDateQuestion("आज कौन-सा दिन और तारीख है"), true,
  "combined Hindi date-and-weekday question must be recognized");
assert.equal(isDateQuestion("आज की तारीख क्या है और आज कौन-सा वार है?"), true,
  "combined date-first question must use deterministic India date and weekday");
assert.equal(isDateQuestion("आज की तारीख क्या है और आज कौन-सा वार है?”"), true,
  "curly closing quote must not bypass deterministic India date and weekday");
assert.equal(isDateQuestion("आज की तारीख क्या है और आज कौन-सा वार है? भारत के स्थानीय समय के अनुसार बताओ।"), true,
  "India-local-time qualifier must not bypass deterministic India date and weekday");
assert.equal(isDateQuestion("आज की तारीख क्या है और आज कौन-सा वार है? भारतीय समय के अनुसार बताइए"), true,
  "Indian-time qualifier must use deterministic India date and weekday");

const novemberFridays = calendar.solveWeekdaysInMonthQuestion(
  "इस महीने में शुक्रवार कब है",
  new Date("2026-11-25T12:00:00.000Z")
);
assert.match(novemberFridays || "", /6 नवंबर, 13 नवंबर, 20 नवंबर, 27 नवंबर/,
  "November 2026 Fridays must be calculated from the calendar, not guessed");
const explicitNovemberFridays = calendar.solveWeekdaysInMonthQuestion("नवंबर 2026 के शुक्रवार कब हैं");
assert.match(explicitNovemberFridays || "", /6 नवंबर, 13 नवंबर, 20 नवंबर, 27 नवंबर/,
  "explicit month and year weekday lookup must return all matching dates");

const sundays2027 = calendar.solveWeekdaysInYearQuestion(
  "2027 में 1 जनवरी से 31 दिसंबर तक कुल कितने रविवार होंगे? सभी रविवारों की तारीखें बताओ।"
);
assert.match(sundays2027 || "", /2027 में कुल 52 रविवार होंगे/, "2027 must contain 52 Sundays");
assert.match(sundays2027 || "", /जनवरी: 3 जनवरी, 10 जनवरी, 17 जनवरी, 24 जनवरी, 31 जनवरी/, "January 2027 Sundays must all be listed");
assert.match(sundays2027 || "", /फरवरी: 7 फरवरी, 14 फरवरी, 21 फरवरी, 28 फरवरी/, "February 2027 Sundays must all be listed");
assert.match(sundays2027 || "", /दिसंबर: 5 दिसंबर, 12 दिसंबर, 19 दिसंबर, 26 दिसंबर/, "December 2027 Sundays must all be listed");
assert.equal(calendar.solveWeekdaysInYearQuestion("आज मौसम कैसा है?"), null,
  "year weekday solver must not intercept unrelated questions");



// Education-news final-boundary and IST publication-time regressions.
const educationQueryStart = source.indexOf("function isEducationNewsQuery(query) {");
const educationItemStart = source.indexOf("function isEducationNewsItem(item) {");
const educationItemEnd = source.indexOf("\n}", educationItemStart);
assert.ok(educationQueryStart >= 0 && educationItemStart > educationQueryStart && educationItemEnd > educationItemStart,
  "education-news query and item validators must be available");
const educationValidators = new Function("cleanText",
  source.slice(educationQueryStart, educationItemEnd + 2) +
  "\nreturn { isEducationNewsQuery, isEducationNewsItem };"
)(value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\\s+/g, " ").trim());
const exactEducationPrompt = "आज भारत की शिक्षा से जुड़ी 3 ताज़ा खबरें खोजो। हर खबर के लिए दो स्वतंत्र समाचार संस्थानों से पुष्टि करो।";
assert.equal(educationValidators.isEducationNewsQuery(exactEducationPrompt), true,
  "the user's exact education-news request must activate education-only filtering");
assert.equal(educationValidators.isEducationNewsQuery("आज भारत की 5 ताज़ा खबरें खोजो"), false,
  "a general news request must not be mistaken for an education-only request");
assert.equal(educationValidators.isEducationNewsItem({
  title: "CBSE announces Class 10 board examination schedule",
  snippet: "The Central Board of Secondary Education released the timetable."
}), true, "a direct school examination story must pass education relevance filtering");
assert.equal(educationValidators.isEducationNewsItem({
  title: "RBI announces new monetary policy",
  snippet: "The central bank changed its policy rate."
}), false, "an unrelated economy story must fail education relevance filtering");

const publicationFormatStart = source.indexOf("function formatNewsPublishedAt(value) {");
const publicationFormatEnd = source.indexOf("\n}", publicationFormatStart);
assert.ok(publicationFormatStart >= 0 && publicationFormatEnd > publicationFormatStart,
  "publication-time formatter must exist");
const formatNewsPublishedAt = new Function("INDIA_TIME_ZONE",
  source.slice(publicationFormatStart, publicationFormatEnd + 2) +
  "\nreturn formatNewsPublishedAt;"
)("Asia/Kolkata");
assert.ok(formatNewsPublishedAt("2026-12-06T02:59:00.000Z").includes("08:29"),
  "publication time must be rendered in IST, not UTC");
assert.equal(formatNewsPublishedAt("not-a-date"), "प्रकाशित तारीख उपलब्ध नहीं",
  "invalid publication timestamps must not be presented as real dates");
assert.ok(source.includes("पिछले\\\\s*48") === false,
  "final education relevance check must not contain an over-escaped 48-hour pattern");

// Publisher-page publication metadata must be distinct from modified metadata.
const publishedDateStart = source.indexOf("function extractNewsPublishedDateFromHtml(html, now = Date.now()) {");
const publishedDateEnd = source.indexOf("\n}", publishedDateStart);
assert.ok(publishedDateStart >= 0 && publishedDateEnd > publishedDateStart,
  "publisher publication-date extractor must exist");
const extractNewsPublishedDateFromHtml = new Function(
  source.slice(publishedDateStart, publishedDateEnd + 2) + "\nreturn extractNewsPublishedDateFromHtml;"
)();
assert.equal(
  extractNewsPublishedDateFromHtml('<meta property="article:published_time" content="2026-12-06T08:29:00+05:30"><meta property="article:modified_time" content="2026-12-06T09:15:00+05:30">'),
  "2026-12-06T02:59:00.000Z",
  "publication extractor must select published time and ignore later modified time"
);
assert.equal(
  extractNewsPublishedDateFromHtml('<meta property="article:modified_time" content="2026-12-06T09:15:00+05:30">'),
  "",
  "modified time alone must never be treated as original publication time"
);
assert.equal(
  extractNewsPublishedDateFromHtml('<meta property="article:published_time" content="2026-12-07T08:29:00+05:30">', Date.parse("2026-12-06T12:00:00Z")),
  "",
  "future publication timestamps must be rejected"
);

assert.equal(
  extractNewsPublishedDateFromHtml('<meta name="date" content="2026-12-06T08:29:00+05:30">'),
  "",
  "generic date metadata must not be treated as publisher-confirmed publication time"
);
assert.equal(
  extractNewsPublishedDateFromHtml('<meta property="article:published_time" content="2026-12-06T08:29:00+05:30"><meta name="date" content="2020-01-01T00:00:00Z">'),
  "2026-12-06T02:59:00.000Z",
  "ambiguous generic date metadata must not override the article publication timestamp"
);
assert.equal(
  extractNewsPublishedDateFromHtml('<script type="application/ld+json">{"datePublished":"2026-12-06T08:29:00+05:30"}</script><script type="application/ld+json">{"datePublished":"2020-01-01T00:00:00Z"}</script>'),
  "",
  "conflicting JSON-LD dates from related story cards must be rejected as ambiguous"
);
assert.equal(
  extractNewsPublishedDateFromHtml('<meta property="article:published_time" content="2026-12-06T08:29:00+05:30"><script type="application/ld+json">{"datePublished":"2020-01-01T00:00:00Z"}</script>'),
  "2026-12-06T02:59:00.000Z",
  "explicit article publication metadata must take priority over unrelated JSON-LD card dates"
);

// RSS pubDate must not be mistaken for publication when it duplicates "Last Updated".
const trustedPublishedStart = source.indexOf("function getTrustedNewsPublishedAt(feedPublishedAt, pagePublishedAt, pageUpdatedAt) {");
const trustedPublishedEnd = source.indexOf("\n}", trustedPublishedStart);
assert.ok(trustedPublishedStart >= 0 && trustedPublishedEnd > trustedPublishedStart,
  "RSS/page publication-time reconciliation helper must exist");
const getTrustedNewsPublishedAt = new Function(
  source.slice(trustedPublishedStart, trustedPublishedEnd + 2) + "\nreturn getTrustedNewsPublishedAt;"
)();
assert.equal(getTrustedNewsPublishedAt("2026-12-06T02:05:00.000Z", "", "2026-12-06T02:05:00.000Z"), "",
  "RSS pubDate identical to modified time must not be reported as publication");
assert.equal(getTrustedNewsPublishedAt("2026-12-06T02:05:00.000Z", "2026-12-06T01:00:00.000Z", "2026-12-06T02:05:00.000Z"), "2026-12-06T01:00:00.000Z",
  "explicit article publication metadata must win when RSS pubDate is its update time");
assert.equal(getTrustedNewsPublishedAt("2026-12-06T02:05:00.000Z", "", "2026-12-06T03:05:00.000Z"), "2026-12-06T02:05:00.000Z",
  "RSS publication time may be used when distinct from article update time");

// Publisher-page update-date extraction must be separate from original publication date.
const modifiedDateStart = source.indexOf("function extractNewsModifiedDateFromHtml(html, now = Date.now()) {");
const modifiedDateEnd = source.indexOf("\n}", modifiedDateStart);
assert.ok(modifiedDateStart >= 0 && modifiedDateEnd > modifiedDateStart,
  "publisher update-date extractor must exist");
const extractNewsModifiedDateFromHtml = new Function(
  source.slice(modifiedDateStart, modifiedDateEnd + 2) + "\nreturn extractNewsModifiedDateFromHtml;"
)();
assert.equal(
  extractNewsModifiedDateFromHtml('<meta property="article:modified_time" content="2026-12-06T08:29:00+05:30">'),
  "2026-12-06T02:59:00.000Z",
  "article modified time must be parsed and normalized to UTC for later IST display"
);
assert.equal(
  extractNewsModifiedDateFromHtml('<meta property="article:published_time" content="2026-12-06T08:29:00+05:30">'),
  "",
  "publication metadata must not be mistaken for an update timestamp"
);
assert.equal(
  extractNewsModifiedDateFromHtml('<meta property="article:modified_time" content="2026-12-06T14:02:04+05:30"><script type="application/ld+json">{"dateModified":"2026-12-06T17:13:00+05:30"}</script>'),
  "2026-12-06T08:32:04.000Z",
  "article-level modified metadata must take priority over unrelated JSON-LD article cards"
);
assert.equal(
  extractNewsModifiedDateFromHtml('<script type="application/ld+json">{"dateModified":"2026-12-06T14:02:04+05:30"}</script><script type="application/ld+json">{"dateModified":"2026-12-06T17:13:00+05:30"}</script>'),
  "",
  "multiple unrelated JSON-LD modified times must be treated as ambiguous"
);
assert.equal(
  extractNewsModifiedDateFromHtml('<meta property="article:modified_time" content="2026-12-06T14:02:04+05:30"><meta property="article:modified_time" content="2026-12-06T17:13:00+05:30">'),
  "",
  "conflicting article-level modified metadata must fail closed"
);
assert.match(source, /updatedAt: pageUpdatedAt \|\| ""/,
  "article enrichment must use only publisher-page modified time, never RSS publication/update fallback");
assert.match(source, /updateDateSource: pageUpdatedAt \? "publisher_page_metadata" : "missing"/,
  "update timestamp provenance must be publisher-page based");
assert.match(source, /function getVerifiedNewsUpdatedAt\(item\)/,
  "a verified update must be later than the publication timestamp");
assert.match(source, /अलग अपडेट समय उपलब्ध नहीं/,
  "final news output must explicitly disclose when publisher update time is unavailable");


// Every rendered news story must expose the requested link and confirmation fields.
assert.match(source, /\\nमूल लेख का सीधा लिंक: "/,
  "main news output must label the original article URL explicitly");
assert.match(source, /\\nदूसरी रिपोर्ट का सीधा लिंक: "/,
  "main news output must always include a separate second-source URL field");
assert.match(source, /उपलब्ध नहीं—दूसरी स्वतंत्र रिपोर्ट नहीं मिली/,
  "missing second-source URL must be stated explicitly, never fabricated");
assert.match(source, /\\nपुष्टि की स्थिति: "/,
  "main news output must state the corroboration status explicitly");
assert.match(source, /दूसरी संबंधित रिपोर्ट मिली; संपादकीय स्वतंत्रता अप्रमाणित/,
  "a related second report must not be overstated as proven editorial independence");

// Strict education-news safeguards.
assert.match(source, /const educationOnlyRequest = isEducationNewsQuery\(userText\)/,
  "education cross-checks must use the education-only candidate gate");
assert.match(source, /!educationOnlyRequest \|\| isEducationNewsItem\(candidate\)/,
  "non-education articles must never corroborate an education story");
assert.match(source, /function getNewsPublisherKey\(value\)/,
  "publisher identity must collapse subdomains and common multi-part domains");
assert.match(source, /function hasLikelySyndicatedCopy\(primary, candidate\)/,
  "near-identical cross-domain copy must not count as independent reporting");
assert.match(source, /if \(currentAgency \|\| primaryAgency\) \{\s*if \(stats\) stats\.agencyAttributionRejected\+\+;\s*continue;/,
  "known wire-agency attribution must disqualify a corroborator and increment diagnostics");
assert.match(source, /getVerifiedNewsUpdatedAt\(items\[index\]\)/,
  "final formatted news digest must reject publication time reused as update time");
assert.match(source, /अलग अपडेट समय उपलब्ध नहीं/,
  "missing update time must not be replaced with publication time");
assert.match(source, /हिंदी अनुवाद: मॉडल सत्यापन पूरा न होने के कारण उपलब्ध नहीं/,
  "fallback must not present the original headline as its Hindi translation");


// General news-audit requests must be handled explicitly and must never
// pretend that a prior search was audited when execution logs/page fetches are absent.
const newsAuditStart = source.indexOf("function isNewsAuditDiagnosticsQuery(text) {");
const newsAuditEnd = source.indexOf("function isCourtSearchDiagnosticsQuery", newsAuditStart);
assert.ok(newsAuditStart >= 0 && newsAuditEnd > newsAuditStart,
  "general news-audit intent and context helpers must exist");
const newsAuditHelpers = new Function(
  "cleanText", "validHttpUrl", "enrichNewsArticleEvidence", "getVerifiedNewsUpdatedAt", "INDIA_TIME_ZONE",
  "searchGdeltNewsFallback", "buildNewsCrossCheckQuery", "canonicalNewsUrl", "getNewsPublisherKey",
  "filterFreshNewsResults", "isNewsResultPageTitleMismatch", "groupNewsByEvent", "detectNewsWireAgency",
  source.slice(newsAuditStart, newsAuditEnd) +
  "\nreturn { isNewsAuditDiagnosticsQuery, collectPriorNewsAuditTargets, buildNewsAuditContextReply, newsAuditTitlesMatch, compareNewsAuditFacts };"
)(
  value => String(value || "").replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim(),
  value => { try { const u = new URL(value); return u.protocol === "https:" && Boolean(u.hostname); } catch { return false; } },
  async items => items.map(item => ({ ...item, articleFetchStatus: "opened", articleHttpStatus: 200, pageTitle: item.headline, publishedAt: "2026-12-06T02:58:00.000Z", articleEvidence: "Assam cabinet approved a flood relief package of 1818 crore rupees and a semiconductor policy. Officials said the cabinet meeting reviewed flood relief measures and industry development across the state." })),
  () => "",
  "Asia/Kolkata",
  async () => ({ results: [], provider: "GDELT", httpStatus: 200 }),
  () => "assam cabinet flood relief package",
  value => String(value || "").replace(/[?#].*$/, ""),
  value => { try { return new URL(value).hostname.replace(/^www\./, ""); } catch { return ""; } },
  () => [],
  () => false,
  () => [],
  () => ""
);
assert.equal(newsAuditHelpers.isNewsAuditDiagnosticsQuery(
  "आज की समाचार प्रणाली का पूरा तथ्य-जाँच ऑडिट करो।"
), true, "the user's exact full news-audit request must enter the audit route");
assert.equal(newsAuditHelpers.isNewsAuditDiagnosticsQuery(
  "पिछले जवाबों में दी गई प्रत्येक खबर का मूल लेख खोलकर जाँच करो।"
), true, "prior-answer article audits must be recognized");
assert.equal(newsAuditHelpers.isNewsAuditDiagnosticsQuery(
  "आज की ताज़ा खबरें इंटरनेट पर खोजकर बताओ।"
), false, "ordinary current-news requests must not be mistaken for audit requests");
assert.equal(newsAuditHelpers.isNewsAuditDiagnosticsQuery(
  "आज भारत की 5 ताज़ा खबरें खोजो। हर खबर के लिए दो स्वतंत्र समाचार संस्थानों के मूल लेख खोलकर तथ्यों का मिलान करो। केवल दूसरा लिंक मिलने पर खबर को पुष्ट मत बताना।"
), false, "live current-news searches with explicit two-source fact-check requirements must not be routed to prior-run audit");
const auditTargets = newsAuditHelpers.collectPriorNewsAuditTargets([
  { role: "assistant", content: "खबर 1: असम कैबिनेट\nमूल लिंक: https://example.com/assam-story" },
  { role: "assistant", content: "खबर 2: ओडिशा मामला\nमूल लिंक: https://example.org/odisha-story" },
  { role: "assistant", content: "खबर 3: दोहराया लिंक\nमूल लिंक: https://example.com/assam-story" },
  { role: "user", content: "https://example.net/user-link" }
]);
assert.equal(auditTargets.length, 2, "audit inventory must deduplicate URLs and ignore user-provided links");



const currentFormatTargets = newsAuditHelpers.collectPriorNewsAuditTargets([
  { role: "assistant", content: "खबर 1\nमूल अंग्रेज़ी शीर्षक: Assam Cabinet approves flood relief package\nप्रकाशक: example.com\nमूल लेख का सीधा लिंक: https://example.com/assam-story\nखबर 2\nमूल अंग्रेज़ी शीर्षक: Odisha announces new coastal policy\nप्रकाशक: example.org\nमूल लेख का सीधा लिंक: https://example.org/odisha-story" }
]);
assert.equal(currentFormatTargets.length, 2, "current news digest link labels must be inventoried");
assert.equal(currentFormatTargets[0].headline, "Assam Cabinet approves flood relief package",
  "current-format audit must extract the English headline belonging to the first article URL");
assert.equal(currentFormatTargets[1].headline, "Odisha announces new coastal policy",
  "current-format audit must associate each URL with its nearest preceding English headline");

assert.equal(auditTargets[0].publisher, "example.com", "audit inventory must derive publisher domain from the exact URL");
assert.equal(newsAuditHelpers.newsAuditTitlesMatch("Assam Cabinet clears relief package", "Assam Cabinet clears relief package"), true,
  "exact original-page headline match must be recognized");
assert.equal(newsAuditHelpers.compareNewsAuditFacts(
  { articleEvidence: "Assam cabinet approved 1818 crore rupees for flood relief. Officials said the state cabinet also cleared a semiconductor policy and reviewed district-level recovery measures." },
  { articleEvidence: "Assam government approved 1818 crore rupees for flood relief. The cabinet also cleared a semiconductor policy and reviewed recovery measures for affected districts." }
).status, "aligned", "independent article fact comparison should recognize matching key amounts and event anchors");
assert.equal(newsAuditHelpers.compareNewsAuditFacts(
  { articleEvidence: "Assam cabinet approved 1,818 crore rupees for flood relief. Officials said the state cabinet also cleared a semiconductor policy and reviewed district-level recovery measures." },
  { articleEvidence: "Assam government approved 1818 crore rupees for flood relief. The cabinet also cleared a semiconductor policy and reviewed recovery measures for affected districts." }
).status, "aligned", "comma-separated and plain numeric forms of the same amount must normalize identically");
assert.equal(newsAuditHelpers.compareNewsAuditFacts(
  { articleEvidence: "Assam cabinet approved 1818 crore rupees for flood relief. Officials said the state cabinet also cleared a semiconductor policy and reviewed district-level recovery measures." },
  { articleEvidence: "Assam cabinet approved 900 crore rupees for flood relief. Officials said the state cabinet also cleared a semiconductor policy and reviewed district-level recovery measures." }
).status, "conflict", "different key amounts must block corroboration");
assert.equal(newsAuditHelpers.newsAuditTitlesMatch("Assam Cabinet relief package", "Odisha hooch tragedy"), false,
  "a different original-page headline must not be marked as a match");
const auditReply = await newsAuditHelpers.buildNewsAuditContextReply([
  { role: "assistant", content: "खबर 1: असम कैबिनेट\nमूल लिंक: https://example.com/assam-story" }
]);
assert.match(auditReply, /पेज स्थिति: opened/, "audit must expose actual page-fetch result");
assert.match(auditReply, /केवल मूल लिंक\/शीर्षक पुष्ट/, "page-title match alone must never be reported as independent event confirmation");
assert.match(auditReply, /दूसरा स्रोत: स्वतंत्र पुष्टि के योग्य स्रोत नहीं मिला/, "audit must disclose when no independent second publisher is found");
assert.match(source, /if \(isNewsAuditDiagnosticsQuery\(userText\)\)[\s\S]*?newsAudit: \{[\s\S]*?status: "incomplete"/,
  "general news-audit requests must be routed before generic AI/news handling and expose an explicit incomplete status");


assert.ok(source.includes("if (isCurrentNewsQuestion &&") &&
  source.includes("requestsIndependentNewsConfirmation(userText)") &&
  source.includes("!strictNewsHasQualifiedCorroboration") &&
  source.includes("!hasMixedNewsAndNonNewsQuestions"),
  "strict no-corroboration early return must remain limited to news-only prompts");
assert.match(source, /if \(!searchResults\.length && !hasMixedNewsAndNonNewsQuestions\)/,
  "empty-news early return must not suppress non-news answers in a mixed prompt");
assert.match(source, /const isCurrentNewsReply = wantsSearch && isCurrentNewsQuery\(userText\) && !hasMixedNewsAndNonNewsQuestions/,
  "mixed prompts must use the general answer path rather than the news-only JSON formatter");
assert.match(source, /समाचार सत्यापन स्थिति:[\s\S]{0,260}बाकी सभी गैर-समाचार प्रश्नों के उत्तर/,
  "the model must receive the news verification outcome while still answering the remaining questions");
assert.ok(source.includes("const hasMixedNewsAndNonNewsQuestions = isCurrentNewsQuery(userText) &&\n      countNumberedPromptItems(userText) >= 2;"),
  "numbered mixed news and non-news prompts must be detected");
assert.match(source, /if \(requestsIndependentNewsConfirmation\(userText\)\) \{[\s\S]{0,500}searchResults = finalQualifiedItems/,
  "strict requests must pass only fully corroborated primary stories to the answer formatter");
assert.match(source, /strictVerifiedPrimaryArticles/,
  "strict partial-result diagnostics must report the final number of verified stories");
assert.match(source, /Strict news request stopped: no qualified corroborators/,
  "empty strict corroboration must be recorded as an informational early-stop diagnostic");
assert.match(source, /let newsCrossCheckDiagnostics = null/,
  "cross-check diagnostics must be retained outside the search block for the early-stop response");
assert.match(source, /खोज जाँच: मुख्य लेख /,
  "strict no-corroboration replies must show useful discovery-stage counts directly to the user");
assert.match(source, /newsCrossCheckDiagnostics,\s*$/m,
  "strict no-corroboration API responses must include structured cross-check diagnostics");

assert.match(source, /primaryArticlePages:\s*enrichedPrimaryCandidates\.map/,
  "strict news logs must list every attempted primary original-page candidate");
assert.match(source, /secondaryCandidateAudit:\s*\[\.\.\.new Map\(\[/,
  "strict news logs must put every attempted secondary page before the bounded discovery sample");
assert.match(source, /rejectionReason,\s*accepted:\s*rejectionReason === "योग्य संबंधित रिपोर्ट — घटना\/तथ्य मिलान पास; संपादकीय स्वतंत्रता अप्रमाणित"/,
  "secondary candidate logs must mark event/fact-matched reports without claiming editorial independence");
assert.ok(source.includes("योग्य संबंधित रिपोर्ट — घटना/तथ्य मिलान पास; संपादकीय स्वतंत्रता अप्रमाणित"),
  "secondary candidate audit must explicitly disclose that editorial independence is unverified");
assert.match(source, /eventMatched,\s*accepted:/,
  "secondary candidate audit must expose same-event matching separately from page-fetch success");

assert.ok(source.includes("const rssPrimaryDiscovery = await searchPublisherRssFallback();") &&
  source.includes("rssCrossCheck.results || []") &&
  source.includes("const gdeltResponses = [];"),
  "strict independent-news cross-check must combine publisher RSS with a bounded GDELT lookup");
assert.ok(source.includes("प्रारंभिक समूह-मिलान (पुष्टि नहीं)") &&
  source.includes("प्रारंभिक समूह में संलग्न लेख (पुष्टि नहीं)"),
  "user-facing diagnostics must distinguish preliminary grouping from independently verified corroboration");

assert.match(source, /primaryBodyNotRead:\s*0/,
  "corroboration diagnostics must count primary pages whose actual article body was not read");
assert.match(source, /secondaryBodyNotRead:\s*0/,
  "corroboration diagnostics must count secondary pages whose actual article body was not read");
assert.match(source, /if \(item\?\.articleBodyRead !== true\) stats\.primaryBodyNotRead\+\+/,
  "primary metadata-only pages must be visible in the unread-body diagnostic");
assert.match(source, /if \(source\?\.articleBodyRead !== true\) stats\.secondaryBodyNotRead\+\+/,
  "secondary metadata-only pages must be visible in the unread-body diagnostic");
assert.match(source, /Number\(source\?\.articleHttpStatus\) >= 200 && Number\(source\?\.articleHttpStatus\) < 300/,
  "a secondary article cannot qualify without a recorded successful HTTP response");
assert.match(source, /Number\(item\?\.articleHttpStatus\) >= 200 && Number\(item\?\.articleHttpStatus\) < 300/,
  "a primary article cannot qualify without a recorded successful HTTP response");
assert.match(source, /Number\(item\.articleHttpStatus\) >= 200 && Number\(item\.articleHttpStatus\) < 300/,
  "cached article evidence without an HTTP status must be fetched again before use");

// Final news pairs must be rebuilt against each exact primary. Never reuse
// corroborators that may already be attached to grouped/search-result records.
assert.match(source, /const existingQualifiedSources = new Map\(baseItems\.map\(item => \[/,
  "final corroborator map must be initialized per accepted primary");
const sourceMapStart = source.indexOf("const existingQualifiedSources = new Map(baseItems.map(item => [");
const sourceMapEnd = source.indexOf("]));", sourceMapStart);
assert.ok(sourceMapStart >= 0 && sourceMapEnd > sourceMapStart &&
  source.slice(sourceMapStart, sourceMapEnd).includes("[]"),
  "final corroborator map must not inherit previously attached secondary sources");
assert.match(source, /validCrossCandidates[\s\S]{0,1800}getQualifiedNewsCorroborators\(\{[\s\S]{0,500}corroboratingSources: \[candidate\]/,
  "every secondary article must be independently tested against the exact primary story");

assert.match(appSource, /item\.title \|\| item\.pageTitle \|\| "शीर्षक उपलब्ध नहीं"/,
  "primary page audit must fall back to the actual fetched page title when the candidate title is empty");
assert.ok(source.includes("News cross-check diagnostics") &&
  source.includes("qualifiedPairs:") &&
  source.includes("qualifiedPrimaryArticles") &&
  source.includes("qualifiedSecondaryArticles") &&
  source.includes("पुष्टि हुई मुख्य खबरें") &&
  source.includes("योग्य दूसरे मूल लेख") &&
  source.includes("gdeltHttpStatuses:") &&
  source.includes("rssFeedStatusCounts") &&
  source.includes("gdeltErrors:"),
  "cross-check diagnostics must expose candidate counts and provider/feed failure statuses");
assert.ok(source.includes("filterRelevantSearchResults(\n            userText, uniqueCrossCandidates, true"),
  "alternate headlines must not be discarded solely for omitting India in the title");

// Headline-translation-only requests must not fail merely because no summary was requested.
const headlineOnlyHelperStart = source.indexOf("function isHeadlineTranslationOnlyRequest(query) {");
const headlineOnlyHelperEnd = source.indexOf("\n}", headlineOnlyHelperStart);
assert.ok(headlineOnlyHelperStart >= 0 && headlineOnlyHelperEnd > headlineOnlyHelperStart,
  "headline-only news request detector must exist");
const isHeadlineTranslationOnlyRequest = new Function(
  source.slice(headlineOnlyHelperStart, headlineOnlyHelperEnd + 2) + "\nreturn isHeadlineTranslationOnlyRequest;"
)();
assert.equal(isHeadlineTranslationOnlyRequest("आज भारत की 5 ताज़ा खबरें खोजो। हर खबर का मूल अंग्रेज़ी शीर्षक और उसका पूरा हिंदी अनुवाद अलग-अलग दिखाओ।"), true,
  "headline translation request without a summary must not require a summary");
assert.equal(isHeadlineTranslationOnlyRequest("आज की खबरों का हिंदी अनुवाद और सारांश बताओ"), false,
  "requests that explicitly ask for a summary must keep summary validation enabled");
assert.equal(isHeadlineTranslationOnlyRequest("आज भारत की 3 ताज़ा खबरें खोजो। हर खबर का मूल अंग्रेज़ी शीर्षक और उसका पूरा हिंदी अनुवाद दो। हर खबर के लिए दो अलग-अलग समाचार संस्थानों के मूल लेखों से तथ्यों का मिलान करो।"), false,
  "requests requiring independent original-article fact comparison must not bypass the full news validation path");
assert.equal(isHeadlineTranslationOnlyRequest("आज भारत की 5 ताज़ा खबरें खोजो। हर खबर का मूल अंग्रेज़ी शीर्षक और उसका पूरा हिंदी अनुवाद अलग-अलग दिखाओ।"), true,
  "a genuine headline-translation-only request must retain the lightweight translation path");
assert.ok(source.includes("if (isCurrentNewsReply &&\n        isHeadlineTranslationOnlyRequest(userText) && searchResults.length)") &&
  source.includes("(headlineTranslationReply || formattedNewsReply || buildCurrentNewsHeadlineReply(searchResults, userText))"),
  "explicit original-English-title plus Hindi-translation requests must prefer the structured translation fallback even when a generic summary exists");


assert.match(source, /requireNewsSummary && hasUnsupportedNewsSummaryTopic\(entry\.summary, sourceEvidence\)/,
  "summary-only evidence validation must not reject headline-only translation requests");
assert.match(source, /requireNewsSummary && hasUnsupportedNewsLocationClaim\(entry\.summary, sourceEvidence\)/,
  "summary-only location validation must not reject headline-only translation requests");
assert.match(source, /const generatedText = entry\.headline \+ \(requireNewsSummary \? " " \+ entry\.summary : ""\)/,
  "headline-only validation must not include an unrequested summary");


assert.match(source, /मूल अंग्रेज़ी शीर्षक: "[\s\S]{0,180}पूरा हिंदी अनुवाद: " \+ normalizedHeadline/,
  "news results must label the Hindi translation separately from the original headline");
assert.match(source, /पूरा हिंदी अनुवाद: /,
  "news results must label the complete Hindi translation separately");
assert.match(source, /const normalizedSummary = requireNewsSummary \? cleanText\(entry\.summary \|\| ""\)[\s\S]{0,120}: "";/,
  "headline-only requests must not display an unsolicited summary");


// Visible agency bylines and neutral-attribution translation regressions.
const wireDetectorStart = source.indexOf("function detectNewsWireAgency(item) {");
const wireDetectorEnd = source.indexOf("\n}", wireDetectorStart);
const wireExtractorStart = source.indexOf("function extractNewsWireAgencyFromHtml(html) {");
const wireExtractorEnd = source.indexOf("\n}", wireExtractorStart);
assert.ok(wireDetectorStart >= 0 && wireDetectorEnd > wireDetectorStart &&
  wireExtractorStart > wireDetectorStart && wireExtractorEnd > wireExtractorStart,
  "wire agency detector and publisher-page extractor must exist");
const cleanWireText = value => String(value || "").replace(/<[^>]*>/g, " ").replace(/&nbsp;/gi, " ").replace(/\s+/g, " ").trim();
const wireDetectorForHeaderTest = new Function("cleanText",
  source.slice(wireDetectorStart, wireDetectorEnd + 2) + "\nreturn detectNewsWireAgency;"
)(cleanWireText);
const wireExtractorForHeaderTest = new Function("cleanText", "detectNewsWireAgency",
  source.slice(wireExtractorStart, wireExtractorEnd + 2) + "\nreturn extractNewsWireAgencyFromHtml;"
)(cleanWireText, wireDetectorForHeaderTest);
assert.equal(wireExtractorForHeaderTest(
  '<h1>Rain relief announced</h1><p>Published on: Dec 6, 2026, 19:17:40 IST</p><span>PTI</span><button>Share via</button>'
).agency, "PTI",
  "visible PTI byline beside the publication timestamp must disqualify a syndicated article");
assert.equal(wireExtractorForHeaderTest(
  '<h1>Economy update</h1><p>Published on: Dec 6, 2026, 06:42:24 IST</p><button>Share via</button><article>PTI reported a separate statistic in the body.</article>'
).agency, "",
  "a later PTI mention in article body must not be mistaken for a wire byline");

const translationMismatchStart = source.indexOf("function hasHeadlineTranslationSemanticMismatch(sourceTitle, hindiTitle) {");
const translationMismatchEnd = source.indexOf("\n}", translationMismatchStart);
assert.ok(translationMismatchStart >= 0 && translationMismatchEnd > translationMismatchStart,
  "headline semantic mismatch validator must exist");
const headlineMeaningMismatchForTest = new Function("cleanText",
  source.slice(translationMismatchStart, translationMismatchEnd + 2) +
  "\nreturn hasHeadlineTranslationSemanticMismatch;"
)(cleanWireText);
assert.equal(headlineMeaningMismatchForTest(
  "Indian economy on a sustained growth path, says finance minister",
  "वित्त मंत्री का दावा: भारतीय अर्थव्यवस्था निरंतर विकास के पथ पर"
), true, "neutral 'says' must not be translated as the skeptical 'दावा'");
assert.equal(headlineMeaningMismatchForTest(
  "Indian economy on a sustained growth path, says finance minister",
  "वित्त मंत्री ने कहा कि भारतीय अर्थव्यवस्था निरंतर विकास के पथ पर है"
), false, "neutral 'says' translated as 'कहा' must pass");
assert.equal(headlineMeaningMismatchForTest(
  "Minister claims economy is growing",
  "मंत्री ने दावा किया कि अर्थव्यवस्था बढ़ रही है"
), false, "claim language in the source may correctly remain 'दावा' in Hindi");

const strictDisplayStart = appSource.indexOf("function buildStrictVerifiedNewsDisplay(sources) {");
const strictDisplayEnd = appSource.indexOf("\n}", strictDisplayStart);
assert.ok(strictDisplayStart >= 0 && strictDisplayEnd > strictDisplayStart,
  "strict verified news display builder must exist");
const strictDisplayBuilder = new Function("sanitizeSourceRecords",
  appSource.slice(strictDisplayStart, strictDisplayEnd + 2) + "\nreturn buildStrictVerifiedNewsDisplay;"
)(sources => Array.isArray(sources) ? sources.map(source => ({
  ...source,
  corroboratingSources: Array.isArray(source.corroboratingSources) ? source.corroboratingSources : []
})) : []);
const strictDisplayResult = strictDisplayBuilder([
  { title: "Confirmed event", url: "https://primary.example/story", publisher: "Primary",
    corroboratingSources: [
      { title: "Independent report", url: "https://secondary.example/story", publisher: "Secondary" }
    ] },
  { title: "Unconfirmed event", url: "https://other.example/story", publisher: "Other",
    corroboratingSources: [] }
]);
assert.equal(strictDisplayResult.sources.length, 1,
  "strict UI must show only source records that contain a qualified corroborating article");
assert.match(strictDisplayResult.reply, /Confirmed event/);
assert.match(strictDisplayResult.reply, /Independent report/);
assert.doesNotMatch(strictDisplayResult.reply, /Unconfirmed event/);
assert.match(appSource, /qualifiedPairCount <= 0 && !strictNewsDisplay\.sources\.length/,
  "valid final source records must not be hidden by a stale zero diagnostics counter");
assert.match(appSource, /else if \(requiresIndependentConfirmation\)[\s\S]{0,260}strictNewsDisplay\.sources/,
  "strict requests with verified sources must bypass the generic unverified fallback");

// Rejected news summaries must expose the exact validator reason and a bounded evidence preview.
assert.ok(source.includes('addRejectedEvidenceDetail("unsupportedSummaryTopic")'),
  "unsupported summary-topic rejections must be diagnosable");
assert.ok(source.includes('addRejectedEvidenceDetail("headlineSummaryTopicConflict")'),
  "headline/summary topic mismatches must be diagnosable");
assert.ok(source.includes('addRejectedEvidenceDetail("unsupportedLocation")'),
  "unsupported location claims must be diagnosable");
assert.ok(source.includes("evidencePreview: cleanText(sourceEvidence).slice(0, 360)"),
  "news diagnostics must include only a bounded source-evidence preview");

assert.ok(source.includes("const translationModels = [...new Set(["),
  "headline translation fallback must attempt both configured models");
assert.ok(source.includes("if (validCount === translationItems.length) break"),
  "translation retry may stop early only when every headline passes validation");
assert.match(source, /!hasHeadlineTranslationSemanticMismatch\(item\.title, hindiTitle\)/,
  "headline translation semantic guard must run before a generated translation is displayed");

// The shared secondary-page cap must be fair across primary events. Earlier
// event rankings may not consume every slot before later events are represented.
const fairRoundRobinHelperStart = source.indexOf("function interleaveNewsCandidatesByPrimary(rankings, limit = 32) {");
const fairRoundRobinHelperEnd = source.indexOf("\n}", fairRoundRobinHelperStart);
assert.ok(fairRoundRobinHelperStart >= 0 && fairRoundRobinHelperEnd > fairRoundRobinHelperStart,
  "per-primary round-robin candidate selector must exist");
const fairRoundRobinSelector = new Function("canonicalNewsUrl",
  source.slice(fairRoundRobinHelperStart, fairRoundRobinHelperEnd + 2) + "\nreturn interleaveNewsCandidatesByPrimary;"
)(url => String(url || "").split("?")[0]);
const fairRoundRobinRankedLists = Array.from({ length: 5 }, (_, event) =>
  Array.from({ length: 8 }, (_, index) => ({
    url: `https://publisher${event}-${index}.example/story`,
    event, index
  }))
);
const fairRoundRobinSelection = fairRoundRobinSelector(fairRoundRobinRankedLists, 32);
assert.equal(fairRoundRobinSelection.length, 32, "round-robin selector must respect the shared 32-page cap");
assert.deepEqual(
  [...new Set(fairRoundRobinSelection.map(item => item.event))].sort(),
  [0, 1, 2, 3, 4],
  "every primary event must receive secondary fetch slots before any event receives its full ranked list"
);
assert.deepEqual(
  fairRoundRobinSelection.slice(0, 10).map(item => item.event),
  [0, 1, 2, 3, 4, 0, 1, 2, 3, 4],
  "secondary fetch candidates must be interleaved by primary event"
);
const duplicateRoundRobinSelection = fairRoundRobinSelector([
  [{ url: "https://same.example/story?source=a" }, { url: "https://a.example/one" }],
  [{ url: "https://same.example/story?source=b" }, { url: "https://b.example/two" }]
], 10);
assert.deepEqual(duplicateRoundRobinSelection.map(item => item.url), [
  "https://same.example/story?source=a",
  "https://a.example/one",
  "https://b.example/two"
], "round-robin selection must deduplicate canonical URLs without losing later-event candidates");

// Ranking diagnostics must expose aggregate counters as well as per-primary event selections.
assert.match(source, /const rankingTotals = perPrimaryRanking\.reduce/);
assert.match(source, /selectedArticles: rankedCrossCandidates\.map/);
assert.match(source, /primaryCandidateGateAudit: enrichedPrimaryCandidates\.map/);
assert.match(source, /OUTSIDE_REQUESTED_SCOPE/);
assert.match(appSource, /प्रति-प्राथमिक खबर रैंकिंग:/);
assert.match(appSource, /प्राथमिक लेख स्वीकृति-जाँच:/);

// Diagnostics must expose the actual per-candidate page evidence and only one audit key.
assert.equal((source.match(/secondaryCandidateAudit\s*:/g) || []).length, 1,
  "Worker diagnostics object must define secondaryCandidateAudit only once");
assert.match(source, /matchedPrimaryTitle:[\s\S]{0,180}matchedPrimaryPublisher:/,
  "secondary candidate audit must identify the primary story it was compared against");
assert.match(appSource, /दूसरे स्रोतों का प्रति-लेख सत्यापन लॉग:/,
  "strict news UI must render per-secondary-article audit records");
assert.match(appSource, /प्राथमिक खोज उम्मीदवारों का पूरा लॉग:/,
  "strict news UI must render primary candidate URLs and selection decisions");

assert.match(appSource, /data\.newsExecutionDiagnostics\.crossCheckDiagnostics/,
  "successful news responses must expose nested cross-check diagnostics to the audit renderer");
assert.match(appSource, /दूसरे स्रोत के सभी उम्मीदवारों का विस्तृत ऑडिट:/,
  "successful news responses must render the complete secondary candidate audit");
assert.match(appSource, /item\.relevanceAccepted \?\? item\.relevant/,
  "candidate audit renderer must support both Worker relevance field names");
assert.match(appSource, /item\.pageFetchAttempted \?\? item\.ranked/,
  "candidate audit renderer must support both Worker fetch-selection field names");
assert.match(appSource, /diagnostics\.secondaryCandidateAudit\?\.length/,
  "candidate-page availability must be derived from actual audit arrays");
assert.match(source, /function diagnoseNewsCorroborationPair\(primary, source\)/,
  "Worker must expose per-pair corroboration gate diagnostics");
assert.match(source, /sharedTitleAnchorCount:[\s\S]{0,180}sharedBodyAnchorCount:/,
  "pair diagnostics must expose shared title and body anchor counts");
assert.match(source, /factStatus: factComparison\.status/,
  "pair diagnostics must expose the article fact-comparison result");
assert.match(source, /failedChecks/,
  "pair diagnostics must list the exact failed gates");
assert.match(source, /pairDiagnostics,[\s\S]{0,120}bestPairDiagnosis/,
  "secondary candidate audit must include per-primary pair diagnostics");
assert.match(appSource, /प्रति-प्राथमिक सटीक जाँच:/,
  "UI must render granular per-primary gate diagnostics");
assert.match(appSource, /शीर्षक साझा संकेत:/,
  "UI must render shared title and body evidence anchors");
assert.match(source, /"जोड़ी-जाँच: "[\s\S]{0,700}bestPairDiagnosis\.checks/,
  "technical audit log must print granular pair gate results and failed checks");
assert.match(source, /bestPairDiagnosis\.factStatus[\s\S]{0,180}bestPairDiagnosis\.factReason/,
  "technical audit log must include fact comparison status and reason");


// Multi-question prompts must not be short-circuited by an arithmetic expression
// embedded in the rest of the request.
const arithmeticHelperStart = source.indexOf("function solveBasicArithmetic(text) {");
const arithmeticHelperEnd = source.indexOf("\n}", arithmeticHelperStart);
assert.ok(arithmeticHelperStart >= 0 && arithmeticHelperEnd > arithmeticHelperStart,
  "basic arithmetic helper must exist");
const arithmeticSolverForPromptTest = new Function(
  source.slice(arithmeticHelperStart, arithmeticHelperEnd + 2) +
  "\nreturn solveBasicArithmetic;"
)();
assert.deepEqual(arithmeticSolverForPromptTest("125 × 24"), {
  expression: "125*24", result: "3000"
}, "a standalone arithmetic question must still be solved locally");
assert.equal(arithmeticSolverForPromptTest(
  "1. अपना परिचय दो। 2. बिहार की राजधानी बताओ। 3. 125 × 24 का उत्तर दो।"
), null, "arithmetic inside a multi-question prompt must not trigger an early return");
assert.match(source, /सबका उत्तर|सभी प्रश्न|ऊपर भेजा|उपर भेजा/,
  "common Hindi follow-ups must preserve prior question context");


// Regression tests for mixed multi-question prompts and preservation of earlier context.
// Numbered mixed-news detection must accept both numeric labels and Q-prefixed labels.
const numberedPromptHelperStart = source.indexOf("function countNumberedPromptItems(text) {");
const numberedPromptHelperEnd = source.indexOf("\n}", numberedPromptHelperStart);
assert.ok(numberedPromptHelperStart >= 0 && numberedPromptHelperEnd > numberedPromptHelperStart,
  "numbered prompt counter must exist");
const countNumberedPromptItems = new Function(
  source.slice(numberedPromptHelperStart, numberedPromptHelperEnd + 2) +
  "\nreturn countNumberedPromptItems;"
)();
assert.equal(countNumberedPromptItems("Q1: परिचय दो।\nQ2: राजधानी बताओ।\nQ10: खबर खोजो।"), 3,
  "Q1:, Q2:, and Q10: labels must all be counted");
assert.equal(countNumberedPromptItems("1. परिचय दो।\n2) राजधानी बताओ।\n3. खबर खोजो।"), 3,
  "existing numeric numbering formats must remain supported");
assert.equal(countNumberedPromptItems("एक सामान्य सवाल।"), 0,
  "un-numbered prompts must not be treated as numbered multi-question prompts");
assert.match(source, /countNumberedPromptItems\(userText\) >= 2/,
  "mixed news fallback must use the shared numbered-label detector");

const appArithmeticLine = appSource.match(/const isBasicArithmetic = (.*);/);
assert.ok(appArithmeticLine, "app must define standalone arithmetic detection");
const appArithmeticDetector = new Function("prompt", "return " + appArithmeticLine[1] + ";");
assert.equal(appArithmeticDetector("125 × 24"), true, "standalone arithmetic should remain local");
assert.equal(appArithmeticDetector("1. परिचय दो। 2. 125 × 24 निकालो। 3. आज की खबरें खोजो।"), false,
  "arithmetic inside a mixed prompt must not suppress web search");
const boundedHistoryStart = appSource.indexOf("function buildBoundedChatMessages(messages, maxTotalChars = 16000) {");
const boundedHistoryEnd = appSource.indexOf("\n}", boundedHistoryStart);
assert.ok(boundedHistoryStart >= 0 && boundedHistoryEnd > boundedHistoryStart,
  "bounded chat history helper must exist");
const boundedHistoryHelper = new Function(
  appSource.slice(boundedHistoryStart, boundedHistoryEnd + 2) + "\nreturn buildBoundedChatMessages;"
)();
const longPriorPrompt = "प्रारंभिक प्रश्न-सूची: " + "पहला सवाल। ".repeat(120) + "अंतिम हिस्सा।";
const preservedHistory = boundedHistoryHelper([
  { role: "user", content: longPriorPrompt },
  { role: "assistant", content: "पहले के उत्तर" },
  { role: "user", content: "ऊपर भेजे सभी सवालों का उत्तर दो।" }
]);
assert.ok(preservedHistory[0].content.startsWith("प्रारंभिक प्रश्न-सूची:"),
  "earlier long user message must retain its beginning");
assert.ok(source.includes("हर एक का अलग और उसी क्रम में उत्तर दो") &&
  source.includes("वास्तविक जाँच किए बिना PASS"),
  "system instructions must require complete ordered answers and prohibit unsupported PASS claims");
assert.match(source, /m\.content\.trim\(\)\.slice\(0, Math\.min\(1800, historyBudget\)\)/,
  "Worker history must preserve the beginning of earlier messages");


// Strict empty-result responses must retain the RSS/GDELT cross-check audit.
// A zero-primary-result path must not hide feed statuses, candidate counts,
// or secondary-page decisions behind UI em-dashes.
assert.ok(source.includes("crossCheckDiagnostics: newsCrossCheckDiagnostics || null"),
  "empty-news diagnostics must preserve the strict RSS/GDELT cross-check object");
assert.ok(source.includes("newsSummaryUnverified: Boolean(newsCrossCheckDiagnostics)"),
  "empty strict-news responses must remain in fail-closed UI mode");
assert.ok(source.includes("newsCrossCheckDiagnostics: newsCrossCheckDiagnostics || null"),
  "empty strict-news responses must expose cross-check diagnostics at the top level");
assert.ok(appSource.includes("data.newsExecutionDiagnostics.crossCheckDiagnostics"),
  "UI must flatten preserved cross-check diagnostics from empty-result responses");


// Security regression: rate limiting must fail closed when the binding is
// missing or unavailable, and each protected endpoint must return HTTP 503.
assert.match(source, /if \(!env\.SARATHI_RATE_LIMITER\) return "unavailable";/);
assert.match(source, /catch \{\s*return "unavailable";\s*\}/);
assert.match(source, /loginRateLimit === "unavailable"/);
assert.match(source, /chatRateLimit === "unavailable"/);
assert.match(source, /repairRateLimit === "unavailable"/);
assert.match(source, /सुरक्षा जाँच अभी उपलब्ध नहीं है/);

// Repair requests must consume the limiter before body parsing and token checks,
// so malformed requests and invalid credentials cannot bypass the attempt limit.
const repairRateLimitPosition = source.indexOf('const repairRateLimit = await isRateLimited(request, env, "repair-proposal");');
const repairBodyParsePosition = source.indexOf("const MAX_REPAIR_BODY_BYTES = 12000;");
const repairTokenPosition = source.indexOf('const supplied = request.headers.get("Authorization") || "";');
assert.ok(repairRateLimitPosition >= 0 &&
  repairRateLimitPosition < repairBodyParsePosition &&
  repairRateLimitPosition < repairTokenPosition,
  "repair rate limiting must run before reading the request body or checking the token");
assert.ok(repairTokenPosition >= 0 && repairTokenPosition < repairBodyParsePosition,
  "repair token must be checked before parsing attacker-controlled JSON");


// Runtime HTTP regression tests: execute the actual Worker handler with mocked
// Cloudflare bindings. These tests do not contact or modify the production Worker.
const { default: sarathiWorker } = await import("../worker.js");
async function callWorker(path, env, { authorization, body = "{}" } = {}) {
  const headers = new Headers({
    "Content-Type": "application/json",
    "CF-Connecting-IP": "198.51.100.25"
  });
  if (authorization) headers.set("Authorization", authorization);
  return sarathiWorker.fetch(new Request("https://unit.test" + path, {
    method: "POST",
    headers,
    body
  }), env);
}

const missingLimiterResponse = await callWorker("/api/login", {}, { body: "{}" });
assert.equal(missingLimiterResponse.status, 503,
  "login must fail closed with HTTP 503 when the rate-limit binding is missing");

const throwingLimiterResponse = await callWorker("/api/login", {
  SARATHI_RATE_LIMITER: { limit: async () => { throw new Error("mock limiter unavailable"); } }
}, { body: "{}" });
assert.equal(throwingLimiterResponse.status, 503,
  "login must fail closed with HTTP 503 when the rate limiter throws");

const repairSecret = "r".repeat(40);
const repairEnv = {
  SARATHI_REPAIR_ENABLED: "true",
  SARATHI_REPAIR_TOKEN: repairSecret,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: true }) }
};

const repairMissingLimiterResponse = await callWorker("/api/repair/proposal", {
  SARATHI_REPAIR_ENABLED: "true",
  SARATHI_REPAIR_TOKEN: repairSecret
});
assert.equal(repairMissingLimiterResponse.status, 503,
  "repair proposals must fail closed with HTTP 503 when the rate-limit binding is missing");

const repairUnavailableLimiterResponse = await callWorker("/api/repair/proposal", {
  ...repairEnv,
  SARATHI_RATE_LIMITER: { limit: async () => { throw new Error("mock limiter unavailable"); } }
});
assert.equal(repairUnavailableLimiterResponse.status, 503,
  "repair proposals must fail closed with HTTP 503 when the rate limiter throws");

const repairMalformedLimiterResponse = await callWorker("/api/repair/proposal", {
  ...repairEnv,
  SARATHI_RATE_LIMITER: { limit: async () => ({}) }
});
assert.equal(repairMalformedLimiterResponse.status, 503,
  "repair proposals must fail closed with HTTP 503 when the rate limiter returns an invalid result");
const invalidTokenResponse = await callWorker("/api/repair/proposal", repairEnv, {
  authorization: "Bearer " + "x".repeat(repairSecret.length),
  body: "this is deliberately not JSON"
});
assert.equal(invalidTokenResponse.status, 401,
  "invalid repair credentials must be rejected before malformed JSON is parsed");

let repairAttempts = 0;
const countedRepairEnv = {
  ...repairEnv,
  SARATHI_RATE_LIMITER: {
    limit: async () => ({ success: ++repairAttempts <= 10 })
  }
};
for (let attempt = 1; attempt <= 10; attempt++) {
  const response = await callWorker("/api/repair/proposal", countedRepairEnv, {
    authorization: "Bearer " + "x".repeat(repairSecret.length),
    body: "not JSON"
  });
  assert.equal(response.status, 401, "invalid-token attempt " + attempt + " should return 401");
}
const limitedRepairResponse = await callWorker("/api/repair/proposal", countedRepairEnv, {
  authorization: "Bearer " + "x".repeat(repairSecret.length),
  body: "not JSON"
});
assert.equal(limitedRepairResponse.status, 429,
  "the request after ten allowed repair attempts must return HTTP 429");
assert.equal(repairAttempts, 11, "every invalid-token attempt must consume one limiter check");

const oversizedRepairResponse = await callWorker("/api/repair/proposal", repairEnv, {
  authorization: "Bearer " + repairSecret,
  body: JSON.stringify({ details: "x".repeat(12050) })
});
assert.equal(oversizedRepairResponse.status, 413,
  "authenticated repair requests larger than 12 KB must return HTTP 413");

const disabledRepairResponse = await callWorker("/api/repair/proposal", {
  SARATHI_REPAIR_ENABLED: "false"
});
assert.equal(disabledRepairResponse.status, 503,
  "repair proposals must remain unavailable while the feature flag is disabled");

console.log("WORKER SECURITY HTTP TESTS: PASS");


// Chat endpoint runtime checks use a session issued by the actual login handler.
// A normal AI-bound prompt is used so deterministic local-answer shortcuts do not apply.
const loginPasswordForTest = "test-login-password-with-sufficient-length";
const loginEnvForChatTest = {
  SARATHI_LOGIN_PASSWORD: loginPasswordForTest,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: true }) }
};
const loginResponseForChatTest = await callWorker("/api/login", loginEnvForChatTest, {
  body: JSON.stringify({ password: loginPasswordForTest })
});
assert.equal(loginResponseForChatTest.status, 200, "test login should issue a session");
const loginDataForChatTest = await loginResponseForChatTest.json();
assert.equal(loginDataForChatTest.success, true, "test login response should be successful");
assert.ok(loginDataForChatTest.token, "test login should return a signed session token");

const chatRequestOptions = {
  authorization: "Bearer " + loginDataForChatTest.token,
  body: JSON.stringify({ messages: [{ role: "user", content: "Explain photosynthesis in simple terms." }] })
};
const chatBaseEnv = {
  SARATHI_LOGIN_PASSWORD: loginPasswordForTest,
  GROQ_API_KEY: "test-key-not-used-because-limiter-blocks-first"
};
const chatMissingLimiterResponse = await callWorker("/api/chat", chatBaseEnv, chatRequestOptions);
assert.equal(chatMissingLimiterResponse.status, 503,
  "AI-bound chat must fail closed when the rate-limit binding is missing");

const chatUnavailableLimiterResponse = await callWorker("/api/chat", {
  ...chatBaseEnv,
  SARATHI_RATE_LIMITER: { limit: async () => { throw new Error("mock limiter unavailable"); } }
}, chatRequestOptions);
assert.equal(chatUnavailableLimiterResponse.status, 503,
  "AI-bound chat must fail closed when the rate limiter throws");

const chatLimitedResponse = await callWorker("/api/chat", {
  ...chatBaseEnv,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: false }) }
}, chatRequestOptions);
assert.equal(chatLimitedResponse.status, 429,
  "AI-bound chat must return HTTP 429 when the rate limiter denies the request");

// Deterministic local replies must be rate-limited too, not only AI-bound prompts.
let localChatLimiterCalls = 0;
const localShortcutResponse = await callWorker("/api/chat", {
  ...chatBaseEnv,
  SARATHI_RATE_LIMITER: {
    limit: async () => { localChatLimiterCalls++; return { success: true }; }
  }
}, {
  authorization: chatRequestOptions.authorization,
  body: JSON.stringify({ messages: [{ role: "user", content: "तुम कौन हो?" }] })
});
assert.equal(localShortcutResponse.status, 200,
  "authenticated local identity shortcut should still return its local answer");
assert.equal(localChatLimiterCalls, 1,
  "local identity shortcuts must consume exactly one chat rate-limit check");

const blockedLocalShortcutResponse = await callWorker("/api/chat", {
  ...chatBaseEnv,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: false }) }
}, {
  authorization: chatRequestOptions.authorization,
  body: JSON.stringify({ messages: [{ role: "user", content: "तुम कौन हो?" }] })
});
assert.equal(blockedLocalShortcutResponse.status, 429,
  "local identity shortcuts must be rejected when the chat rate limit is exceeded");


// Login rate limiting must happen before attacker-controlled JSON parsing.
let loginLimiterCalls = 0;
const loginPreparseEnv = {
  SARATHI_LOGIN_PASSWORD: "test-login-password-with-sufficient-length",
  SARATHI_RATE_LIMITER: {
    limit: async () => { loginLimiterCalls++; return { success: true }; }
  }
};
const malformedLoginResponse = await callWorker("/api/login", loginPreparseEnv, {
  body: "{malformed"
});
assert.equal(malformedLoginResponse.status, 400,
  "malformed login JSON should be rejected after rate-limit accounting");
assert.equal(loginLimiterCalls, 1,
  "malformed login requests must consume a rate-limit check before body parsing");

const blockedMalformedLoginResponse = await callWorker("/api/login", {
  SARATHI_LOGIN_PASSWORD: loginPreparseEnv.SARATHI_LOGIN_PASSWORD,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: false }) }
}, { body: "{malformed" });
assert.equal(blockedMalformedLoginResponse.status, 429,
  "rate-limited malformed login requests must be rejected before JSON parsing");


// Chat authentication must reject unauthenticated requests before JSON parsing.
const unauthenticatedMalformedChatResponse = await callWorker("/api/chat", {
  SARATHI_LOGIN_PASSWORD: loginPasswordForTest,
  GROQ_API_KEY: "test-key-not-used"
}, { body: "{malformed" });
assert.equal(unauthenticatedMalformedChatResponse.status, 401,
  "chat must reject unauthenticated requests before parsing malformed JSON");

let authenticatedMalformedChatLimiterCalls = 0;
const authenticatedMalformedChatResponse = await callWorker("/api/chat", {
  SARATHI_LOGIN_PASSWORD: loginPasswordForTest,
  GROQ_API_KEY: "test-key-not-used",
  SARATHI_RATE_LIMITER: {
    limit: async () => { authenticatedMalformedChatLimiterCalls++; return { success: true }; }
  }
}, { authorization: "Bearer " + loginDataForChatTest.token, body: "{malformed" });
assert.equal(authenticatedMalformedChatResponse.status, 400,
  "authenticated chat must parse malformed JSON only after session verification and rate-limit accounting");
assert.equal(authenticatedMalformedChatLimiterCalls, 1,
  "authenticated malformed chat requests must consume exactly one rate-limit check before parsing");


// Login and chat JSON bodies are streamed with strict byte ceilings.
let oversizedLoginLimiterCalls = 0;
const oversizedLoginResponse = await callWorker("/api/login", {
  SARATHI_LOGIN_PASSWORD: loginPasswordForTest,
  SARATHI_RATE_LIMITER: {
    limit: async () => { oversizedLoginLimiterCalls++; return { success: true }; }
  }
}, { body: JSON.stringify({ password: "x".repeat(4100) }) });
assert.equal(oversizedLoginResponse.status, 413,
  "login JSON larger than 4 KB must return HTTP 413");
assert.equal(oversizedLoginLimiterCalls, 1,
  "oversized login attempts must be rate-limited before body rejection");

const oversizedChatResponse = await callWorker("/api/chat", {
  SARATHI_LOGIN_PASSWORD: loginPasswordForTest,
  GROQ_API_KEY: "test-key-not-used",
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: true }) }
}, {
  authorization: "Bearer " + loginDataForChatTest.token,
  body: JSON.stringify({ messages: [{ role: "user", content: "x".repeat(132000) }] })
});
assert.equal(oversizedChatResponse.status, 413,
  "authenticated chat JSON larger than 128 KB must return HTTP 413");


// Session-token regression tests: expired and modified signatures must never
// reach chat processing, even when the request body is otherwise valid.
const validTokenParts = loginDataForChatTest.token.split(".");
assert.equal(validTokenParts.length, 2, "issued session token must contain payload and signature");
const tamperedSessionToken = validTokenParts[0] + "." + validTokenParts[1] + "A";
const tamperedSessionResponse = await callWorker("/api/chat", {
  ...chatBaseEnv,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: true }) }
}, {
  authorization: "Bearer " + tamperedSessionToken,
  body: chatRequestOptions.body
});
assert.equal(tamperedSessionResponse.status, 401,
  "chat must reject a session token whose signature has been modified");

// Sign an already-expired payload with the test password so this exercises
// expiry validation rather than merely testing an invalid signature.
function testBase64Url(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}
async function createTestSignedToken(payload, password) {
  const encodedPayload = testBase64Url(new TextEncoder().encode(JSON.stringify(payload)));
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(password),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    new TextEncoder().encode(encodedPayload)
  );
  return encodedPayload + "." + testBase64Url(new Uint8Array(signature));
}
const expiredSessionToken = await createTestSignedToken({
  iat: Math.floor(Date.now() / 1000) - 7200,
  exp: Math.floor(Date.now() / 1000) - 3600
}, loginPasswordForTest);
const expiredSessionResponse = await callWorker("/api/chat", {
  ...chatBaseEnv,
  SARATHI_RATE_LIMITER: { limit: async () => ({ success: true }) }
}, {
  authorization: "Bearer " + expiredSessionToken,
  body: chatRequestOptions.body
});
assert.equal(expiredSessionResponse.status, 401,
  "chat must reject a correctly signed but expired session token");

console.log("SESSION TOKEN SECURITY TESTS: PASS");
