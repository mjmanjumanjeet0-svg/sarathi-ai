import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const workflow = await readFile(".github/workflows/manual-repair-analysis.yml", "utf8");
const validation = await readFile(".github/workflows/validate.yml", "utf8");

assert.match(workflow, /workflow_dispatch:/);
assert.match(workflow, /confirm_ai_analysis:/);
assert.match(workflow, /default: "no"/);
assert.match(workflow, /if: inputs\.confirm_ai_analysis == 'yes'/);
assert.match(workflow, /permissions:\s*\n\s*actions: read\s*\n\s*contents: read/);
assert.doesNotMatch(workflow, /contents:\s*write|pull-requests:\s*write|deployments:\s*write|issues:\s*write/i);
assert.match(workflow, /getWorkflowRun/);
assert.match(workflow, /run\.status !== "completed" \|\| run\.conclusion !== "failure"/);
assert.match(workflow, /allowedNames\.has\(run\.name\)/);
assert.match(workflow, /SARATHI_REPAIR_TOKEN/);
assert.match(workflow, /token\.length < 32/);
assert.match(workflow, /listJobsForWorkflowRun/);
assert.match(workflow, /Raw logs, source code/);
assert.match(workflow, /mode !== "proposal-only"/);
assert.match(workflow, /result\.applied !== false/);
assert.match(workflow, /result\.pullRequestCreated !== false/);
assert.match(workflow, /result\.deployed !== false/);
assert.match(workflow, /core\.summary/);
assert.doesNotMatch(workflow, /reRunFailedJobs|createOrUpdateFileContents|pulls\.create|merge\(/i);
assert.match(validation, /\.github\/workflows\/manual-repair-analysis\.yml/);
assert.match(validation, /tests\/manual-repair-analysis-selftest\.mjs/);
assert.match(validation, /node tests\/manual-repair-analysis-selftest\.mjs/);

console.log("MANUAL REPAIR ANALYSIS SAFETY SELF-TEST: PASS");
