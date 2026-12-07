"""Registry of all 85 OWASP SPVS 2.0 Level 1 controls, merged with the
subset of controls this tool knows how to check automatically.

The full 85-row list is loaded from the bundled CSV (a copy of the Level 1
rows from the upstream 2.0/OWASP_SPVS_2.0_-en_Requirements.csv) rather than
hand-duplicated here, so metadata (name, stage, description) can't drift
from the source. Only `CHECK_REGISTRY` below is this tool's own addition:
it maps a req_id to the function that actually checks it. Any req_id with no
entry in `CHECK_REGISTRY` is, by definition, not automatable by this tool
and is reported under `not_automatable`.
"""

from __future__ import annotations

import csv
from pathlib import Path

from spvs_check.checks import (
    ci_scanners,
    org_level,
    release_controls,
    repo_security,
    secrets_handling,
    workflow_inspection,
)

DATA_CSV = Path(__file__).parent / "data" / "level1_controls.csv"


def _load_control_metadata() -> dict[str, dict]:
    """Parse the bundled Level 1 CSV into a dict keyed by req_id.

    Returns:
        req_id -> a dict of its static metadata (name, description, stage,
        sub_category, tags). No audit/check-result fields live here --
        this is purely the "what is this control" data from the CSV.
    """
    metadata: dict[str, dict] = {}
    with DATA_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            metadata[row["req_id"]] = {
                "req_id": row["req_id"],
                "req_name": row["req_name"],
                "req_description": row["req_description"],
                "stage": row["category_name"],
                "sub_category": row["sub-category_name"],
                "tags": row["tags"],
            }
    return metadata


CONTROL_METADATA: dict[str, dict] = _load_control_metadata()

# req_id -> check_fn(client, ctx) -> {"status": ..., "confidence": ..., "evidence": ...}
# Grouped by stage, matching the order the controls appear in the standard.
CHECK_REGISTRY: dict[str, callable] = {
    # Plan
    "V1.3.6": org_level.check_v1_3_6_org_mfa_required,
    "V1.3.12": org_level.check_v1_3_12_default_workflow_permissions,
    "V1.8.1": org_level.check_v1_8_1_rbac_in_version_control,
    "V1.8.2": secrets_handling.check_v1_8_2_ignore_file_coverage,
    # Develop
    "V2.5.1": repo_security.check_v2_5_1_secret_scanning_enabled,
    "V2.6.3": workflow_inspection.check_v2_6_3_dependency_pinning,
    # Integrate (CI*)
    "V3.1.6": workflow_inspection.check_v3_1_6_unsafe_interpolation,
    "V3.1.7": workflow_inspection.check_v3_1_7_lockfile_exact_install,
    "V3.4.1": secrets_handling.check_v3_4_1_secrets_manager,
    "V3.4.2": secrets_handling.check_v3_4_2_secret_visibility,
    "V3.4.3": secrets_handling.check_v3_4_3_secret_masking,
    "V3.7.1": repo_security.check_v3_7_1_code_scanning_enabled,
    "V3.7.2": ci_scanners.check_v3_7_2_sast_currency,
    "V3.7.4": repo_security.check_v3_7_4_dependency_scanning_enabled,
    "V3.7.5": ci_scanners.check_v3_7_5_sca_currency,
    "V3.7.7": repo_security.check_v3_7_7_secrets_detection_enabled,
    "V3.7.8": ci_scanners.check_v3_7_8_secrets_currency,
    "V3.7.10": ci_scanners.check_v3_7_10_iac_scanning,
    "V3.7.11": ci_scanners.check_v3_7_11_iac_currency,
    "V3.7.14": ci_scanners.check_v3_7_14_dast,
    "V3.7.17": repo_security.check_v3_7_17_branch_protection,
    "V3.7.22": ci_scanners.check_v3_7_22_lint_in_ci,
    "V3.7.23": ci_scanners.check_v3_7_23_lint_gates_merge,
    "V3.13.7": repo_security.check_v3_13_7_immutable_release_tags,
    # Release (CD*)
    "V4.5.4": release_controls.check_v4_5_4_human_approval_gate,
    "V4.9.1": release_controls.check_v4_9_1_prompt_version_control,
}


def all_req_ids() -> list[str]:
    """All 85 Level 1 req_ids, in CSV (stage/sub-category) order."""
    return list(CONTROL_METADATA.keys())


def automatable_req_ids() -> list[str]:
    """req_ids with a check function -- these are the ones `cli.py run` can actually execute."""
    return list(CHECK_REGISTRY.keys())


def not_automatable_req_ids() -> list[str]:
    """req_ids with no check function -- surfaced in reports so a human knows what's left to review by hand."""
    return [r for r in CONTROL_METADATA if r not in CHECK_REGISTRY]
