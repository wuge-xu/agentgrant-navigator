# AgentGrant Navigator

> **Open Agentic Web Challenge ($10,000, Devpost)** — Zero-cost (`$0.00` Paid API) Open Agentic Web multi-agent hackathon & grant eligibility navigator with deterministic local adapter, optional BYOK runtime, cross-site action bridge, and browser WebCrypto SHA-256 verification.

- **Live GitHub Pages**: https://wuge-xu.github.io/agentgrant-navigator/
- **Proof & Integrity Ledger**: https://wuge-xu.github.io/agentgrant-navigator/proof.html
- **Public Manifest**: https://wuge-xu.github.io/agentgrant-navigator/agent-manifest.json
- **Resolved Agent Network JSON**: https://wuge-xu.github.io/agentgrant-navigator/agentgrant_navigator.network.json
- **License**: [MIT](./LICENSE) (browser runtime in `docs/runtime/` is Apache-2.0 from `cognizant-ai-labs/agentic-web`)

## Features

1. **100% Conformant Open Agentic Web Bundle**
   - Unmodified Cognizant Reference Browser Runtime (`docs/runtime/`), compiled `agentgrant_navigator.network.json` (3 agents: `grant_navigator`, `eligibility_auditor`, `checklist_builder`; 5 grounded `website_*` actions), `agent-manifest.json` (`llm_router.mock = false`, BYOK-ready), `.well-known/nsdeploy*.json`, `agent-mcp.json`, and `bridge/action-bridge.html`.
   - Passes Cognizant's official `conformance/check_site.mjs` Stage 1 check (`Result: PASS`).
2. **$0.00 Deterministic Multi-Agent Engine (Zero-Key Immediate Mode)**
   - Works out-of-the-box in any browser with **zero paid API keys** (`$0.00`).
   - Filters sanitized public hackathons/bounties by **region**, **max capital budget (`$0.00`)**, **min reward**, **deadline cutoff**, **skills**, and **student status**.
   - Transparently explains **why** gated opportunities are excluded (`faucet_gated`, `mainnet_gas_required`, `student_restriction`, `region_restricted`, `payout_rail_blocked`, `telecom_credit_gate`, `deadline_expired`, `eligibility_unconfirmed`).
   - Builds platform-specific submission checklists and locks local verifiable packets (`PKT-*`) with confirmation.
3. **Standard Agent-to-Agent Entrypoints**
   - Cross-site read actions (`get_navigator_state`, `query_grants`, `explain_eligibility`) shared with `callerOrigins: ["*"]` via `docs/bridge/action-bridge.html` & `docs/bridge/bridge-actions.js`.
   - Programmatic browser entrypoint `window.AgentGrantNavigatorAPI` and URL query mode (`?region=CN&budget=0&skill=bittensor&format=json`).
4. **WebCrypto `crypto.subtle.digest("SHA-256")` Parity**
   - Computes canonical JSON SHA-256 digests directly in browser memory (`WEBCRYPTO SHA-256 VERIFIED`) and matches Python `hashlib.sha256` byte-for-byte.

## Quick Verification

```bash
# Run Python unit & schema tests (10/10)
pytest tests -v

# Run Node.js WebCrypto & network parity tests (6/6)
node --test "tests/test_navigator_js.mjs"

# Validate local bundle via CLI
python -m agentgrant_navigator validate
```
