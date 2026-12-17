// bridge/bridge-actions.js — Exposes public read-only AgentGrant Navigator tools
// to any calling Agentic Web site via bridge/action-bridge.html (zero page state leak).
import { buildSubmissionChecklist, explainEligibility, queryGrants } from "../navigator-core.js";

class BridgeActions {
  static EVERY_SITE = ["*"];
  static DATA_URL = new URL("../data/grants.json", import.meta.url).href;

  static registerActions(actions) {
    actions.register(BridgeActions.getNavigatorStateAction());
    actions.register(BridgeActions.queryGrantsAction());
    actions.register(BridgeActions.explainEligibilityAction());
  }

  static async _loadCatalog() {
    if (typeof fetch !== "function") {
      throw new Error("Fetch API is required in bridge context.");
    }
    const resp = await fetch(BridgeActions.DATA_URL, { cache: "no-store" });
    if (!resp.ok) {
      throw new Error(`Unable to fetch catalog (${resp.status}).`);
    }
    return resp.json();
  }

  static getNavigatorStateAction() {
    return {
      name: "get_navigator_state",
      description:
        "Read the public AgentGrant Navigator catalog summary, reference date, and canonical SHA-256 checksum.",
      effect: "read",
      availability: "bridge",
      callerOrigins: BridgeActions.EVERY_SITE,
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      execute: async () => {
        const data = await BridgeActions._loadCatalog();
        return {
          siteName: "AgentGrant Navigator",
          paidApiCostUsd: 0,
          catalogSha256: data.canonical_sha256,
          totalGrants: (data.grants || []).length,
          grantIds: (data.grants || []).map((g) => g.id),
        };
      },
    };
  }

  static queryGrantsAction() {
    return {
      name: "query_grants",
      description:
        "Filter public hackathon and grant opportunities by region, student status, $0.00 budget, minimum reward, deadline, and skills.",
      effect: "read",
      availability: "bridge",
      callerOrigins: BridgeActions.EVERY_SITE,
      inputSchema: {
        type: "object",
        additionalProperties: false,
        properties: {
          applicant_region: { type: "string" },
          is_student: { type: "boolean" },
          max_budget_usd: { type: "number", minimum: 0 },
          min_reward_usd: { type: "number", minimum: 0 },
          max_deadline: { type: "string" },
          skills: { type: "array", items: { type: "string" } },
        },
      },
      execute: async (args) => {
        const data = await BridgeActions._loadCatalog();
        return queryGrants(data.grants || [], args || {});
      },
    };
  }

  static explainEligibilityAction() {
    return {
      name: "explain_eligibility",
      description:
        "Explain eligibility and exact exclusion codes for a specific grant_id under $0.00 and regional constraints.",
      effect: "read",
      availability: "bridge",
      callerOrigins: BridgeActions.EVERY_SITE,
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["grant_id"],
        properties: {
          grant_id: { type: "string" },
          applicant_region: { type: "string" },
          is_student: { type: "boolean" },
          max_budget_usd: { type: "number", minimum: 0 },
        },
      },
      execute: async (args) => {
        const data = await BridgeActions._loadCatalog();
        const grant = (data.grants || []).find((g) => g.id === args.grant_id);
        if (!grant) return { ok: false, reason: `Unknown grant_id '${args.grant_id}'.` };
        const checklist = await buildSubmissionChecklist(data.grants || [], grant.id);
        return {
          ok: true,
          ...explainEligibility(grant, args),
          checklist_sha256: checklist.canonical_sha256,
        };
      },
    };
  }
}

export function registerActions(actions) {
  BridgeActions.registerActions(actions);
}
