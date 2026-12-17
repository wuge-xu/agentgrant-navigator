// script.js — Unified page controller for AgentGrant Navigator.
// Both the interactive UI buttons and site-actions.js call App.page methods.
import {
  DEFAULT_PROFILE,
  buildSubmissionChecklist,
  explainEligibility,
  interpretDeterministicPrompt,
  queryGrants,
  runDeterministicCoordinator,
  sha256Hex,
} from "./navigator-core.js";

export class App {
  static page = null;
}

class NavigatorPage {
  constructor() {
    this.catalog = [];
    this.catalogMetadata = {};
    this.catalogExpectedSha = "";
    this.catalogVerifiedSha = "";
    this.webCryptoVerified = false;
    this.profile = { ...DEFAULT_PROFILE };
    this.lastQuery = null;
    this.activeGrantId = "open-agentic-web-challenge";
    this.activeChecklist = null;
    this.lockedPackets = [];
    this.stateVersion = 1;
    this.lastDeterministicRun = null;
    this.listeners = new Set();
  }

  onChange(fn) {
    this.listeners.add(fn);
  }

  _emit() {
    for (const fn of this.listeners) {
      try {
        fn(this);
      } catch (err) {
        console.error("UI listener error", err);
      }
    }
  }

  async init(catalogUrl = "./data/grants.json") {
    const resp = await fetch(catalogUrl, { cache: "no-store" });
    if (!resp.ok) {
      throw new Error(`Failed to load catalog (${resp.status})`);
    }
    const payload = await resp.json();
    this.catalog = payload.grants || [];
    this.catalogMetadata = payload.metadata || {};
    this.catalogExpectedSha = payload.canonical_sha256 || "";
    this.catalogVerifiedSha = await sha256Hex({
      metadata: this.catalogMetadata,
      grants: this.catalog,
    });
    this.webCryptoVerified =
      Boolean(this.catalogExpectedSha) &&
      this.catalogExpectedSha === this.catalogVerifiedSha;

    await this.applyFilters(this.profile);
    await this.selectGrant(this.activeGrantId);
    await this.runZeroCostWorkflow();
    this._emit();
    return this;
  }

  catalogIds() {
    return this.catalog.map((g) => g.id);
  }

  getState() {
    return {
      siteName: "AgentGrant Navigator",
      paidApiCostUsd: 0,
      referenceDate: this.profile.reference_date,
      stateVersion: this.stateVersion,
      webCryptoVerified: this.webCryptoVerified,
      catalogSha256: this.catalogVerifiedSha,
      profile: { ...this.profile },
      activeGrantId: this.activeGrantId,
      eligibleCount: this.lastQuery?.eligible_count ?? 0,
      excludedCount: this.lastQuery?.excluded_count ?? 0,
      eligibleIds: (this.lastQuery?.eligible || []).map((g) => g.id),
      excludedSummary: (this.lastQuery?.excluded || []).map((g) => ({
        id: g.id,
        title: g.title,
        reasons: g.exclusion_reasons.map((r) => r.code),
      })),
      activeChecklist: this.activeChecklist,
      lockedPacketCount: this.lockedPackets.length,
      latestLockedPacket: this.lockedPackets[this.lockedPackets.length - 1] || null,
      officialPages: {
        index: "./index.html",
        proof: "./proof.html",
        manifest: "./agent-manifest.json",
        network: "./agentgrant_navigator.network.json",
      },
    };
  }

  async applyFilters(nextProfile = {}) {
    this.profile = { ...this.profile, ...nextProfile };
    this.lastQuery = await queryGrants(this.catalog, this.profile);
    this.stateVersion += 1;
    this._emit();
    return {
      ok: true,
      stateVersion: this.stateVersion,
      ...this.lastQuery,
    };
  }

