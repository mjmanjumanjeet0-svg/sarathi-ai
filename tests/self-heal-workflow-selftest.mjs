import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const workflow = await readFile(".github/workflows/self-heal.yml", "utf8");
const validation = await readFile(".github/workflows/validate.yml", "utf8");

// The recovery workflow must watch all intended CI/deploy workflows.
for (const name of [
  "Sarathi AI self-test",
  "Validate Sarathi AI",
  "Build Sarathi AI Android APK",
  "Deploy Sarathi AI Worker to Cloudflare"
]) {
  assert.ok(workflow.includes(`- "${name}"`), `Missing monitored workflow: ${name}`);
}

// Recovery is bounded: only a first-attempt failure may be retried.
assert.match(workflow, /if: github\.event\.workflow_run\.conclusion == 'failure'/);
assert.match(workflow, /if \(attempt === 1\)/);
assert.match(workflow, /github\.request\("POST \/repos\/\{owner\}\/\{repo\}\/actions\/runs\/\{run_id\}\/rerun-failed-jobs"/);\nassert.doesNotMatch(workflow, /reRunFailedJobs/);
assert.match(workflow, /listJobsForWorkflowRun/);
assert.match(workflow, /step\.conclusion === "failure"/);
assert.match(workflow, /issues\.create/);
assert.match(workflow, /const failedStepNames = failedJobs\.flatMap/);
assert.match(workflow, /संभावित deployment समस्या/);
assert.match(workflow, /संभावित Android build समस्या/);
assert.match(workflow, /संभावित code\/test regression/);
assert.match(workflow, /अंतिम निष्कर्ष नहीं/);

// The workflow may retry runs and create diagnostic issues, but it must not
// receive contents-write permission or merge/deploy permissions.
assert.match(workflow, /permissions:\s*\n\s*actions: write\s*\n\s*issues: write/);
assert.doesNotMatch(workflow, /contents:\s*write|pull-requests:\s*write|deployments:\s*write|createOrUpdateFileContents|merge\(/i);
assert.match(workflow, /कोई production code अपने-आप नहीं बदला गया/);

// Changes to either guard file must trigger the validation workflow.
assert.match(validation, /\.github\/workflows\/self-heal\.yml/);
assert.match(validation, /tests\/self-heal-workflow-selftest\.mjs/);
assert.match(validation, /node tests\/self-heal-workflow-selftest\.mjs/);

console.log("SELF-HEAL WORKFLOW GUARDS: PASS");
