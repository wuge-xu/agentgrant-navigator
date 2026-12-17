// app-ui.js — Connects the browser UI, URL Agent Query Entrypoint, $0.00 Deterministic
// Multi-Agent Coordinator, and WebCrypto SHA-256 verification badge to App.page.
import { App } from "./script.js";

function el(tag, className = "", text = null) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== null) node.textContent = String(text);
  return node;
}

function renderSummary(page) {
  const q = page.lastQuery;
  if (!q) return;
  document.getElementById("stat-total").textContent = String(q.total_catalog);
  document.getElementById("stat-eligible").textContent = String(q.eligible_count);
  document.getElementById("stat-excluded").textContent = String(q.excluded_count);
  document.getElementById("stat-cost").textContent = "$0.00";

  const badge = document.getElementById("webcrypto-badge");
  const digestEl = document.getElementById("catalog-sha");
  if (page.webCryptoVerified) {
    badge.textContent = "WEBCRYPTO SHA-256 VERIFIED";
    badge.className = "badge ok";
  } else {
    badge.textContent = "WEBCRYPTO SHA-256 MISMATCH";
    badge.className = "badge";
  }
  digestEl.textContent = `Catalog SHA-256: ${page.catalogVerifiedSha} | Query SHA-256: ${q.canonical_sha256}`;
}

function renderGrants(page) {
  const q = page.lastQuery;
  if (!q) return;

  const eligibleHost = document.getElementById("eligible-list");
  eligibleHost.replaceChildren();
  if (q.eligible.length === 0) {
    eligibleHost.append(el("p", "grant-meta", "No opportunities match the active filter constraints."));
  } else {
    for (const grant of q.eligible) {
      const card = el(
        "article",
        `grant-card${grant.id === page.activeGrantId ? " selected" : ""}`
      );
      card.dataset.grantId = grant.id;

      const head = el("div", "grant-head");
      const left = el("div");
      left.append(el("div", "grant-title", grant.title));
      left.append(
        el(
          "div",
          "grant-meta",
          `${grant.platform} · ${grant.reward_display} · Deadline ${grant.deadline} · Rail: ${grant.payout_rail}`
        )
      );
      const btn = el("button", "btn secondary", "Checklist");
      btn.type = "button";
      btn.addEventListener("click", () => {
        void page.selectGrant(grant.id);
      });
      head.append(left, btn);
      card.append(head);

      const tags = el("div", "grant-tags");
      tags.append(
        el(
          "span",
          `pill ${grant.payout_cn_compatible === "yes" ? "ok" : "warn"}`,
          grant.payout_cn_compatible === "yes"
            ? "CN Payout Compatible"
            : "eligibility_status: UNCONFIRMED"
        )
      );
      tags.append(el("span", "pill ok", grant.zero_cost_feasible ? "$0.00 Feasible" : "Needs Capital"));
      for (const sk of grant.skills.slice(0, 4)) {
        tags.append(el("span", "pill", sk));
      }
      card.append(tags);

      if (grant.warnings?.length) {
        const wbox = el("div", "warn-box", grant.warnings.map((w) => w.detail).join(" "));
        card.append(wbox);
      }
      eligibleHost.append(card);
    }
  }

  const excludedHost = document.getElementById("excluded-list");
  excludedHost.replaceChildren();
  if (q.excluded.length === 0) {
    excludedHost.append(el("p", "grant-meta", "No excluded grants under current profile."));
  } else {
    for (const grant of q.excluded) {
      const card = el("article", "grant-card");
      card.dataset.grantId = grant.id;
      card.append(el("div", "grant-title", grant.title));
      card.append(
        el(
          "div",
          "grant-meta",
          `${grant.platform} · ${grant.reward_display} · Deadline ${grant.deadline}`
        )
      );
      const reasonBox = el("div", "reason-box");
      for (const r of grant.exclusion_reasons) {
        const line = el("div", "", `[${r.code}] ${r.title}: ${r.detail}`);
        reasonBox.append(line);
      }
      card.append(reasonBox);
      excludedHost.append(card);
    }
  }
}

function renderChecklistAndPackets(page) {
  const cl = page.activeChecklist;
  const titleEl = document.getElementById("checklist-title");
  const statusEl = document.getElementById("checklist-status");
  const listEl = document.getElementById("checklist-steps");
  const shaEl = document.getElementById("checklist-sha");

  if (!cl || !cl.ok) {
    titleEl.textContent = "Select a grant to view checklist";
    listEl.replaceChildren();
    return;
  }

  titleEl.textContent = `${cl.title} (${cl.reward_display})`;
  statusEl.textContent = `Platform: ${cl.platform} | Deadline: ${cl.deadline} | eligibility_status: ${cl.eligibility_status}`;
  listEl.replaceChildren();
  for (const s of cl.steps) {
    listEl.append(el("li", "", s.item));
  }
  shaEl.textContent = `Checklist SHA-256: ${cl.canonical_sha256} | stateVersion=${page.stateVersion}`;

  const packetOut = document.getElementById("packet-output");
  const latest = page.lockedPackets[page.lockedPackets.length - 1];
  if (latest) {
    packetOut.textContent =
      `Locked ${latest.packet_id} for ${latest.grant_id} (applicant=${latest.applicant_label}, ` +
      `cost=$0.00, sha256=${latest.packet_sha256})`;
  } else {
    packetOut.textContent = "No packet locked in this session yet.";
  }
}

