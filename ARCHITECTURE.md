# Architecture & Phase 1 `$0.00` Runtime Audit

## 1. Phase 1 Official Cognizant Runtime Audit (`$0.00` Feasibility Gate)

Before writing any code, we shallow-cloned `https://github.com/cognizant-ai-labs/agentic-web` and inspected its spec (`docs/worldwide_agentic_web_mvp_spec.md`), reference runtime (`skills/agentify-website/runtime/`), and Stage 1 conformance checker (`conformance/`).

### Key Findings (Source-Verified)
1. **Zero Publisher Cost & Zero Hardcoded Keys Required (`PASS`)**:
   - `README.md` (lines 45, 77) specifies that visitors choose their own LLM provider/key so the site host **does not pay for LLM calls**.
   - `conformance/criteria.mjs` checks `F1 files.secrets` and `P6 page.key` explicitly **forbid** embedding API keys in public files.
   - `conformance/how_it_works.md` (lines 25–30, 148–151) shows `check_site.mjs` runs `page.runs` using a fake key + `scripted_model.mjs`, and `page.model` skips real provider calls when no judge key is set.
2. **Why Dual-Mode Architecture is Required**:
   - `conformance/page_rules.mjs` (lines 170–176) fails `page.runs` (`nothingRan` or `browserModel`) if a site uses only `browser://local` without a BYOK router & key field.
   - Meanwhile, `conformance/driver_scripts.mjs` (line 160, `KEYLESS_WORDS`) explicitly recognizes and avoids zero-key/demo buttons during conformance key entry.
   - Therefore, **AgentGrant Navigator** implements a clean **Dual-Mode Architecture**:
     - **Path A (Official BYOK Reference Runtime)**: Unmodified `docs/runtime/` wired to `#agent-app`, `agent-manifest.json`, `agentgrant_navigator.network.json`, `site-actions.js`, and `bridge/action-bridge.html` — passes Stage 1 `check_site.mjs`.
     - **Path B ($0.00 Deterministic Multi-Agent Engine)**: In-browser deterministic 3-agent engine (`docs/navigator-core.js`) executing the exact same filtering, exclusion-gating, checklist, and packet-lock logic at `$0.00` without any external LLM key.

## 2. Multi-Agent Network Topology

- **`grant_navigator`** (`front_man`): Orchestrates state inspection (`website_get_navigator_state`) and delegates to specialist sub-agents.
- **`eligibility_auditor`**: Audits constraints (region, student status, `$0.00` budget, faucet/gas/telecom gates, payout rails) via `website_query_grants` and `website_explain_eligibility`.
- **`checklist_builder`**: Generates submission checklists (`website_build_checklist`) and handles user-confirmed local packet locking (`website_lock_submission_packet`, `effect: "irreversible"`).

## 3. Security & Privacy Boundary

- Strictly sanitized public competition catalog (`docs/data/grants.json`, 14 records from `BOUNTY/data/`).
- Zero `.secrets/`, zero wallet seeds, zero API keys, zero personal PII.
- All outputs verified by `scripts/leak_guard.py` (`0 leaks`).
