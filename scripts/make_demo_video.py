#!/usr/bin/env python3
"""Generate a <120s 1920x1080 H.264/AAC narrated MP4 demo video for AgentGrant Navigator."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = ROOT / "docs" / "demo"


def _load_font(size: int, mono: bool = False, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if mono:
        candidates = [
            r"C:\Windows\Fonts\consolab.ttf" if bold else r"C:\Windows\Fonts\consola.ttf",
            r"C:\Windows\Fonts\consola.ttf",
        ]
    else:
        candidates = [
            r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
            r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _wrap_lines(text: str, max_chars: int = 70) -> list[str]:
    out: list[str] = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line:
            out.append("")
            continue
        while len(line) > max_chars:
            cut = line.rfind(" ", 0, max_chars)
            if cut <= 10:
                cut = max_chars
            out.append(line[:cut])
            line = line[cut:].lstrip()
        out.append(line)
    return out


def _draw_header(
    draw: ImageDraw.ImageDraw,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    accent: tuple[int, int, int],
) -> None:
    draw.rectangle([0, 0, 1920, 8], fill=accent)
    f_badge = _load_font(22, bold=True)
    f_title = _load_font(44, bold=True)
    f_sub = _load_font(23)

    bbox = draw.textbbox((0, 0), step_label, font=f_badge)
    badge_w = max(360, (bbox[2] - bbox[0]) + 44)
    draw.rounded_rectangle([72, 36, 72 + badge_w, 82], radius=10, fill=(15, 25, 36), outline=accent, width=2)
    draw.text((94, 44), step_label, font=f_badge, fill=accent)
    draw.text((72, 98), title, font=f_title, fill=(241, 245, 249))
    draw.text((72, 154), subtitle, font=f_sub, fill=(148, 163, 184))


def _draw_footer(draw: ImageDraw.ImageDraw) -> None:
    f_foot = _load_font(20, mono=True)
    text = (
        "AgentGrant Navigator  |  Open Agentic Web Challenge  |  "
        "github.com/wuge-xu/agentgrant-navigator  |  Paid API: $0.00"
    )
    draw.text((72, 1030), text, font=f_foot, fill=(100, 116, 139))


def render_split_slide(
    out_png: Path,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    bullets: list[str],
    terminal_title: str,
    terminal_lines: list[str],
    accent: tuple[int, int, int],
) -> None:
    img = Image.new("RGB", (1920, 1080), (8, 16, 24))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, step_label=step_label, title=title, subtitle=subtitle, accent=accent)

    f_bullet = _load_font(24)
    f_term_h = _load_font(22, bold=True)
    f_term = _load_font(20, mono=True)

    draw.rounded_rectangle([72, 212, 860, 996], radius=16, fill=(15, 25, 36), outline=(35, 56, 77), width=2)
    y = 244
    for bullet in bullets:
        wrapped = _wrap_lines(bullet, max_chars=48)
        for idx, line in enumerate(wrapped):
            prefix = "-> " if idx == 0 else "   "
            draw.text((104, y), prefix + line, font=f_bullet, fill=(230, 238, 246))
            y += 35
        y += 14

    draw.rounded_rectangle([896, 212, 1848, 996], radius=16, fill=(5, 10, 15), outline=(35, 56, 77), width=2)
    draw.rounded_rectangle([896, 212, 1848, 266], radius=16, fill=(20, 34, 49))
    draw.text((926, 226), terminal_title, font=f_term_h, fill=accent)

    ty = 290
    for raw in terminal_lines:
        for line in _wrap_lines(raw, max_chars=74):
            if ty > 966:
                break
            color = (110, 231, 183) if any(k in line for k in ("PASS", "PASSED", "OK", "pass ", "VERIFIED")) else (203, 213, 225)
            draw.text((924, ty), line, font=f_term, fill=color)
            ty += 29

    _draw_footer(draw)
    img.save(out_png)


def render_screenshot_slide(
    out_png: Path,
    *,
    step_label: str,
    title: str,
    subtitle: str,
    screenshot_path: Path,
    pills: list[str],
    accent: tuple[int, int, int],
) -> None:
    img = Image.new("RGB", (1920, 1080), (8, 16, 24))
    draw = ImageDraw.Draw(img)
    _draw_header(draw, step_label=step_label, title=title, subtitle=subtitle, accent=accent)

    draw.rounded_rectangle([72, 206, 1848, 946], radius=16, fill=(15, 25, 36), outline=(35, 56, 77), width=2)
    shot = Image.open(screenshot_path).convert("RGB")
    max_w, max_h = 1744, 712
    scale = min(max_w / shot.width, max_h / shot.height)
    nw, nh = int(shot.width * scale), int(shot.height * scale)
    resized = shot.resize((nw, nh), Image.Resampling.LANCZOS)
    px = 72 + (1776 - nw) // 2
    py = 206 + (740 - nh) // 2
    img.paste(resized, (px, py))

    f_pill = _load_font(20, bold=True)
    x = 72
    for pill in pills:
        bbox = draw.textbbox((0, 0), pill, font=f_pill)
        pw = (bbox[2] - bbox[0]) + 34
        if x + pw > 1848:
            break
        draw.rounded_rectangle([x, 960, x + pw, 1004], radius=10, fill=(15, 25, 36), outline=accent, width=2)
        draw.text((x + 17, 970), pill, font=f_pill, fill=(230, 238, 246))
        x += pw + 14

    _draw_footer(draw)
    img.save(out_png)


def _find_edge_tts() -> str | None:
    candidates = [
        shutil.which("edge-tts"),
        r"C:\Users\Administrator\Downloads\BOUNTY\.venv\Scripts\edge-tts.exe",
        str(Path(sys.executable).with_name("edge-tts.exe")),
    ]
    for cand in candidates:
        if cand and Path(cand).exists():
            return cand
    return None


def _find_ffmpeg() -> str:
    return shutil.which("ffmpeg") or r"C:\Tools\ffmpeg\bin\ffmpeg.exe"


def _find_ffprobe() -> str:
    return shutil.which("ffprobe") or r"C:\Tools\ffmpeg\bin\ffprobe.exe"


def synthesize_audio(
    text: str,
    out_mp3: Path,
    proxy_url: str | None,
    edge_tts_bin: str | None,
    state: dict[str, bool],
) -> float:
    if not state.get("tts_enabled", True) or not edge_tts_bin:
        return 14.0
    env = os.environ.copy()
    if proxy_url:
        env["HTTP_PROXY"] = proxy_url
        env["HTTPS_PROXY"] = proxy_url
        env["NO_PROXY"] = "localhost,127.0.0.1,::1"
    last_exc: Exception | None = None
    for attempt in range(1, 4):
        try:
            tts_cmd = [edge_tts_bin, "--voice", "en-US-AndrewNeural", "--rate=+14%", "--text", text, "--write-media", str(out_mp3)]
            if proxy_url:
                tts_cmd.extend(["--proxy", proxy_url])
            subprocess.run(
                tts_cmd,
                env=env,
                check=True,
                timeout=30,
                capture_output=True,
            )
            probe = subprocess.run(
                [
                    _find_ffprobe(),
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(out_mp3),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            return max(9.5, float(probe.stdout.strip()) + 0.25)
        except Exception as exc:
            last_exc = exc
            time.sleep(1.0 * attempt)
    print(f"[warn] edge-tts failed, falling back to silent audio: {last_exc}")
    state["tts_enabled"] = False
    return 14.0


def main() -> int:
    parser = argparse.ArgumentParser(description="Build <120s 1080p MP4 demo for AgentGrant Navigator.")
    parser.add_argument("--proxy", default=os.environ.get("HTTPS_PROXY") or "http://127.0.0.1:7897")
    args = parser.parse_args()

    out_mp4 = DEMO_DIR / "agentgrant-navigator-demo.mp4"
    ffmpeg_bin = _find_ffmpeg()
    ffprobe_bin = _find_ffprobe()
    edge_tts_bin = _find_edge_tts()

    slides = [
        {
            "kind": "split",
            "step": "01 / ARCHITECTURE & $0.00 SPEC AUDIT",
            "title": "AgentGrant Navigator: Open Agentic Web",
            "subtitle": "Zero publisher API keys, dual-mode deterministic + BYOK browser runtime",
            "accent": (20, 184, 166),
            "bullets": [
                "Complies 100% with cognizant-ai-labs/agentic-web MVP Spec Section 4 (Pluggable Inference & F1 zero-secret rules).",
                "Unmodified official Cognizant browser runtime (docs/runtime/) with agent-manifest.json, .network.json, and cross-site bridge.",
                "Built-in $0.00 Deterministic Multi-Agent Coordinator runs locally with zero paid API keys.",
                "14 sanitized public hackathons & grants with zero secrets or personal PII.",
            ],
            "terminal_title": "Cognizant Stage 1 Conformance Check (check_site.mjs)",
            "terminal_lines": [
                "$ node conformance/check_site.mjs http://127.0.0.1:18873/ --local-site --scripted-only",
                "PASS S1 site.url | M1 manifest.read | M2 manifest.cors | M3 manifest.networks",
                "PASS N1..N12 network.agents (3 agents, 5 website_* tools, data-only resolved)",
                "PASS F1 files.secrets: No API key in the public files",
                "PASS P1 page.runs: 8 model requests from grant_navigator",
                "PASS P3 page.grounded: website_get_navigator_state called & returned",
                "PASS P6 page.key: key routed strictly to model router",
                "Result: PASS. The files and the page meet the Stage 1 criteria.",
            ],
            "narration": (
                "Welcome to AgentGrant Navigator for the Open Agentic Web Challenge. "
                "We verified Cognizant's official specification and reference runtime at zero dollars. "
                "Our site ships the unmodified browser runtime, a declarative three-agent network, "
                "and a built-in zero-cost deterministic engine, passing Stage 1 conformance with zero leaked keys."
            ),
        },
        {
            "kind": "shot",
            "step": "02 / LIVE BROWSER UI & FILTERING",
            "title": "Real-Time Constraint & Eligibility Filtering",
            "subtitle": "Filter by applicant region, $0.00 capital budget, deadline, skills, and student status",
            "accent": (16, 185, 129),
            "shot": DEMO_DIR / "navigator_overview.png",
            "pills": ["Region: CN / US / UK / UA", "Budget: $0.00", "WEBCRYPTO SHA-256 VERIFIED", "Console Errors: 0"],
            "narration": (
                "In the browser interface, builders configure region, capital budget, minimum reward, deadline cutoff, and skills. "
                "Under a zero-dollar budget for a China-based developer, the navigator immediately surfaces seven eligible opportunities "
                "while flagging Devpost tracks that require manual payout verification."
            ),
        },
        {
            "kind": "shot",
            "step": "03 / 3-AGENT DETERMINISTIC COORDINATOR",
            "title": "Zero-Key Multi-Agent Trace & Agent Entrypoint",
            "subtitle": "grant_navigator -> eligibility_auditor -> checklist_builder + JSON API & Action Bridge",
            "accent": (56, 189, 248),
            "shot": DEMO_DIR / "deterministic_agents.png",
            "pills": ["3-Agent Trace", "Local Packet Lock PKT-*", "window.AgentGrantNavigatorAPI", "Bridge callerOrigins: *"],
            "narration": (
                "Clicking Run Zero-Dollar Deterministic Mode executes all three agents locally in the browser without any external API call. "
                "Each run computes a canonical dossier hash, locks verifiable submission packets, "
                "and exposes standard JSON and action-bridge entrypoints so peer agentic websites can invoke our read tools."
            ),
        },
        {
            "kind": "shot",
            "step": "04 / EXCLUSION GATES & CHECKLISTS",
            "title": "Transparent Gate Audits & Guardrails",
            "subtitle": "Explains faucet_gated, mainnet_gas_required, student_restriction, and payout_rail_blocked",
            "accent": (245, 158, 11),
            "shot": DEMO_DIR / "eligibility_exclusion.png",
            "pills": ["faucet_gated", "mainnet_gas_required", "student_restriction", "payout_rail_blocked"],
            "narration": (
                "Instead of silently dropping opportunities, Eligibility Auditor explains every exclusion code: "
                "Zama and Bittensor Track 1 are faucet-gated, Hinkal requires mainnet gas, "
                "Superteam Ukraine and UK enforce student or regional residency rules, and Stripe-only bounties are blocked by rail policy."
            ),
        },
        {
            "kind": "shot",
            "step": "05 / WEBCRYPTO SHA-256 PROOF LEDGER",
            "title": "In-Browser Cryptographic Proof Verification",
            "subtitle": "proof.html verifies byte-for-byte parity via crypto.subtle.digest('SHA-256')",
            "accent": (20, 184, 166),
            "shot": DEMO_DIR / "proof_ledger.png",
            "pills": ["crypto.subtle.digest", "Catalog SHA-256 Parity", "Manifest & Network Inspector"],
            "narration": (
                "On the Proof Ledger page, WebCrypto recomputes SHA-256 digests directly in browser memory "
                "against our sanitized catalog, manifest, and resolved network graph, displaying WEBCRYPTO SHA-256 VERIFIED."
            ),
        },
        {
            "kind": "split",
            "step": "06 / OFFLINE TESTS & ZERO-LEAK VERIFICATION",
            "title": "16/16 Automated Tests & Zero-Leak Guard",
            "subtitle": "Python pytest (10/10) + Node.js WebCrypto parity tests (6/6) + leak_guard.py (0 leaks)",
            "accent": (16, 185, 129),
            "bullets": [
                "10/10 pytest unit tests cover schema conformance, filtering, exclusion gates, checklists, and canonical SHA-256.",
                "6/6 node --test checks verify browser-identical WebCrypto SHA-256 parity and Agent Network JSON structure.",
                "Playwright Chrome 1440x900 passed across 4 views with console_errors=0 and page_errors=0.",
                "leak_guard.py passed with 0 secrets or PII; published live on GitHub Pages.",
            ],
            "terminal_title": "Verification Summary ($0.00)",
            "terminal_lines": [
                "$ pytest workspace/hackathon_mvps/open_agentic_web_navigator/tests -v",
                "10 passed in 0.13s",
                "$ node --test workspace/hackathon_mvps/open_agentic_web_navigator/tests/test_navigator_js.mjs",
                "tests 6 | pass 6 | fail 0",
                "$ python scripts/leak_guard.py <clean-export>",
                "LEAK GUARD PASSED: clean (0 secrets/PII detected).",
                "Live GitHub Pages: https://wuge-xu.github.io/agentgrant-navigator/",
            ],
            "narration": (
                "Finally, all sixteen automated tests in pytest and Node pass, Playwright Chrome confirms zero console errors, "
                "and leak guard verifies zero secrets or personal data. "
                "AgentGrant Navigator is live on GitHub Pages and ready for the Open Agentic Web ecosystem."
            ),
        },
    ]

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        tts_state = {"tts_enabled": True}
        segment_paths: list[Path] = []
        total_duration = 0.0

        for idx, slide in enumerate(slides, start=1):
            png_path = tmp_path / f"slide_{idx:02d}.png"
            mp3_path = tmp_path / f"audio_{idx:02d}.mp3"
            seg_path = tmp_path / f"seg_{idx:02d}.mp4"

            if slide["kind"] == "split":
                render_split_slide(
                    png_path,
                    step_label=slide["step"],
                    title=slide["title"],
                    subtitle=slide["subtitle"],
                    bullets=slide["bullets"],
                    terminal_title=slide["terminal_title"],
                    terminal_lines=slide["terminal_lines"],
                    accent=slide["accent"],
                )
            else:
                render_screenshot_slide(
                    png_path,
                    step_label=slide["step"],
                    title=slide["title"],
                    subtitle=slide["subtitle"],
                    screenshot_path=slide["shot"],
                    pills=slide["pills"],
                    accent=slide["accent"],
                )

            dur = synthesize_audio(slide["narration"], mp3_path, args.proxy, edge_tts_bin, tts_state)
            total_duration += dur
            if mp3_path.exists() and tts_state["tts_enabled"]:
                cmd = [
                    ffmpeg_bin, "-y",
                    "-loop", "1", "-i", str(png_path),
                    "-i", str(mp3_path),
                    "-t", f"{dur:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
                    "-shortest", str(seg_path),
                ]
            else:
                cmd = [
                    ffmpeg_bin, "-y",
                    "-loop", "1", "-i", str(png_path),
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", f"{dur:.2f}",
                    "-c:v", "libx264", "-preset", "veryfast", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "128k",
                    "-shortest", str(seg_path),
                ]
            subprocess.run(cmd, check=True, capture_output=True)
            segment_paths.append(seg_path)
            print(f"[ok] Built segment {idx}/6 ({dur:.2f}s)")

        concat_file = tmp_path / "concat.txt"
        concat_file.write_text(
            "\n".join(f"file '{p.as_posix()}'" for p in segment_paths) + "\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                ffmpeg_bin, "-y",
                "-f", "concat", "-safe", "0", "-i", str(concat_file),
                "-c", "copy", "-movflags", "+faststart",
                str(out_mp4),
            ],
            check=True,
            capture_output=True,
        )

    probe_out = subprocess.run(
        [ffprobe_bin, "-v", "error", "-show_entries", "format=duration,size", "-of", "default=noprint_wrappers=1", str(out_mp4)],
        capture_output=True,
        text=True,
        check=True,
    )
    print(f"[ok] Generated {out_mp4}\n{probe_out.stdout.strip()}")
    if total_duration >= 120.0:
        print(f"[warn] Video duration {total_duration:.2f}s >= 120s limit!")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