  explainGrant(grantId, profileOverride = null) {
    const grant = this.catalog.find((g) => g.id === grantId);
    if (!grant) {
      return { ok: false, reason: `Unknown grant_id '${grantId}'.` };
    }
    const audit = explainEligibility(grant, profileOverride || this.profile);
    return {
      ok: true,
      grant: {
        id: grant.id,
        title: grant.title,
        platform: grant.platform,
        reward_display: grant.reward_display,
        deadline: grant.deadline,
        payout_rail: grant.payout_rail,
        url: grant.url,
        gating_notes: grant.gating_notes,
      },
      ...audit,
    };
  }

  async selectGrant(grantId) {
    const checklist = await buildSubmissionChecklist(this.catalog, grantId);
    if (!checklist.ok) {
      return checklist;
    }
    this.activeGrantId = grantId;
    this.activeChecklist = checklist;
    this.stateVersion += 1;
    this._emit();
    return {
      ...checklist,
      stateVersion: this.stateVersion,
    };
  }

  validatePacketLock(grantId, applicantLabel, expectedVersion) {
    const grant = this.catalog.find((g) => g.id === grantId);
    if (!grant) {
      return { ok: false, reason: `Unknown grant_id '${grantId}'.` };
    }
    if (!String(applicantLabel || "").trim()) {
      return { ok: false, reason: "applicantLabel is required (non-empty handle or team name)." };
    }
    if (Number(expectedVersion) !== this.stateVersion) {
      return {
        ok: false,
        reason: `Stale stateVersion ${expectedVersion}; current version is ${this.stateVersion}. Read website_get_navigator_state first.`,
      };
    }
    return { ok: true, grant };
  }

  async lockSubmissionPacket(grantId, applicantLabel, expectedVersion) {
    const check = this.validatePacketLock(grantId, applicantLabel, expectedVersion);
    if (!check.ok) {
      return check;
    }
    const checklist = await buildSubmissionChecklist(this.catalog, grantId);
    const audit = explainEligibility(check.grant, this.profile);
    const packetBody = {
      grant_id: grantId,
      title: check.grant.title,
      platform: check.grant.platform,
      applicant_label: String(applicantLabel).trim(),
      eligibility_status: checklist.eligibility_status,
      audit_status: audit.status,
      checklist_sha256: checklist.canonical_sha256,
      paid_api_cost_usd: 0,
      locked_at_reference: this.profile.reference_date,
    };
    const packet_sha256 = await sha256Hex(packetBody);
    const packet = {
      ok: true,
      packet_id: `PKT-${packet_sha256.slice(0, 10).toUpperCase()}`,
      ...packetBody,
      packet_sha256,
    };
    this.lockedPackets.push(packet);
    this.stateVersion += 1;
    this._emit();
    return {
      ...packet,
      stateVersion: this.stateVersion,
    };
  }

  async runZeroCostWorkflow(promptText = "") {
    if (promptText.trim()) {
      const parsed = interpretDeterministicPrompt(promptText, this.catalog, this.profile);
      this.profile = { ...this.profile, ...parsed.nextProfile };
      const run = await runDeterministicCoordinator(this.catalog, this.profile, parsed.focusGrantId || this.activeGrantId);
      this.lastQuery = run.query;
      if (run.checklist.ok) {
        this.activeGrantId = run.checklist.grant_id;
        this.activeChecklist = run.checklist;
      }
      this.lastDeterministicRun = {
        ...run,
        prompt: promptText,
        refused_out_of_scope: parsed.wantsSubmitForm,
        wants_exclusion: parsed.wantsExclusion,
      };
      this.stateVersion += 1;
      this._emit();
      return this.lastDeterministicRun;
    }
    const run = await runDeterministicCoordinator(this.catalog, this.profile, this.activeGrantId);
    this.lastQuery = run.query;
    if (run.checklist.ok) {
      this.activeChecklist = run.checklist;
    }
    this.lastDeterministicRun = run;
    this._emit();
    return run;
  }
}

export function getOrCreatePage() {
  if (!App.page) {
    App.page = new NavigatorPage();
  }
  return App.page;
}

getOrCreatePage();
