import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import {
  buildSubmissionChecklist,
  interpretDeterministicPrompt,
  queryGrants,
  runDeterministicCoordinator,
  sha256Hex,
} from "../docs/navigator-core.js";
import { AssistantMount } from "../docs/site.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DOCS = path.resolve(__dirname, "../docs");
const GRANTS_PAYLOAD = JSON.parse(fs.readFileSync(path.join(DOCS, "data/grants.json"), "utf8"));

test("WebCrypto SHA-256 matches Python canonical digest on docs/data/grants.json", async () => {
  const digest = await sha256Hex({
    metadata: GRANTS_PAYLOAD.metadata,
    grants: GRANTS_PAYLOAD.grants,
  });
  assert.equal(digest, GRANTS_PAYLOAD.canonical_sha256);
  assert.match(digest, /^[0-9a-f]{64}$/);
});

test("queryGrants filters CN $0.00 grants and explains gate codes deterministically", async () => {
  const res = await queryGrants(GRANTS_PAYLOAD.grants, {
    applicant_region: "CN",
    max_budget_usd: 0,
    is_student: false,
  });
  assert.equal(res.total_catalog, 14);
  assert.ok(res.eligible_count >= 6);
  assert.ok(res.excluded_count >= 6);

  const byId = Object.fromEntries(res.excluded.map((g) => [g.id, g.exclusion_reasons.map((r) => r.code)]));
  assert.ok(byId["bnb-privacy-zama"].includes("faucet_gated"));
  assert.ok(byId["bnb-privacy-hinkal"].includes("mainnet_gas_required"));
  assert.ok(byId["superteam-ukraine-student"].includes("student_restriction"));
  assert.ok(byId["superteam-uk-internships"].includes("region_restricted"));
  assert.ok(byId["oss-algora-stripe-sample"].includes("payout_rail_blocked"));
});

test("buildSubmissionChecklist emits deterministic SHA-256 and UNCONFIRMED notice", async () => {
  const cl = await buildSubmissionChecklist(GRANTS_PAYLOAD.grants, "open-agentic-web-challenge");
  assert.equal(cl.ok, true);
  assert.equal(cl.eligibility_status, "UNCONFIRMED");
  assert.match(cl.canonical_sha256, /^[0-9a-f]{64}$/);

  const missing = await buildSubmissionChecklist(GRANTS_PAYLOAD.grants, "unknown-grant");
  assert.equal(missing.ok, false);
});

test("runDeterministicCoordinator executes 3-agent pipeline at $0.00", async () => {
  const run1 = await runDeterministicCoordinator(GRANTS_PAYLOAD.grants, { applicant_region: "CN", max_budget_usd: 0 });
  const run2 = await runDeterministicCoordinator(GRANTS_PAYLOAD.grants, { applicant_region: "CN", max_budget_usd: 0 });
  assert.equal(run1.paid_api_cost_usd, 0);
  assert.equal(run1.agent_trace.length, 3);
  assert.equal(run1.dossier_sha256, run2.dossier_sha256);
});

test("interpretDeterministicPrompt parses skills and flags out-of-scope form submissions", () => {
  const parsed = interpretDeterministicPrompt("CN $0.00 skill=bittensor", GRANTS_PAYLOAD.grants);
  assert.equal(parsed.nextProfile.applicant_region, "CN");
  assert.equal(parsed.nextProfile.max_budget_usd, 0);
  assert.deepEqual(parsed.nextProfile.skills, ["bittensor"]);
  assert.equal(parsed.wantsSubmitForm, false);

  const refused = interpretDeterministicPrompt("submit the form on devpost for me", GRANTS_PAYLOAD.grants);
  assert.equal(refused.wantsSubmitForm, true);
});

test("manifest, resolved network JSON, and site.js DIALOGS conform to Cognizant spec", () => {
  const manifest = JSON.parse(fs.readFileSync(path.join(DOCS, "agent-manifest.json"), "utf8"));
  const network = JSON.parse(fs.readFileSync(path.join(DOCS, "agentgrant_navigator.network.json"), "utf8"));
  assert.equal(manifest.networks[0].name, "agentgrant_navigator");
  assert.equal(manifest.networks[0].front_man, "grant_navigator");
  assert.equal(manifest.llm_router.mock, false);
  assert.ok(network.tools.some((t) => t.name === "grant_navigator"));
  assert.ok(AssistantMount.DIALOGS.lock_submission_packet.confirm);
});
