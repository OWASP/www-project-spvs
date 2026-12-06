"""Entry point: `python -m spvs_check <command>` or the `spvs-check` console script."""

from __future__ import annotations

import argparse
import os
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


def _resolve_token(cli_token: str | None) -> str | None:
    """--token wins, then GITHUB_TOKEN, then GH_TOKEN (matches the `gh` CLI's own convention).

    Whatever is returned here only ever gets held in memory and used as an
    Authorization header value (see github_client.py) -- never logged,
    printed, or written to a report file.
    """
    return cli_token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")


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


def cmd_list_controls(_args: argparse.Namespace) -> int:
    """Print every Level 1 control and whether this CLI automates it -- a quick reference, no API calls."""
    print(f"{'req_id':<10} {'stage':<18} {'implemented':<12} name")
    for req_id, meta in CONTROL_METADATA.items():
        implemented = "yes" if req_id in CHECK_REGISTRY else "no"
        print(f"{req_id:<10} {meta['stage']:<18} {implemented:<12} {meta['req_name']}")
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    """Run the selected checks against one repo and write a JSON/Markdown report.

    Only fetches a GitHub token / makes any API call at all if at least one
    selected req_id actually has a check function -- `--stage operate`
    (zero automatable Level 1 controls there) runs with no token and no
    network access, for example.
    """
    token = _resolve_token(args.token)
    if "/" not in args.repo:
        print("error: --repo must be OWNER/REPO", file=sys.stderr)
        return 2

    owner, repo = args.repo.split("/", 1)
    stages = args.stage.split(",") if args.stage else None
    controls = args.controls.split(",") if args.controls else None
    req_ids = _select_req_ids(stages, controls)

    checked_ids = [r for r in req_ids if r in CHECK_REGISTRY]
    not_automatable_ids = [r for r in req_ids if r not in CHECK_REGISTRY]

    results: list[dict] = []
    if checked_ids:
        if not token:
            print(
                "error: no GitHub token found (--token, GITHUB_TOKEN, or GH_TOKEN) "
                f"but {len(checked_ids)} selected control(s) require API access",
                file=sys.stderr,
            )
            return 2

        client = GitHubClient(token, api_base_url=args.api_base_url)
        default_branch = None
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

    target = {"org": args.org, "repo": f"{owner}/{repo}", "default_branch": ctx.get("default_branch") if checked_ids else None}
    report = build_report(target, results, not_automatable_ids)

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if args.format in ("json", "both"):
        (output_dir / "report.json").write_text(render_json(report))
        print(f"Wrote {output_dir / 'report.json'}")
    if args.format in ("markdown", "both"):
        (output_dir / "report.md").write_text(render_markdown(report))
        print(f"Wrote {output_dir / 'report.md'}")

    # --fail-on controls the process exit code only (CI gating); the report is written either
    # way. "fail" is the strict CI gate (hard control failures only); "any-not-pass" also
    # catches needs_review/skipped/error, useful for a stricter local check.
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
    run_parser.add_argument("--fail-on", choices=["fail", "any-not-pass", "never"], default="never")
    run_parser.add_argument("--api-base-url", default="https://api.github.com", help="For GitHub Enterprise Server")
    run_parser.add_argument("--prompt-path", default=None, help="Repo path to a committed system prompt file, for V4.9.1")
    run_parser.set_defaults(func=cmd_run)

    list_parser = sub.add_parser("list-controls", help="List all 85 Level 1 controls and which are implemented")
    list_parser.set_defaults(func=cmd_list_controls)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
