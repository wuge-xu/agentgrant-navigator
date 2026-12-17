"""Pytest suite for AgentGrant Navigator schema, filtering, exclusion gates, and SHA-256 parity."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "src"))

from agentgrant_navigator.catalog import GRANTS_CATALOG, sha256_hex
from agentgrant_navigator.engine import (
    build_submission_checklist,
    explain_eligibility,
    query_grants,
    run_deterministic_coordinator,
)
from agentgrant_navigator.schema_validator import validate_site_bundle


def test_catalog_sanitized_no_secrets() -> None:
    assert len(GRANTS_CATALOG) == 14
    serialized = json.dumps(GRANTS_CATALOG)
    for forbidden in ("sk-", "ghp_", "AIza", "PRIVATE KEY"):
        assert forbidden not in serialized


def test_cn_zero_budget_filtering_and_exclusion_codes() -> None:
    res = query_grants(applicant_region="CN", max_budget_usd=0.0, reference_date="2026-12-17")
    eligible_ids = {g["id"] for g in res["eligible"]}
    excluded_map = {g["id"]: {r["code"] for r in g["exclusion_reasons"]} for g in res["excluded"]}

    assert {"solana-blitz-v11", "bnb-privacy-fourmeme", "bittensor-global-track3", "stellar-full-orbit", "open-agentic-web-challenge"}.issubset(eligible_ids)
    assert "faucet_gated" in excluded_map["bnb-privacy-zama"]
    assert "mainnet_gas_required" in excluded_map["bnb-privacy-hinkal"]
    assert "faucet_gated" in excluded_map["bittensor-global-track1"]
    assert "telecom_credit_gate" in excluded_map["twilio-voice-ai"]
    assert {"deadline_expired", "student_restriction", "region_restricted"}.issubset(excluded_map["superteam-ukraine-student"])
    assert "region_restricted" in excluded_map["superteam-uk-internships"]
    assert "payout_rail_blocked" in excluded_map["oss-algora-stripe-sample"]


def test_student_and_region_overrides() -> None:
    ukraine_grant = next(g for g in GRANTS_CATALOG if g["id"] == "superteam-ukraine-student")
    ua_res = explain_eligibility(
        ukraine_grant,
        {"applicant_region": "UA", "is_student": True, "reference_date": "2026-12-01"},
    )
    assert ua_res["eligible"] is True

    uk_grant = next(g for g in GRANTS_CATALOG if g["id"] == "superteam-uk-internships")
    uk_res = explain_eligibility(uk_grant, {"applicant_region": "UK", "reference_date": "2026-12-17"})
    assert uk_res["eligible"] is True


def test_strict_confirmed_rails_excludes_unconfirmed() -> None:
    res = query_grants(applicant_region="CN", max_budget_usd=0.0, include_unconfirmed_rails=False)
    excluded_map = {g["id"]: {r["code"] for r in g["exclusion_reasons"]} for g in res["excluded"]}
    assert "eligibility_unconfirmed" in excluded_map["open-agentic-web-challenge"]
    assert "eligibility_unconfirmed" in excluded_map["cloud9-jetbrains-cat2"]


def test_skill_and_deadline_filters() -> None:
    res = query_grants(
        applicant_region="CN",
        max_budget_usd=0.0,
        max_deadline="2027-01-20",
        skills=["bittensor"],
    )
    assert [g["id"] for g in res["eligible"]] == ["bittensor-global-track3"]


def test_checklist_and_unconfirmed_flag() -> None:
    cl = build_submission_checklist("open-agentic-web-challenge")
    assert cl["ok"] is True
    assert cl["eligibility_status"] == "UNCONFIRMED"
    assert len(cl["canonical_sha256"]) == 64
    assert any("UNCONFIRMED" in s["item"] for s in cl["steps"])

    bad = build_submission_checklist("does-not-exist")
    assert bad["ok"] is False


def test_deterministic_coordinator_zero_cost() -> None:
    run1 = run_deterministic_coordinator({"applicant_region": "CN", "max_budget_usd": 0})
    run2 = run_deterministic_coordinator({"applicant_region": "CN", "max_budget_usd": 0})
    assert run1["paid_api_cost_usd"] == 0.0
    assert run1["mode"] == "DETERMINISTIC_ZERO_COST_ENGINE"
    assert [t["agent"] for t in run1["agent_trace"]] == [
        "grant_navigator",
        "eligibility_auditor",
        "checklist_builder",
    ]
    assert run1["dossier_sha256"] == run2["dossier_sha256"]


def test_agent_manifest_and_network_schema() -> None:
    report = validate_site_bundle(DOCS)
    assert report["ok"] is True, f"Schema validation errors: {report['errors']}"
    assert report["network_name"] == "agentgrant_navigator"
    assert report["front_man"] == "grant_navigator"
    assert report["agent_count"] == 3
    assert report["toolbox_count"] == 5


def test_docs_grants_json_canonical_sha256() -> None:
    data = json.loads((DOCS / "data" / "grants.json").read_text(encoding="utf-8"))
    computed = sha256_hex({"metadata": data["metadata"], "grants": data["grants"]})
    assert data["canonical_sha256"] == computed


def test_bridge_and_well_known_files_exist() -> None:
    for rel in (
        ".nojekyll",
        "agent-mcp.json",
        ".well-known/nsdeploy.json",
        ".well-known/nsdeploy-agent.json",
        "bridge/action-bridge.html",
        "bridge/agent-manifest.json",
        "bridge/bridge-actions.js",
        "runtime/index.js",
    ):
        assert (DOCS / rel).exists(), f"Missing {rel}"
