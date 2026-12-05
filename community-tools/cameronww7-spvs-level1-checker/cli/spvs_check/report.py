"""Build and render the shared report schema (also consumed by the skill)."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from spvs_check import __version__
from spvs_check.controls import CONTROL_METADATA

SCHEMA_VERSION = "1.0"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def build_report(target: dict, results: list[dict], not_automatable_req_ids: list[str]) -> dict:
    summary = {"total_checked": len(results), "pass": 0, "fail": 0, "needs_review": 0, "skipped": 0, "error": 0}
    for r in results:
        summary[r["status"]] = summary.get(r["status"], 0) + 1
    summary["not_automatable"] = len(not_automatable_req_ids)

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at": _now_iso(),
        "target": target,
        "tool": {"name": "spvs-level1-checker", "version": __version__, "source": "cli"},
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
    return json.dumps(report, indent=2)


def render_markdown(report: dict) -> str:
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
