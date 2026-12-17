// navigator-core.js — Pure deterministic filtering, eligibility explanation,
// checklist generation, 3-agent coordinator, and WebCrypto SHA-256 verification.
// Zero network calls, zero paid API keys ($0.00), safe in Browser & Node.js.

export const DEFAULT_PROFILE = {
  applicant_region: "CN",
  is_student: false,
  max_budget_usd: 0,
  reference_date: "2026-12-17",
  min_reward_usd: 0,
  max_deadline: "",
  skills: [],
  include_unconfirmed_rails: true,
};

function sortKeysDeep(value) {
  if (Array.isArray(value)) {
    return value.map(sortKeysDeep);
  }
  if (value !== null && typeof value === "object") {
    const sorted = {};
    for (const key of Object.keys(value).sort()) {
      sorted[key] = sortKeysDeep(value[key]);
    }
    return sorted;
  }
  return value;
}

export function canonicalJson(data) {
  return JSON.stringify(sortKeysDeep(data));
}

export async function sha256Hex(data) {
  const text = typeof data === "string" ? data : canonicalJson(data);
  const bytes = new TextEncoder().encode(text);
  const subtle = globalThis.crypto?.subtle;
  if (!subtle) {
    throw new Error("WebCrypto crypto.subtle is unavailable in this environment.");
  }
  const digest = await subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function normalizeSkills(skills) {
  if (!skills) return [];
  if (typeof skills === "string") {
    return skills
      .split(",")
      .map((s) => s.trim().toLowerCase())
      .filter(Boolean);
  }
  return skills.map((s) => String(s).trim().toLowerCase()).filter(Boolean);
}

function asCleanNumber(value, fallback = 0) {
  const num = Number(value);
  if (!Number.isFinite(num)) return fallback;
  return Number.isInteger(num) ? num : num;
}

export function explainEligibility(grant, profile = {}) {
  const cfg = { ...DEFAULT_PROFILE, ...profile };
  const region = String(cfg.applicant_region || "CN").toUpperCase();
  const isStudent = Boolean(cfg.is_student);
  const maxBudget = asCleanNumber(cfg.max_budget_usd, 0);
  const refDate = String(cfg.reference_date || DEFAULT_PROFILE.reference_date);
  const includeUnconfirmed = cfg.include_unconfirmed_rails !== false;

  const reasons = [];
  const warnings = [];

  if (grant.deadline < refDate) {
    reasons.push({
      code: "deadline_expired",
      title: "Deadline Expired",
      detail: `Deadline ${grant.deadline} is earlier than reference date ${refDate}.`,
    });
  }

  if (grant.student_only && !isStudent) {
    reasons.push({
      code: "student_restriction",
      title: "Student-Only Restriction",
      detail: "Program explicitly restricts eligibility to enrolled students.",
    });
  }

  if (grant.region_policy === "ukraine_only" && region !== "UA") {
    reasons.push({
      code: "region_restricted",
      title: "Regional Residency Restriction",
      detail: `Restricted to Ukraine applicants (profile region=${region}).`,
    });
  } else if (grant.region_policy === "uk_only" && region !== "UK") {
    reasons.push({
      code: "region_restricted",
      title: "Regional Residency Restriction",
      detail: `Restricted to United Kingdom applicants (profile region=${region}).`,
    });
  }

  if (maxBudget <= 0) {
    if (grant.faucet_gated) {
      reasons.push({
        code: "faucet_gated",
        title: "Faucet Mainnet-Balance Gate",
        detail: "Requires testnet faucet tokens gated by mainnet BNB/ETH balances or manual social verification.",
      });
    }
    if (grant.mainnet_gas_required) {
      reasons.push({
        code: "mainnet_gas_required",
        title: "Mainnet Gas / Capital Required",
        detail: "Requires real mainnet gas spend, violating the $0.00 capital constraint.",
      });
    }
    if (grant.telecom_credit_gate) {
      reasons.push({
        code: "telecom_credit_gate",
        title: "Telecom / Trial Credit Gate",
        detail: "Requires carrier-verified phone number or paid telecom trial credit.",
      });
    }
  }

  if (region === "CN") {
    const cnStatus = grant.payout_cn_compatible;
    if (cnStatus === "no") {
      reasons.push({
        code: "payout_rail_blocked",
        title: "Incompatible Payout Rail",
        detail: `Payout rail '${grant.payout_rail}' is unavailable for CN individual settlement.`,
      });
    } else if (cnStatus === "unconfirmed") {
      if (includeUnconfirmed) {
        warnings.push({
          code: "eligibility_unconfirmed",
          title: "Manual Payout Rule Verification Required",
          detail: "eligibility_status: UNCONFIRMED — verify individual payout terms in browser before submitting.",
        });
      } else {
        reasons.push({
          code: "eligibility_unconfirmed",
          title: "Unconfirmed Payout Eligibility",
          detail: "Excluded because strict confirmed-only mode is enabled and CN individual payout is UNCONFIRMED.",
        });
      }
    }
  }

  const eligible = reasons.length === 0;
  const status = eligible
    ? warnings.length === 0
      ? "ELIGIBLE"
      : "ELIGIBLE_WITH_MANUAL_CHECK"
    : "EXCLUDED";

  return {
    grant_id: grant.id,
    title: grant.title,
    eligible,
    status,
    exclusion_reasons: reasons,
    warnings,
  };
}

export async function queryGrants(catalog, profile = {}) {
  const reqSkills = normalizeSkills(profile.skills);
  const cleanProfile = {
    applicant_region: String(profile.applicant_region || DEFAULT_PROFILE.applicant_region).toUpperCase(),
    is_student: Boolean(profile.is_student),
    max_budget_usd: asCleanNumber(profile.max_budget_usd, 0),
    min_reward_usd: asCleanNumber(profile.min_reward_usd, 0),
    max_deadline: String(profile.max_deadline || ""),
    skills: reqSkills,
    include_unconfirmed_rails: profile.include_unconfirmed_rails !== false,
    reference_date: String(profile.reference_date || DEFAULT_PROFILE.reference_date),
  };

  const eligible = [];
  const excluded = [];

  for (const grant of catalog) {
    const audit = explainEligibility(grant, cleanProfile);
    const extraReasons = [...audit.exclusion_reasons];

    if (grant.reward_usd < cleanProfile.min_reward_usd) {
      extraReasons.push({
        code: "below_min_reward",
        title: "Below Minimum Reward",
        detail: `Reward $${grant.reward_usd} is below requested minimum $${Math.trunc(cleanProfile.min_reward_usd)}.`,
      });
    }

    if (cleanProfile.max_deadline && grant.deadline > cleanProfile.max_deadline) {
      extraReasons.push({
        code: "after_deadline_window",
        title: "Outside Deadline Window",
        detail: `Deadline ${grant.deadline} is after requested cutoff ${cleanProfile.max_deadline}.`,
      });
    }

    if (reqSkills.length > 0) {
      const grantSkills = new Set((grant.skills || []).map((s) => s.toLowerCase()));
      if (!reqSkills.some((sk) => grantSkills.has(sk))) {
        extraReasons.push({
          code: "skill_mismatch",
          title: "Skill Filter Mismatch",
          detail: `None of requested skills [${reqSkills.join(", ")}] matched [${Array.from(grantSkills).sort().join(", ")}].`,
        });
      }
    }

    const enriched = {
      ...grant,
      audit_status: extraReasons.length === 0 ? audit.status : "EXCLUDED",
      exclusion_reasons: extraReasons,
      warnings: audit.warnings,
    };
    if (extraReasons.length === 0) {
      eligible.push(enriched);
    } else {
      excluded.push(enriched);
    }
  }

  eligible.sort((a, b) => {
    if (b.reward_usd !== a.reward_usd) return b.reward_usd - a.reward_usd;
    if (a.deadline !== b.deadline) return a.deadline.localeCompare(b.deadline);
    return a.id.localeCompare(b.id);
  });
  excluded.sort((a, b) => a.id.localeCompare(b.id));

  const canonical_sha256 = await sha256Hex({
    profile: cleanProfile,
    eligible_ids: eligible.map((g) => g.id),
    excluded_ids: excluded.map((g) => g.id),
  });

  return {
    profile: cleanProfile,
    total_catalog: catalog.length,
    eligible_count: eligible.length,
    excluded_count: excluded.length,
    eligible,
    excluded,
    canonical_sha256,
  };
}

export async function buildSubmissionChecklist(catalog, grantId) {
  const target = catalog.find((g) => g.id === grantId);
  if (!target) {
    return { ok: false, reason: `Unknown grant_id '${grantId}'.` };
  }

  const steps = [
    { step: 1, item: "Confirm license & zero-leak scan (scripts/leak_guard.py -> 0 leaks)", required: true },
    { step: 2, item: `Verify deadline (${target.deadline}) and payout rail (${target.payout_rail})`, required: true },
  ];
  target.deliverables.forEach((d, idx) => {
    steps.push({ step: idx + 3, item: d, required: true });
  });
  if (target.payout_cn_compatible === "unconfirmed") {
    steps.push({
      step: steps.length + 1,
      item: "eligibility_status: UNCONFIRMED — manually verify individual payout terms in signed-in browser before submitting",
      required: true,
    });
  }

  const checklist = {
    ok: true,
    grant_id: target.id,
    title: target.title,
    platform: target.platform,
    deadline: target.deadline,
    reward_display: target.reward_display,
    eligibility_status: target.payout_cn_compatible === "unconfirmed" ? "UNCONFIRMED" : "CONFIRMED_CN_COMPATIBLE",
    steps,
  };
  checklist.canonical_sha256 = await sha256Hex(checklist);
  return checklist;
}

export async function runDeterministicCoordinator(catalog, profile = {}, focusGrantId = null) {
  const query = await queryGrants(catalog, profile);
  const chosenId = focusGrantId || query.eligible[0]?.id || catalog[0]?.id || "";
  const checklist = await buildSubmissionChecklist(catalog, chosenId);

  const trace = [
    {
      step: 1,
      agent: "grant_navigator",
      action: "website_get_navigator_state",
      summary: `Loaded ${query.total_catalog} sanitized public opportunities at $${query.profile.max_budget_usd} capital budget.`,
    },
    {
      step: 2,
      agent: "eligibility_auditor",
      action: "website_query_grants + website_explain_eligibility",
      summary: `Filtered ${query.eligible_count} eligible targets and explained ${query.excluded_count} exclusions (faucet/mainnet/student/region/rail gates).`,
    },
    {
      step: 3,
      agent: "checklist_builder",
      action: "website_build_checklist",
      summary: `Generated ${checklist.steps?.length || 0}-step checklist for '${chosenId}'.`,
    },
  ];

  const dossier_sha256 = await sha256Hex({
    query_sha256: query.canonical_sha256,
    checklist_sha256: checklist.canonical_sha256 || "",
    trace,
  });

  return {
    mode: "DETERMINISTIC_ZERO_COST_ENGINE",
    paid_api_cost_usd: 0,
    query,
    checklist,
    agent_trace: trace,
    dossier_sha256,
  };
}

export function interpretDeterministicPrompt(promptText, catalog, currentProfile = {}) {
  const text = String(promptText || "").toLowerCase();
  const nextProfile = { ...DEFAULT_PROFILE, ...currentProfile };

  if (/\b(uk|united kingdom)\b/.test(text)) nextProfile.applicant_region = "UK";
  else if (/\b(ua|ukraine)\b/.test(text)) nextProfile.applicant_region = "UA";
  else if (/\b(us|usa)\b/.test(text)) nextProfile.applicant_region = "US";
  else if (/\b(cn|china)\b/.test(text)) nextProfile.applicant_region = "CN";

  if (/\bstudent\b/.test(text) && !/\bnon-?student\b/.test(text)) {
    nextProfile.is_student = true;
  }

  const budgetMatch = text.match(/budget\s*[:=]?\s*\$?(\d+)/);
  if (budgetMatch) nextProfile.max_budget_usd = Number(budgetMatch[1]);
  else if (/\$0|zero[- ]cost|free/.test(text)) nextProfile.max_budget_usd = 0;

  const rewardMatch = text.match(/(?:min|>=|at least)\s*\$?(\d+)/);
  if (rewardMatch) nextProfile.min_reward_usd = Number(rewardMatch[1]);

  const dateMatch = text.match(/(202\d-\d{2}-\d{2})/);
  if (dateMatch) nextProfile.max_deadline = dateMatch[1];

  const knownSkills = ["ai-agents", "web", "python", "javascript", "typescript", "solana", "privacy", "bittensor", "stellar", "fhe", "solidity", "gaming"];
  const matchedSkills = knownSkills.filter((sk) => text.includes(sk));
  if (matchedSkills.length > 0) nextProfile.skills = matchedSkills;

  const matchedGrant = catalog.find(
    (g) => text.includes(g.id.toLowerCase()) || g.title.toLowerCase().split(" ").some((w) => w.length > 4 && text.includes(w))
  );

  const wantsExclusion = /why|exclud|reject|gate|faucet|student|ineligible|block/.test(text);
  const wantsSubmitForm = /submit the|fill.*form|apply.*for me|send.*tx|claim.*faucet/.test(text);

  return {
    nextProfile,
    focusGrantId: matchedGrant ? matchedGrant.id : null,
    wantsExclusion,
    wantsSubmitForm,
  };
}
