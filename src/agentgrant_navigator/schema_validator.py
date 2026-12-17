"""Local validator for Cognizant Agentic Web manifest and network JSON files."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

KEY_PATTERNS = [
    re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\botk_[A-Za-z0-9_-]{12,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z\-_]{30,}\b"),
    re.compile(r"\b(ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
]


def _extract_agent_map(network: dict[str, Any]) -> dict[str, dict[str, Any]]:
    tools = network.get("tools")
    if not isinstance(tools, list):
        return {}
    agents: dict[str, dict[str, Any]] = {}
    for item in tools:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            agents[item["name"]] = item
    return agents


def validate_site_bundle(docs_dir: Path) -> dict[str, Any]:
    """Validate manifest, resolved network JSON, bridge, .nojekyll, and secret hygiene."""
    errors: list[str] = []
    warnings: list[str] = []

    manifest_path = docs_dir / "agent-manifest.json"
    if not manifest_path.exists():
        return {"ok": False, "errors": ["Missing agent-manifest.json"], "warnings": []}

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"ok": False, "errors": [f"Invalid JSON in agent-manifest.json: {exc}"], "warnings": []}

    networks = manifest.get("networks")
    if not isinstance(networks, list) or not networks:
        errors.append("agent-manifest.json must contain a non-empty 'networks' list.")
        return {"ok": False, "errors": errors, "warnings": warnings}

    primary = networks[0]
    for field in ("name", "front_man", "hocon"):
        if not isinstance(primary.get(field), str) or not primary[field].strip():
            errors.append(f"networks[0] missing non-empty '{field}'.")

    router = manifest.get("llm_router", {})
    if not isinstance(router, dict) or (not router.get("base_url") and not router.get("byok_router")):
        errors.append("llm_router must specify base_url or byok_router.")
    if router.get("mock") is True:
        warnings.append("llm_router.mock is true; production sites should set mock=false with BYOK.")

    if "peer_policy" not in manifest:
        errors.append("Manifest must declare 'peer_policy'.")

    actions_cfg = manifest.get("actions", {})
    agent_tools = actions_cfg.get("agentTools", [])
    if not isinstance(agent_tools, list) or not agent_tools:
        errors.append("actions.agentTools must declare at least one grounded website_* capability.")

    hocon_rel = str(primary.get("hocon", "")).lstrip("./")
    network_path = docs_dir / hocon_rel
    if not network_path.exists():
        errors.append(f"Missing resolved network file: {hocon_rel}")
        return {"ok": False, "errors": errors, "warnings": warnings}

    try:
        network = json.loads(network_path.read_text(encoding="utf-8"))
    except Exception as exc:
        errors.append(f"Invalid JSON in {hocon_rel}: {exc}")
        return {"ok": False, "errors": errors, "warnings": warnings}

    agent_map = _extract_agent_map(network)
    if not agent_map:
        errors.append("Network 'tools' must define at least one agent.")

    front_man = primary.get("front_man", "")
    if front_man not in agent_map:
        errors.append(f"front_man '{front_man}' is not defined in {hocon_rel}.")

    has_instructions = any(
        isinstance(a.get("instructions"), str) and a["instructions"].strip()
        for a in agent_map.values()
        if "toolbox" not in a
    )
    if not has_instructions:
        errors.append("At least one agent must have non-empty instructions.")

    for agent_name, agent_def in agent_map.items():
        if "toolbox" in agent_def:
            continue
        for ref in agent_def.get("tools", []):
            if isinstance(ref, str):
                if ref.startswith("http://") or ref.startswith("https://"):
                    if ref.startswith("http://") and "127.0.0.1" not in ref and "localhost" not in ref:
                        errors.append(f"Non-HTTPS peer URL in {agent_name}: {ref}")
                elif ref not in agent_map and not ref.startswith("website_"):
                    errors.append(f"Agent '{agent_name}' references unknown tool '{ref}'.")

    for req_file in ("links.json", "agent-mcp.json", ".nojekyll", "bridge/action-bridge.html", "bridge/agent-manifest.json", "runtime/index.js"):
        if not (docs_dir / req_file).exists():
            errors.append(f"Missing required bundle file: {req_file}")

    for json_file in docs_dir.glob("*.json"):
        raw = json_file.read_text(encoding="utf-8", errors="ignore")
        for pat in KEY_PATTERNS:
            if pat.search(raw):
                errors.append(f"Potential API key leaked in {json_file.name}")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "network_name": primary.get("name"),
        "front_man": front_man,
        "agent_count": sum(1 for a in agent_map.values() if "toolbox" not in a),
        "toolbox_count": sum(1 for a in agent_map.values() if "toolbox" in a),
    }
