"""Build and render the shared report schema (also consumed by the skill)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from spvs_check import __version__
from spvs_check.controls import CONTROL_METADATA

SCHEMA_VERSION = "1.0"

# The canonical status vocabulary. This is the authoritative list for all
# three tools in this toolkit -- the CLI writes it, the skill reads and
# produces it, and the control explorer imports it. Anything outside this
# set is a bug, not a new category (see build_report).
VALID_STATUSES = ("pass", "fail", "needs_review", "skipped", "error")

VALID_CONFIDENCE = ("high", "medium", "low")

# How this vocabulary maps onto the two audit-tracking tools, which use
# progress-oriented wording rather than verdict-oriented wording. Defined
# here so the mapping exists in exactly one place; the explorer's importer
# and the skill's SKILL.md both cite this table rather than restating it.
#
# fail -> not_started is deliberate: a control the API says is absent has
# not been started, as far as the tracker is concerned. needs_review maps
# to in_progress because the evidence is partial, not because work is
# underway -- the tracker has no better bucket for "a human must look".
STATUS_TO_AUDIT_STATE = {
    "pass": "implemented",
    "fail": "not_started",
    "needs_review": "in_progress",
    "skipped": "not_applicable",
    "error": "not_started",
}


def _now_iso() -> str:
    """UTC timestamp in ISO 8601, used for both `generated_at` and per-result `checked_at`."""
    return datetime.now(timezone.utc).isoformat()


def build_report(target: dict, results: list[dict], not_automatable_req_ids: list[str]) -> dict:
    """Assemble the shared report dict (schema_version 1.0).

    This exact shape is also what the companion Claude Code skill reads
    when ingesting a CLI-produced report, so field names here are a de
    facto cross-tool contract -- don't rename them without checking
    ../skill/SKILL.md.

    Args:
        target: identifies what was checked, e.g. {"org": ..., "repo": ...}.
        results: one dict per automated check that actually ran, each with
            at least a "status" key (pass/fail/needs_review/skipped/error).
        not_automatable_req_ids: req_ids with no check function at all,
            listed separately so a human knows what still needs a manual
            self-assessment.

    Raises:
        ValueError: if a result carries a status outside VALID_STATUSES, or
            a req_id with no metadata row. Both are programming errors --
            previously a typo'd status silently created its own summary
            bucket, so a miscounted report looked like a correct one.
    """
    summary = {"total_checked": len(results), "pass": 0, "fail": 0, "needs_review": 0, "skipped": 0, "error": 0}
    for r in results:
        status = r.get("status")
        if status not in VALID_STATUSES:
            raise ValueError(f"{r.get('req_id')}: status {status!r} is not one of {VALID_STATUSES}")
        summary[status] += 1
    summary["not_automatable"] = len(not_automatable_req_ids)

    unknown = [req_id for req_id in not_automatable_req_ids if req_id not in CONTROL_METADATA]
    if unknown:
        raise ValueError(f"No control metadata for req_id(s): {', '.join(unknown)}")

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _now_iso(),
        "target": target,
        "tool": {"name": "spvs-cli-level1-checker", "version": __version__, "source": "cli"},
        "summary": summary,
        "results": results,
        "not_automatable": [
            {
                "req_id": req_id,
                "req_name": CONTROL_METADATA[req_id]["req_name"],
                "stage": CONTROL_METADATA[req_id]["stage"],
            }
            for req_id in not_automatable_req_ids
        ],
    }


def render_json(report: dict) -> str:
    """Pretty-printed JSON -- the machine-readable twin of render_markdown(), same data."""
    return json.dumps(report, indent=2)


def render_markdown(report: dict) -> str:
    """Human-readable Markdown rendering of the same report dict as render_json()."""
    lines = [
        "# OWASP SPVS 2.0 Level 1 Self-Assessment Report",
        "",
        f"- Target: `{report['target'].get('repo')}`",
        f"- Generated: {report['generated_at']}",
        f"- Tool: {report['tool']['name']} v{report['tool']['version']} ({report['tool']['source']})",
        "",
        "## Summary",
        "",
        "| Status | Count |",
        "|---|---|",
    ]
    for key in ("pass", "fail", "needs_review", "skipped", "error", "not_automatable"):
        lines.append(f"| {key} | {report['summary'].get(key, 0)} |")

    lines += ["", "## Automated Results", "", "| req_id | Stage | Status | Confidence | Evidence |", "|---|---|---|---|---|"]
    for r in report["results"]:
        evidence = r["evidence"].replace("|", "\\|")
        lines.append(f"| {r['req_id']} | {r['stage']} | {r['status']} | {r['confidence']} | {evidence} |")

    lines += ["", "## Not Automatable (requires manual self-assessment)", "", "| req_id | Stage | Control |", "|---|---|---|"]
    for item in report["not_automatable"]:
        lines.append(f"| {item['req_id']} | {item['stage']} | {item['req_name']} |")

    return "\n".join(lines) + "\n"
