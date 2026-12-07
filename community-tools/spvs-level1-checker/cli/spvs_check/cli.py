"""Entry point: `python -m spvs_check <command>` or the `spvs-check` console script.

Posture note: this tool warns, it does not block. `--fail-on` defaults to
`never`, so a run always exits 0 and the report is the output. Gating is an
explicit opt-in (`--fail-on fail`) for teams that have triaged their
findings and want SPVS results to stop a build.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from spvs_check.controls import CHECK_REGISTRY, CONTROL_METADATA
from spvs_check.github_client import GitHubAPIError, GitHubClient
from spvs_check.report import build_report, render_json, render_markdown

STAGE_ALIASES = {
    "plan": "Plan",
    "develop": "Develop",
    "integrate": "Integrate (CI*)",
    "release": "Release (CD*)",
    "operate": "Operate",
}


class UsageError(Exception):
    """A bad invocation. Reported as a one-line error and exit code 2, never a traceback."""


def _resolve_token(cli_token: str | None) -> str | None:
    """--token wins, then GITHUB_TOKEN, then GH_TOKEN (matches the `gh` CLI's own convention).

    Whatever is returned here only ever gets held in memory and used as an
    Authorization header value (see github_client.py) -- never logged,
    printed, or written to a report file.
    """
    return cli_token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


def _split_csv_arg(value: str | None) -> list[str] | None:
    """Split a comma-separated CLI argument, tolerating spaces around commas.

    Without the strip, `--controls "V1.3.6, V2.5.1"` silently dropped the
    second id: " V2.5.1" matched nothing and was quietly reclassified as a
    control this tool can't automate.
    """
    if not value:
        return None
    parts = [part.strip() for part in value.split(",")]
    return [part for part in parts if part] or None


def _parse_stages(raw: str | None) -> list[str] | None:
    """Validate --stage against STAGE_ALIASES, case-insensitively."""
    stages = _split_csv_arg(raw)
    if not stages:
        return None
    normalized, unknown = [], []
    for stage in stages:
        key = stage.lower()
        if key in STAGE_ALIASES:
            normalized.append(key)
        else:
            unknown.append(stage)
    if unknown:
        raise UsageError(
            f"unknown stage(s): {', '.join(unknown)}. Valid stages: {', '.join(sorted(STAGE_ALIASES))}"
        )
    return normalized


def _parse_controls(raw: str | None) -> list[str] | None:
    """Validate --controls against the bundled Level 1 control list.

    An unknown req_id used to flow straight through to build_report, which
    looked it up in CONTROL_METADATA and raised an unhandled KeyError.
    """
    controls = _split_csv_arg(raw)
    if not controls:
        return None
    unknown = [req_id for req_id in controls if req_id not in CONTROL_METADATA]
    if unknown:
        raise UsageError(
            f"unknown control id(s): {', '.join(unknown)}. "
            "Run `spvs-check list-controls` to see the valid Level 1 req_ids."
        )
    return controls


def _select_req_ids(stages: list[str] | None, controls: list[str] | None) -> list[str]:
    """Resolve --stage/--controls into a concrete req_id list.

    --controls (explicit req_ids) always wins over --stage if both are
    given; with neither, every Level 1 control is in scope (automatable
    ones get checked, the rest land in the report's `not_automatable` list).
    """
    if controls:
        return controls
    if stages:
        wanted_stage_names = {STAGE_ALIASES[s] for s in stages}
        return [r for r, meta in CONTROL_METADATA.items() if meta["stage"] in wanted_stage_names]
    return list(CONTROL_METADATA.keys())


# Matches a GitHub login in the places checks embed them in evidence
# strings: a parenthesised comma-separated list, as produced by the V1.8.1
# RBAC check. Logins are the only identifying data any check emits.
_LOGIN_LIST_RE = re.compile(r"\(([A-Za-z0-9][A-Za-z0-9-]*(?:, [A-Za-z0-9][A-Za-z0-9-]*)*)\)")


def _redact_identities(evidence: str) -> str:
    """Replace a parenthesised list of logins in evidence with a count.

    Reports are routinely uploaded as CI artifacts, which are readable by
    anyone with repo read access. The counts are what the control is
    actually about; the names are incidental.
    """

    def _replace(match: re.Match) -> str:
        count = len(match.group(1).split(", "))
        return f"({count} account(s), names redacted)"

    return _LOGIN_LIST_RE.sub(_replace, evidence)


def cmd_list_controls(args: argparse.Namespace) -> int:
    """Print every Level 1 control and whether this CLI automates it -- a quick reference, no API calls.

    `--format json` exists so the other tools in this toolkit (and the
    docs) can derive the automated/manual split programmatically instead of
    hardcoding a count that goes stale every time a check is added.
    """
    if args.format == "json":
        payload = {
            "total": len(CONTROL_METADATA),
            "automated": sorted(CHECK_REGISTRY),
            "not_automatable": [r for r in CONTROL_METADATA if r not in CHECK_REGISTRY],
            "controls": [
                {**meta, "automated": req_id in CHECK_REGISTRY} for req_id, meta in CONTROL_METADATA.items()
            ],
        }
        print(json.dumps(payload, indent=2))
        return 0

    print(f"{'req_id':<10} {'stage':<18} {'automated':<12} name")
    for req_id, meta in CONTROL_METADATA.items():
        automated = "yes" if req_id in CHECK_REGISTRY else "no"
        print(f"{req_id:<10} {meta['stage']:<18} {automated:<12} {meta['req_name']}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Run the selected checks against one repo and write a JSON/Markdown report.

    Only fetches a GitHub token / makes any API call at all if at least one
    selected req_id actually has a check function -- `--stage operate`
    (zero automatable Level 1 controls there) runs with no token and no
    network access, for example.
    """
    if "/" not in args.repo:
        raise UsageError("--repo must be OWNER/REPO")

    owner, repo = args.repo.split("/", 1)
    stages = _parse_stages(args.stage)
    controls = _parse_controls(args.controls)
    req_ids = _select_req_ids(stages, controls)

    checked_ids = [r for r in req_ids if r in CHECK_REGISTRY]
    not_automatable_ids = [r for r in req_ids if r not in CHECK_REGISTRY]

    results: list[dict] = []
    default_branch = None
    if checked_ids:
        token = _resolve_token(args.token)
        if not token:
            raise UsageError(
                "no GitHub token found (--token, GITHUB_TOKEN, or GH_TOKEN) "
                f"but {len(checked_ids)} selected control(s) require API access"
            )

        client = GitHubClient(token, api_base_url=args.api_base_url, timeout=args.timeout)
        status, body = client.get(f"/repos/{owner}/{repo}")
        if status == 200 and body:
            default_branch = body.get("default_branch")

        ctx = {
            "owner": owner,
            "repo": repo,
            "org": args.org,
            "default_branch": default_branch,
            "prompt_path": args.prompt_path,
        }

        for req_id in checked_ids:
            meta = CONTROL_METADATA[req_id]
            try:
                outcome = CHECK_REGISTRY[req_id](client, ctx)
            except GitHubAPIError as exc:
                outcome = {"status": "error", "confidence": "high", "evidence": str(exc)}
            except Exception as exc:  # noqa: BLE001 - deliberately broad: one buggy/unreachable
                # check (e.g. an unexpected API response shape) must not abort the whole run --
                # it becomes a single "error" result so the rest of the checks still execute
                # and the report still gets written.
                outcome = {"status": "error", "confidence": "high", "evidence": f"Check raised {exc!r}."}

            if args.redact_identities:
                outcome["evidence"] = _redact_identities(outcome.get("evidence", ""))

            results.append(
                {
                    "req_id": req_id,
                    "req_name": meta["req_name"],
                    "stage": meta["stage"],
                    "sub_category": meta["sub_category"],
                    "checked_at": datetime.now(timezone.utc).isoformat(),
                    **outcome,
                }
            )

    target = {"org": args.org, "repo": f"{owner}/{repo}", "default_branch": default_branch}
    report = build_report(target, results, not_automatable_ids)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    # encoding is explicit: control descriptions contain non-ASCII text, and
    # write_text() otherwise follows the platform's default locale.
    if args.format in ("json", "both"):
        (output_dir / "report.json").write_text(render_json(report), encoding="utf-8")
        print(f"Wrote {output_dir / 'report.json'}")
    if args.format in ("markdown", "both"):
        (output_dir / "report.md").write_text(render_markdown(report), encoding="utf-8")
        print(f"Wrote {output_dir / 'report.md'}")

    # --fail-on controls the process exit code only (CI gating); the report is written either
    # way. The default is "never" -- warn, don't block. "fail" is the strict CI gate (hard
    # control failures only); "any-not-pass" also catches needs_review/skipped/error.
    if args.fail_on == "fail":
        return 1 if report["summary"]["fail"] > 0 else 0
    if args.fail_on == "any-not-pass":
        non_pass = sum(v for k, v in report["summary"].items() if k not in ("total_checked", "pass", "not_automatable"))
        return 1 if non_pass > 0 else 0
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="spvs-check")
    sub = parser.add_subparsers(dest="command", required=True)

    run_parser = sub.add_parser("run", help="Run Level 1 checks against a GitHub repo")
    run_parser.add_argument("--repo", required=True, help="OWNER/REPO to check")
    run_parser.add_argument("--org", default=None, help="GitHub org, required for org-level checks")
    run_parser.add_argument("--token", default=None, help="GitHub token (else GITHUB_TOKEN/GH_TOKEN env var)")
    run_parser.add_argument("--stage", default=None, help="Comma-separated: plan,develop,integrate,release,operate")
    run_parser.add_argument("--controls", default=None, help="Comma-separated req_ids, overrides --stage")
    run_parser.add_argument("--format", choices=["json", "markdown", "both"], default="both")
    run_parser.add_argument("--output-dir", default="./spvs-report")
    run_parser.add_argument(
        "--fail-on",
        choices=["fail", "any-not-pass", "never"],
        default="never",
        help="Exit non-zero on findings. Default 'never': this tool warns rather than blocks.",
    )
    run_parser.add_argument("--api-base-url", default="https://api.github.com", help="For GitHub Enterprise Server")
    run_parser.add_argument("--prompt-path", default=None, help="Repo path to a committed system prompt file, for V4.9.1")
    run_parser.add_argument(
        "--redact-identities",
        action="store_true",
        help="Replace collaborator logins in evidence with counts (for reports published as CI artifacts)",
    )
    run_parser.add_argument(
        "--timeout", type=float, default=30.0, help="Per-request timeout in seconds (default: 30)"
    )
    run_parser.set_defaults(func=cmd_run)

    list_parser = sub.add_parser("list-controls", help="List all Level 1 controls and which are automated")
    list_parser.add_argument("--format", choices=["text", "json"], default="text")
    list_parser.set_defaults(func=cmd_list_controls)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except UsageError as exc:
        # A bad invocation is the user's problem to fix, not a crash to
        # debug -- print one line, not a traceback.
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