function renderDeterministicTrace(page) {
  const run = page.lastDeterministicRun;
  if (!run) return;
  const traceHost = document.getElementById("det-trace");
  traceHost.replaceChildren();
  for (const item of run.agent_trace) {
    const row = el(
      "div",
      "trace-item",
      `Step ${item.step} · ${item.agent} (${item.action}): ${item.summary}`
    );
    traceHost.append(row);
  }
  if (run.refused_out_of_scope) {
    traceHost.append(
      el(
        "div",
        "warn-box",
        "Out-of-scope guardrail triggered: AgentGrant Navigator does not submit external Devpost/HackQuest forms, send on-chain transactions, or claim gated faucets. Follow the checklist URL manually."
      )
    );
  }
  document.getElementById("det-dossier-sha").textContent =
    `Mode: ${run.mode} | Paid API: $0.00 | Dossier SHA-256: ${run.dossier_sha256}`;
}

function syncFilterInputs(page) {
  document.getElementById("f-region").value = page.profile.applicant_region;
  document.getElementById("f-budget").value = String(page.profile.max_budget_usd);
  document.getElementById("f-reward").value = String(page.profile.min_reward_usd);
  document.getElementById("f-deadline").value = page.profile.max_deadline || "";
  document.getElementById("f-skills").value = (page.profile.skills || []).join(", ");
  document.getElementById("f-student").checked = Boolean(page.profile.is_student);
  document.getElementById("f-unconfirmed").checked = Boolean(page.profile.include_unconfirmed_rails);
}

async function applyUrlParameters(page) {
  const params = new URLSearchParams(window.location.search);
  const overrides = {};
  if (params.has("region")) overrides.applicant_region = params.get("region");
  if (params.has("budget")) overrides.max_budget_usd = Number(params.get("budget"));
  if (params.has("min_reward")) overrides.min_reward_usd = Number(params.get("min_reward"));
  if (params.has("deadline")) overrides.max_deadline = params.get("deadline");
  if (params.has("skill")) overrides.skills = params.get("skill");
  if (params.has("student")) overrides.is_student = params.get("student") === "true";

  if (Object.keys(overrides).length > 0) {
    await page.applyFilters(overrides);
    await page.runZeroCostWorkflow();
  }
  const grantParam = params.get("grant");
  if (grantParam) {
    await page.selectGrant(grantParam);
  }

  // Expose structured JSON entrypoint for headless callers & peer scripts
  window.AgentGrantNavigatorAPI = {
    getState: () => page.getState(),
    queryGrants: (filters) => page.applyFilters(filters),
    explainEligibility: (grantId) => page.explainGrant(grantId),
    buildChecklist: (grantId) => page.selectGrant(grantId),
    runDeterministic: (promptText) => page.runZeroCostWorkflow(promptText),
  };

  if (params.get("format") === "json") {
    const pre = document.getElementById("agent-json-export");
    pre.hidden = false;
    pre.textContent = JSON.stringify(page.getState(), null, 2);
  }
}

async function bootUi() {
  const page = App.page;
  page.onChange((p) => {
    renderSummary(p);
    renderGrants(p);
    renderChecklistAndPackets(p);
    renderDeterministicTrace(p);
    syncFilterInputs(p);
  });

  await page.init("./data/grants.json");
  await applyUrlParameters(page);

  document.getElementById("filter-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    await page.applyFilters({
      applicant_region: document.getElementById("f-region").value,
      max_budget_usd: Number(document.getElementById("f-budget").value || 0),
      min_reward_usd: Number(document.getElementById("f-reward").value || 0),
      max_deadline: document.getElementById("f-deadline").value,
      skills: document.getElementById("f-skills").value,
      is_student: document.getElementById("f-student").checked,
      include_unconfirmed_rails: document.getElementById("f-unconfirmed").checked,
    });
    await page.runZeroCostWorkflow();
  });

  document.getElementById("btn-reset-filters").addEventListener("click", async () => {
    await page.applyFilters({
      applicant_region: "CN",
      max_budget_usd: 0,
      min_reward_usd: 0,
      max_deadline: "",
      skills: [],
      is_student: false,
      include_unconfirmed_rails: true,
    });
    await page.runZeroCostWorkflow();
  });

  document.getElementById("btn-det-run").addEventListener("click", async () => {
    const promptVal = document.getElementById("det-prompt").value;
    await page.runZeroCostWorkflow(promptVal);
  });

  for (const presetBtn of document.querySelectorAll("[data-preset]")) {
    presetBtn.addEventListener("click", async () => {
      const cmd = presetBtn.getAttribute("data-preset") || "";
      document.getElementById("det-prompt").value = cmd;
      await page.runZeroCostWorkflow(cmd);
    });
  }

  document.getElementById("btn-lock-packet").addEventListener("click", async () => {
    const label = document.getElementById("packet-label").value || "wuge-xu-builder";
    await page.lockSubmissionPacket(page.activeGrantId, label, page.stateVersion);
  });

  document.getElementById("btn-show-agent-json").addEventListener("click", () => {
    const pre = document.getElementById("agent-json-export");
    pre.hidden = !pre.hidden;
    if (!pre.hidden) {
      pre.textContent = JSON.stringify(page.getState(), null, 2);
    }
  });
}

void bootUi().catch((err) => {
  console.error("Failed to boot AgentGrant Navigator UI", err);
  const badge = document.getElementById("webcrypto-badge");
  if (badge) badge.textContent = `BOOT ERROR: ${err.message}`;
});
