#!/usr/bin/env python3
"""Export sanitized public catalog JSON + canonical SHA-256 into docs/data/grants.json."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from agentgrant_navigator.catalog import CATALOG_METADATA, GRANTS_CATALOG, sha256_hex


def main() -> int:
    out_path = ROOT / "docs" / "data" / "grants.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    core = {
        "metadata": CATALOG_METADATA,
        "grants": GRANTS_CATALOG,
    }
    digest = sha256_hex(core)
    payload = {
        **core,
        "canonical_sha256": digest,
    }
    out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"[ok] Wrote {out_path} ({len(GRANTS_CATALOG)} grants, sha256={digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
