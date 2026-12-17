"""CLI entrypoint for AgentGrant Navigator."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .engine import build_submission_checklist, query_grants, run_deterministic_coordinator
from .schema_validator import validate_site_bundle


def main() -> int:
    parser = argparse.ArgumentParser(description="AgentGrant Navigator CLI ($0.00 deterministic engine)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    q = sub.add_parser("query", help="Filter grants deterministically")
    q.add_argument("--region", default="CN")
    q.add_argument("--budget", type=float, default=0.0)
    q.add_argument("--min-reward", type=float, default=0.0)
    q.add_argument("--skills", default="")
    q.add_argument("--student", action="store_true")

    c = sub.add_parser("checklist", help="Build submission checklist for a grant ID")
    c.add_argument("grant_id")

    d = sub.add_parser("demo", help="Run full 3-agent deterministic coordinator")
    d.add_argument("--region", default="CN")
    d.add_argument("--budget", type=float, default=0.0)

    v = sub.add_parser("validate", help="Validate docs/ Cognizant Agentic Web bundle")
    v.add_argument("--docs", default=str(Path(__file__).resolve().parents[2] / "docs"))

    args = parser.parse_args()
    if args.cmd == "query":
        res = query_grants(
            applicant_region=args.region,
            max_budget_usd=args.budget,
            min_reward_usd=args.min_reward,
            skills=args.skills,
            is_student=args.student,
        )
    elif args.cmd == "checklist":
        res = build_submission_checklist(args.grant_id)
    elif args.cmd == "demo":
        res = run_deterministic_coordinator({"applicant_region": args.region, "max_budget_usd": args.budget})
    else:
        res = validate_site_bundle(Path(args.docs))

    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
