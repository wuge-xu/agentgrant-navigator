# Submission Draft — Open Agentic Web Challenge ($10,000)

> **eligibility_status: UNCONFIRMED — 提报前人工核验中国个人领奖条款**  
> Note: `*.devpost.com/rules` is Cloudflare-protected against automated HTTP clients; manually verify individual payout & China residency eligibility in signed-in Chrome (`https://cognizant-agenticweb.devpost.com/rules`) before submitting.  
> **YouTube Demo Requirement**: Upload `docs/demo/agentgrant-navigator-demo.mp4` (`< 2 minutes`, 1080p H.264/AAC) to YouTube as Public/Unlisted and paste the YouTube URL in Devpost's video field.

---

## Project Title
**AgentGrant Navigator**

## Tagline (Short Pitch)
Zero-cost Open Agentic Web multi-agent hackathon & grant eligibility auditor with deterministic local adapter, optional BYOK runtime, cross-site bridge, and WebCrypto SHA-256 verification.

## Try It Out Links
- **Live Agentic Website (GitHub Pages)**: `https://wuge-xu.github.io/agentgrant-navigator/`
- **Cryptographic & Conformance Proof Ledger**: `https://wuge-xu.github.io/agentgrant-navigator/proof.html`
- **Public Agent Manifest**: `https://wuge-xu.github.io/agentgrant-navigator/agent-manifest.json`
- **Resolved Agent Network JSON**: `https://wuge-xu.github.io/agentgrant-navigator/agentgrant_navigator.network.json`
- **Public GitHub Repository (MIT)**: `https://github.com/wuge-xu/agentgrant-navigator`
- **Narrated Demo Video (< 2 min, 1080p)**: `docs/demo/agentgrant-navigator-demo.mp4` *(upload to YouTube before pasting URL on Devpost)*

## Inspiration
Builders hunting for hackathons and OSS grants waste hours applying to opportunities that silently disqualify them via student-only rules, regional residency restrictions, mainnet-balance faucet gates, or incompatible payout rails. We wanted an open, portable agentic website that audits eligibility transparently at `$0.00` publisher cost and exposes its capabilities to both human visitors and peer Agentic Web sites.

## What It Does
- **3-Agent Declarative Network (`agentgrant_navigator.network.json`)**: `grant_navigator` (front coordinator), `eligibility_auditor`, and `checklist_builder`, grounded in 5 `website_*` tools (`get_navigator_state`, `query_grants`, `explain_eligibility`, `build_checklist`, `lock_submission_packet` with user confirmation).
- **Dual-Mode Zero-Cost Execution (`$0.00`)**:
  1. **Official Cognizant Reference Runtime (`docs/runtime/`)** with optional visitor BYOK (`mock: false`) and cross-site `bridge/action-bridge.html` (`callerOrigins: ["*"]` for public read tools).
  2. **Built-In `$0.00` Deterministic Local Engine (`docs/navigator-core.js`)** so any visitor or peer script can filter 14 public opportunities, inspect exact exclusion codes (`faucet_gated`, `mainnet_gas_required`, `student_restriction`, `region_restricted`, `payout_rail_blocked`, `telecom_credit_gate`), generate checklists, and lock SHA-256 packets with zero API keys.
- **In-Browser WebCrypto Integrity**: `crypto.subtle.digest("SHA-256")` verifies canonical JSON parity between Python and JavaScript (`WEBCRYPTO SHA-256 VERIFIED`).

## How We Built It & Verification Evidence
- **Cognizant Stage 1 Conformance (`conformance/check_site.mjs`)**: `Result: PASS` across manifest, CORS, 3-agent network schema, secret hygiene (`F1`), and page runtime checks.
- **Automated Tests**: `16/16` passing (`10/10` Python `pytest` + `6/6` Node.js `node --test` WebCrypto parity).
- **Playwright Chrome (1440x900)**: `console_errors=0`, `page_errors=0` across 4 screenshots in `docs/demo/`.
- **Leak Guard**: `scripts/leak_guard.py` passed with `0 leaks`.
