"""Render a spvs-check report into GitHub Actions' job summary and annotations.

Run by action.yml's "Summarize results" step:

    python render_summary.py ./spvs-report/report.json

Writes three things, all of which are free in permission terms:

- The report's Markdown to ``$GITHUB_STEP_SUMMARY``, so results render in
  the run's own UI instead of only inside a downloadable artifact.
- One ``::warning::`` workflow command per non-passing control, so findings
  surface in the run log without failing the job. This is the "warn first"
  half of the tool's posture -- blocking is opt-in via ``fail-on``, handled
  by the CLI's exit code, not here.
- Count outputs to ``$GITHUB_OUTPUT`` for the caller to consume.

Deliberately *not* used: SARIF upload (needs ``security-events: write``)
and PR comments (need ``pull-requests: write``). Neither permission is
worth granting a reporting step; see github-action/README.md.

Standard library only -- this runs before/independently of the CLI's own
dependencies being importable, and has no reason to need more.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Only these statuses are treated as "nothing to say about it". Everything
# else in the report gets an annotation, including "error" -- a check that
# blew up is a finding about the run, not a silent non-event.
QUIET_STATUSES = {"pass"}

# How a status is phrased in its annotation. needs_review/skipped are not
# failures; wording them as such is what trains people to ignore the output.
STATUS_PREFIX = {
    "fail": "Does not meet",
    "needs_review": "Needs human review",
    "skipped": "Could not be checked",
    "error": "Check errored",
}


def _append(path_env_var: str, text: str) -> None:
    """Append to one of the Actions file-command paths, if it is set.

    Both $GITHUB_STEP_SUMMARY and $GITHUB_OUTPUT are absent when this runs
    outside Actions (e.g. a local test), in which case there is nothing to
    append to and skipping is the correct behavior, not an error.
    """
    target = os.environ.get(path_env_var)
    if not target:
        return
    with open(target, "a", encoding="utf-8") as handle:
        handle.write(text)


def _emit_annotations(results: list[dict]) -> None:
    """Print one ::warning:: workflow command per non-passing control."""
    for result in results:
        status = result.get("status", "error")
        if status in QUIET_STATUSES:
            continue
        prefix = STATUS_PREFIX.get(status, status)
        # Newlines would terminate the workflow command early, so evidence
        # is flattened. The title/message split is what GitHub renders as
        # the annotation heading vs. its body.
        evidence = " ".join(str(result.get("evidence", "")).split())
        title = f"SPVS {result.get('req_id', '?')}: {result.get('req_name', '')}"
        print(f"::warning title={title}::{prefix} -- {evidence}")


def _write_outputs(summary: dict) -> None:
    """Expose the summary counts as step outputs for the calling workflow."""
    for output_name, summary_key in (
        ("pass-count", "pass"),
        ("fail-count", "fail"),
        ("needs-review-count", "needs_review"),
        ("not-automatable-count", "not_automatable"),
    ):
        _append("GITHUB_OUTPUT", f"{output_name}={summary.get(summary_key, 0)}\n")


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: render_summary.py <path-to-report.json>", file=sys.stderr)
        return 2

    report_path = Path(argv[1])
    if not report_path.is_file():
        # The check step may have exited before writing anything. Say so in
        # the summary and return 0: this step reports, it does not gate.
        _append("GITHUB_STEP_SUMMARY", "## OWASP SPVS Level 1 Check\n\nNo report was produced.\n")
        print("::warning title=SPVS::spvs-check produced no report.json to summarize.")
        return 0

    report = json.loads(report_path.read_text(encoding="utf-8"))
    summary = report.get("summary", {})

    markdown_path = report_path.with_name("report.md")
    if markdown_path.is_file():
        _append("GITHUB_STEP_SUMMARY", markdown_path.read_text(encoding="utf-8"))
    else:
        # --format json was used, so render just enough to be useful here.
        lines = ["## OWASP SPVS Level 1 Check", "", "| Status | Count |", "|---|---|"]
        lines += [f"| {key} | {value} |" for key, value in summary.items()]
        _append("GITHUB_STEP_SUMMARY", "\n".join(lines) + "\n")

    _emit_annotations(report.get("results", []))
    _write_outputs(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
