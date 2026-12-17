"""Deterministic filtering, eligibility explanation, checklist builder, and 3-agent trace."""

from __future__ import annotations

from typing import Any

from .catalog import CATALOG_METADATA, GRANTS_CATALOG, sha256_hex

DEFAULT_PROFILE: dict[str, Any] = {
    "applicant_region": "CN",
    "is_student": False,
    "max_budget_usd": 0.0,
    "reference_date": "2026-12-17",
    "min_reward_usd": 0,
    "max_deadline": "",
    "skills": [],
    "include_unconfirmed_rails": True,
}


def _normalize_skills(skills: Any) -> list[str]:
    if not skills:
        return []
    if isinstance(skills, str):
        parts = [p.strip().lower() for p in skills.split(",")]
        return [p for p in parts if p]
    return [str(s).strip().lower() for s in skills if str(s).strip()]


def explain_eligibility(grant: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
    """Evaluate a single grant against applicant constraints and explain every exclusion or warning."""
    cfg = {**DEFAULT_PROFILE, **(profile or {})}
    region = str(cfg.get("applicant_region", "CN")).upper()
    is_student = bool(cfg.get("is_student", False))
    max_budget = float(cfg.get("max_budget_usd", 0.0))
    ref_date = str(cfg.get("reference_date", CATALOG_METADATA["reference_date"]))
    include_unconfirmed = bool(cfg.get("include_unconfirmed_rails", True))

    reasons: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    if grant["deadline"] < ref_date:
        reasons.append({
            "code": "deadline_expired",
            "title": "Deadline Expired",
            "detail": f"Deadline {grant['deadline']} is earlier than reference date {ref_date}.",
        })

    if grant["student_only"] and not is_student:
        reasons.append({
            "code": "student_restriction",
            "title": "Student-Only Restriction",
            "detail": "Program explicitly restricts eligibility to enrolled students.",
        })

    rpolicy = grant["region_policy"]
    if rpolicy == "ukraine_only" and region != "UA":
        reasons.append({
            "code": "region_restricted",
            "title": "Regional Residency Restriction",
            "detail": f"Restricted to Ukraine applicants (profile region={region}).",
        })
    elif rpolicy == "uk_only" and region != "UK":
        reasons.append({
            "code": "region_restricted",
            "title": "Regional Residency Restriction",
            "detail": f"Restricted to United Kingdom applicants (profile region={region}).",
        })

    if max_budget <= 0.0:
        if grant["faucet_gated"]:
            reasons.append({
                "code": "faucet_gated",
                "title": "Faucet Mainnet-Balance Gate",
                "detail": "Requires testnet faucet tokens gated by mainnet BNB/ETH balances or manual social verification.",
            })
        if grant["mainnet_gas_required"]:
            reasons.append({
                "code": "mainnet_gas_required",
                "title": "Mainnet Gas / Capital Required",
                "detail": "Requires real mainnet gas spend, violating the $0.00 capital constraint.",
            })
        if grant["telecom_credit_gate"]:
            reasons.append({
                "code": "telecom_credit_gate",
                "title": "Telecom / Trial Credit Gate",
                "detail": "Requires carrier-verified phone number or paid telecom trial credit.",
            })

    if region == "CN":
        cn_status = grant["payout_cn_compatible"]
        if cn_status == "no":
            reasons.append({
                "code": "payout_rail_blocked",
                "title": "Incompatible Payout Rail",
                "detail": f"Payout rail '{grant['payout_rail']}' is unavailable for CN individual settlement.",
            })
        elif cn_status == "unconfirmed":
            if include_unconfirmed:
                warnings.append({
                    "code": "eligibility_unconfirmed",
                    "title": "Manual Payout Rule Verification Required",
                    "detail": "eligibility_status: UNCONFIRMED — verify individual payout terms in browser before submitting.",
                })
            else:
                reasons.append({
                    "code": "eligibility_unconfirmed",
                    "title": "Unconfirmed Payout Eligibility",
                    "detail": "Excluded because strict confirmed-only mode is enabled and CN individual payout is UNCONFIRMED.",
                })

    eligible = len(reasons) == 0
    if eligible and not warnings:
        status = "ELIGIBLE"
    elif eligible:
        status = "ELIGIBLE_WITH_MANUAL_CHECK"
    else:
        status = "EXCLUDED"

    return {
        "grant_id": grant["id"],
        "title": grant["title"],
        "eligible": eligible,
        "status": status,
        "exclusion_reasons": reasons,
        "warnings": warnings,
    }


def query_grants(
    *,
    applicant_region: str = "CN",
    is_student: bool = False,
    max_budget_usd: float = 0.0,
    min_reward_usd: float = 0.0,
    max_deadline: str = "",
    skills: list[str] | str | None = None,
    include_unconfirmed_rails: bool = True,
    reference_date: str = CATALOG_METADATA["reference_date"],
    catalog: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Filter grants deterministically and return both eligible matches and excluded explanations."""
    items = catalog if catalog is not None else GRANTS_CATALOG
    req_skills = _normalize_skills(skills)
    profile = {
        "applicant_region": applicant_region,
        "is_student": is_student,
        "max_budget_usd": max_budget_usd,
        "min_reward_usd": min_reward_usd,
        "max_deadline": max_deadline,
        "skills": req_skills,
        "include_unconfirmed_rails": include_unconfirmed_rails,
        "reference_date": reference_date,
    }

    eligible: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []

    for grant in items:
        audit = explain_eligibility(grant, profile)
        extra_reasons = list(audit["exclusion_reasons"])

        if grant["reward_usd"] < float(min_reward_usd):
            extra_reasons.append({
                "code": "below_min_reward",
                "title": "Below Minimum Reward",
                "detail": f"Reward ${grant['reward_usd']} is below requested minimum ${int(min_reward_usd)}.",
            })

        if max_deadline and grant["deadline"] > max_deadline:
            extra_reasons.append({
                "code": "after_deadline_window",
                "title": "Outside Deadline Window",
                "detail": f"Deadline {grant['deadline']} is after requested cutoff {max_deadline}.",
            })

        if req_skills:
            grant_skills = {s.lower() for s in grant["skills"]}
            if not any(sk in grant_skills for sk in req_skills):
                extra_reasons.append({
                    "code": "skill_mismatch",
                    "title": "Skill Filter Mismatch",
                    "detail": f"None of requested skills {req_skills} matched {sorted(grant_skills)}.",
                })

        enriched = {
            **grant,
            "audit_status": audit["status"] if not extra_reasons else "EXCLUDED",
            "exclusion_reasons": extra_reasons,
            "warnings": audit["warnings"],
        }
        if not extra_reasons:
            eligible.append(enriched)
        else:
            excluded.append(enriched)

    eligible.sort(key=lambda g: (-g["reward_usd"], g["deadline"], g["id"]))
    excluded.sort(key=lambda g: (g["id"],))

    payload = {
        "profile": profile,
        "total_catalog": len(items),
        "eligible_count": len(eligible),
        "excluded_count": len(excluded),
        "eligible": eligible,
        "excluded": excluded,
    }
    payload["canonical_sha256"] = sha256_hex({
        "profile": profile,
        "eligible_ids": [g["id"] for g in eligible],
        "excluded_ids": [g["id"] for g in excluded],
    })
    return payload


def build_submission_checklist(grant_id: str, catalog: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Generate a deterministic submission checklist for a single grant ID."""
    items = catalog if catalog is not None else GRANTS_CATALOG
    target = next((g for g in items if g["id"] == grant_id), None)
    if target is None:
        return {"ok": False, "reason": f"Unknown grant_id '{grant_id}'."}

    steps = [
        {"step": 1, "item": "Confirm license & zero-leak scan (scripts/leak_guard.py -> 0 leaks)", "required": True},
        {"step": 2, "item": f"Verify deadline ({target['deadline']}) and payout rail ({target['payout_rail']})", "required": True},
    ]
    for idx, d in enumerate(target["deliverables"], start=3):
        steps.append({"step": idx, "item": d, "required": True})

    if target["payout_cn_compatible"] == "unconfirmed":
        steps.append({
            "step": len(steps) + 1,
            "item": "eligibility_status: UNCONFIRMED — manually verify individual payout terms in signed-in browser before submitting",
            "required": True,
        })

    checklist = {
        "ok": True,
        "grant_id": target["id"],
        "title": target["title"],
        "platform": target["platform"],
        "deadline": target["deadline"],
        "reward_display": target["reward_display"],
        "eligibility_status": "UNCONFIRMED" if target["payout_cn_compatible"] == "unconfirmed" else "CONFIRMED_CN_COMPATIBLE",
        "steps": steps,
    }
    checklist["canonical_sha256"] = sha256_hex(checklist)
    return checklist


def run_deterministic_coordinator(profile: dict[str, Any] | None = None, focus_grant_id: str | None = None) -> dict[str, Any]:
    """Execute the 3-agent deterministic workflow ($0.00, zero LLM API calls)."""
    cfg = {**DEFAULT_PROFILE, **(profile or {})}
    query_res = query_grants(**cfg)
    chosen_id = focus_grant_id or (query_res["eligible"][0]["id"] if query_res["eligible"] else GRANTS_CATALOG[0]["id"])
    checklist = build_submission_checklist(chosen_id)

    trace = [
        {
            "step": 1,
            "agent": "grant_navigator",
            "action": "website_get_navigator_state",
            "summary": f"Loaded {query_res['total_catalog']} sanitized public opportunities at $0.00 capital budget.",
        },
        {
            "step": 2,
            "agent": "eligibility_auditor",
            "action": "website_query_grants + website_explain_eligibility",
            "summary": (
                f"Filtered {query_res['eligible_count']} eligible targets and explained "
                f"{query_res['excluded_count']} exclusions (faucet/mainnet/student/region/rail gates)."
            ),
        },
        {
            "step": 3,
            "agent": "checklist_builder",
            "action": "website_build_checklist",
            "summary": f"Generated {len(checklist.get('steps', []))}-step checklist for '{chosen_id}'.",
        },
    ]

    result = {
        "mode": "DETERMINISTIC_ZERO_COST_ENGINE",
        "paid_api_cost_usd": 0.0,
        "query": query_res,
        "checklist": checklist,
        "agent_trace": trace,
    }
    result["dossier_sha256"] = sha256_hex({
        "query_sha256": query_res["canonical_sha256"],
        "checklist_sha256": checklist.get("canonical_sha256", ""),
        "trace": trace,
    })
    return result
