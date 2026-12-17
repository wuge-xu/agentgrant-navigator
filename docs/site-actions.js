// site-actions.js — Registers AgentGrant Navigator operations as Open Agentic Web website_* tools.
import { App } from "./script.js";

class SiteActions {
  static registerActions(actions) {
    actions.register(SiteActions.getNavigatorStateAction());
    actions.register(SiteActions.queryGrantsAction());
    actions.register(SiteActions.explainEligibilityAction());
    actions.register(SiteActions.buildChecklistAction());
    actions.register(SiteActions.lockSubmissionPacketAction());
  }

  static getNavigatorStateAction() {
    return {
      name: "get_navigator_state",
      description:
        "Read the current AgentGrant Navigator catalog summary, active filter profile, eligible/excluded grant counts, stateVersion, WebCrypto SHA-256 status, active checklist, and official links. Always call this before answering or locking a packet.",
      effect: "read",
      inputSchema: {
        type: "object",
        properties: {},
        additionalProperties: false,
      },
      execute: () => App.page.getState(),
    };
  }

  static queryGrantsAction() {
    return {
      name: "query_grants",
      description:
        "Filter the sanitized public grant catalog by applicant region (e.g. CN, US, UK, UA), student status, max_budget_usd, min_reward_usd, max_deadline (YYYY-MM-DD), and skills. Returns eligible matches and excluded records with codes.",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        properties: {
          applicant_region: {
            type: "string",
            description: "Two-letter region code such as CN, US, UK, UA.",
            maxLength: 8,
          },
          is_student: {
            type: "boolean",
            description: "Whether the applicant is an enrolled student.",
          },
          max_budget_usd: {
            type: "number",
            minimum: 0,
            description: "Maximum capital budget in USD (0 for strict $0.00 mode).",
          },
          min_reward_usd: {
            type: "number",
            minimum: 0,
            description: "Minimum prize pool in USD.",
          },
          max_deadline: {
            type: "string",
            description: "Optional cutoff date YYYY-MM-DD.",
            maxLength: 20,
          },
          skills: {
            type: "array",
            items: { type: "string" },
            description: "Optional list of skills such as ai-agents, python, solana, privacy.",
          },
          include_unconfirmed_rails: {
            type: "boolean",
            description: "Include grants whose CN individual payout rules require manual confirmation.",
          },
        },
      },
      execute: (args) => App.page.applyFilters(args || {}),
    };
  }

  static explainEligibilityAction() {
    return {
      name: "explain_eligibility",
      description:
        "Explain why a specific grant_id is eligible, gated (faucet_gated, mainnet_gas_required, telecom_credit_gate), or excluded (student_restriction, region_restricted, payout_rail_blocked, deadline_expired).",
      effect: "read",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["grant_id"],
        properties: {
          grant_id: {
            type: "string",
            description: "Grant identifier from website_get_navigator_state or website_query_grants.",
          },
        },
      },
      execute: (args) => App.page.explainGrant(args.grant_id),
    };
  }

  static buildChecklistAction() {
    return {
      name: "build_checklist",
      description:
        "Select a grant_id and generate its deterministic submission checklist and canonical SHA-256 checksum in the UI.",
      effect: "write",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["grant_id"],
        properties: {
          grant_id: {
            type: "string",
            description: "Grant identifier to generate a checklist for.",
          },
        },
      },
      execute: (args) => App.page.selectGrant(args.grant_id),
    };
  }

  static lockSubmissionPacketAction() {
    return {
      name: "lock_submission_packet",
      description:
        "Lock and cryptographically fingerprint a local submission packet for grant_id. Read website_get_navigator_state first to obtain stateVersion. Asks the visitor to confirm before locking.",
      effect: "irreversible",
      inputSchema: {
        type: "object",
        additionalProperties: false,
        required: ["grant_id", "applicantLabel", "expectedVersion"],
        properties: {
          grant_id: {
            type: "string",
            description: "Grant identifier to lock.",
          },
          applicantLabel: {
            type: "string",
            maxLength: 80,
            description: "Non-PII team or builder handle for the local submission packet.",
          },
          expectedVersion: {
            type: "integer",
            minimum: 1,
            description: "Latest stateVersion from website_get_navigator_state.",
          },
        },
      },
      execute: (args) =>
        App.page.lockSubmissionPacket(args.grant_id, args.applicantLabel, args.expectedVersion),
    };
  }
}

export function registerActions(actions) {
  SiteActions.registerActions(actions);
}
