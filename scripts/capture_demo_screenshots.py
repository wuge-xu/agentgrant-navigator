#!/usr/bin/env python3
"""Capture 4 Playwright Chrome 1440x900 screenshots of AgentGrant Navigator and assert 0 errors."""

from __future__ import annotations

import functools
import http.server
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DEMO_DIR = DOCS_DIR / "demo"


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def main() -> int:
    DEMO_DIR.mkdir(parents=True, exist_ok=True)
    handler = functools.partial(_QuietHandler, directory=str(DOCS_DIR))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as httpd:
        port = httpd.server_address[1]
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        base_url = f"http://127.0.0.1:{port}"

        errors: list[str] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome", headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
            page.on("pageerror", lambda err: errors.append(f"pageerror: {err}"))
            page.on(
                "console",
                lambda msg: errors.append(f"console.{msg.type}: {msg.text}") if msg.type == "error" else None,
            )

            # 1. Overview + WebCrypto SHA-256 Verified + Reference Runtime Ready
            page.goto(f"{base_url}/index.html", wait_until="networkidle", timeout=20000)
            page.wait_for_function(
                "() => document.getElementById('webcrypto-badge')?.textContent?.includes('WEBCRYPTO SHA-256 VERIFIED')",
                timeout=10000,
            )
            page.wait_for_function(
                "() => document.getElementById('assistant-status')?.textContent?.includes('BYOK runtime')",
                timeout=15000,
            )
            page.wait_for_function(
                "() => document.querySelectorAll('#eligible-list .grant-card').length >= 5",
                timeout=10000,
            )
            page.wait_for_timeout(250)
            shot1 = DEMO_DIR / "navigator_overview.png"
            page.screenshot(path=str(shot1), full_page=False)
            print(f"[ok] Saved {shot1} ({shot1.stat().st_size} bytes)")

            # 2. Deterministic 3-Agent Mode + Packet Lock + Agent JSON Entrypoint
            page.locator("button[data-preset='CN $0.00 skill=ai-agents']").click()
            page.wait_for_function(
                "() => document.querySelectorAll('#det-trace .trace-item').length === 3",
                timeout=10000,
            )
            page.locator("#btn-lock-packet").click()
            page.wait_for_function(
                "() => document.getElementById('packet-output')?.textContent?.includes('Locked PKT-')",
                timeout=10000,
            )
            page.locator("#btn-show-agent-json").click()
            page.locator("#det-heading").scroll_into_view_if_needed()
            page.wait_for_timeout(250)
            shot2 = DEMO_DIR / "deterministic_agents.png"
            page.screenshot(path=str(shot2), full_page=False)
            print(f"[ok] Saved {shot2} ({shot2.stat().st_size} bytes)")

            # 3. Exclusion Gates + Official Open Agentic Web Runtime Section
            page.locator("#btn-reset-filters").click()
            page.wait_for_function(
                "() => document.querySelectorAll('#excluded-list .grant-card').length >= 6",
                timeout=10000,
            )
            page.locator("#excluded-list").scroll_into_view_if_needed()
            page.wait_for_timeout(250)
            shot3 = DEMO_DIR / "eligibility_exclusion.png"
            page.screenshot(path=str(shot3), full_page=False)
            print(f"[ok] Saved {shot3} ({shot3.stat().st_size} bytes)")

            # 4. Proof Ledger (WebCrypto SHA-256 Re-verification + Manifest/Network Inspector)
            page.goto(f"{base_url}/proof.html", wait_until="networkidle", timeout=20000)
            page.wait_for_function(
                "() => document.getElementById('proof-badge')?.textContent?.includes('WEBCRYPTO SHA-256 VERIFIED')",
                timeout=10000,
            )
            page.wait_for_timeout(250)
            shot4 = DEMO_DIR / "proof_ledger.png"
            page.screenshot(path=str(shot4), full_page=False)
            print(f"[ok] Saved {shot4} ({shot4.stat().st_size} bytes)")

            browser.close()

        httpd.shutdown()

    if errors:
        print(f"[fail] Browser errors detected ({len(errors)}):")
        for err in errors:
            print("  " + err)
        return 1
    print("[ok] Playwright Chrome 1440x900 passed with console_errors=0, page_errors=0.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
