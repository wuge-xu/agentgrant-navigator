"""AgentGrant Navigator — Zero-cost Open Agentic Web hackathon & grant navigator."""

from .catalog import CATALOG_METADATA, GRANTS_CATALOG, canonical_json, sha256_hex
from .engine import (
    DEFAULT_PROFILE,
    build_submission_checklist,
    explain_eligibility,
    query_grants,
    run_deterministic_coordinator,
)
from .schema_validator import validate_site_bundle

__all__ = [
    "CATALOG_METADATA",
    "DEFAULT_PROFILE",
    "GRANTS_CATALOG",
    "build_submission_checklist",
    "canonical_json",
    "explain_eligibility",
    "query_grants",
    "run_deterministic_coordinator",
    "sha256_hex",
    "validate_site_bundle",
]
