#!/usr/bin/env python3
"""Render scanner output into one markdown issue body per scanned scope.

The weekly security scan writes one SARIF file per tool per scope into a
directory, named `<tool>__<scope>.sarif` -- for example
`opengrep__spvs-xlsx-audit-workbook.sarif`. A scope is normally a folder under
`toolkit/`; repository-wide scanners use the scope `repository`. `pip-audit`
has no SARIF output, so it contributes `pip-audit__<scope>.json` instead.

This script collapses all of that into `<scope>.md` bodies that the triage job
posts as GitHub issues, plus an `index.json` recording how many findings each
scope has so the job knows whether to open, update or close.

Run:
    python3 .github/scripts/sarif_to_issue.py \\
        --input-dir sarif --output-dir bodies \\
        --strip-prefix "$GITHUB_WORKSPACE" \\
        --expect opengrep,osv-scanner

Severity is not read the same way from every tool, which is the main reason
this is a script rather than a `jq` one-liner. All three of these are real,
observed against the pinned tools:

- OSV-Scanner sets `result.level` to `warning` for everything and carries the
  real severity as a numeric CVSS score in the rule's `security-severity`
  property.
- GitLab's `sast-rules`, run through OpenGrep, put a *word* in that same
  property -- `"CRITICAL"`, `"High"`, `"Medium"` -- with inconsistent casing,
  and set `defaultConfiguration.level` separately and often disagreeing with
  it (a `security-severity: "High"` rule commonly carries `level: warning`).
- OpenGrep omits `result.level` entirely, so the rule is the only source.

Reading only `result.level` reports every dependency vulnerability as medium.
Reading `security-severity` as a number only -- which this script did until it
was measured against the real ruleset -- silently discards the word form and
falls back to `level`, which made `critical` unreachable for all 63 of the
CRITICAL-rated GitLab rules and understated 21 others. Both forms are handled
below, and the word form is checked first because it is the more specific
statement of intent.
"""

from __future__ import annotations

import argparse
import datetime
import json
import pathlib
import sys
from typing import Any

# Order matters: it is the sort order of the finding table, worst first.
SEVERITIES = ["critical", "high", "medium", "low", "info"]

# SARIF's `level` vocabulary mapped onto the bands above. OpenGrep's rule
# severities (ERROR/WARNING/INFO) reach us through these same values.
LEVEL_TO_SEVERITY = {
    "error": "high",
    "warning": "medium",
    "note": "low",
    "none": "info",
}


class ScanDataError(Exception):
    """A scanner's output could not be read.

    Raised rather than swallowed because the alternative -- treating an
    unreadable report as an empty one -- turns a broken scanner into a clean
    bill of health, which is the failure mode this whole pipeline is built to
    avoid.
    """


def cvss_to_severity(score: str | float) -> str | None:
    """Map a CVSS base score onto a severity band, or None if unparseable."""
    try:
        value = float(score)
    except (TypeError, ValueError):
        return None
    if value >= 9.0:
        return "critical"
    if value >= 7.0:
        return "high"
    if value >= 4.0:
        return "medium"
    if value > 0:
        return "low"
    return "info"


def word_to_severity(word: str) -> str | None:
    """Map a word-valued `security-severity` onto a band, or None.

    GitLab's rules write this field as a word rather than a CVSS score, in
    whatever casing the rule author used -- `CRITICAL`, `Critical`, `MEDIUM`
    and `Medium` all appear at the pinned commit.
    """
    if not isinstance(word, str):
        return None
    candidate = word.strip().lower()
    return candidate if candidate in SEVERITIES else None


def severity_from_property(value: object) -> str | None:
    """Resolve a `security-severity` property in either form it is written."""
    return word_to_severity(value) or cvss_to_severity(value)


def _rules_by_id(run: dict[str, Any]) -> dict[str, dict[str, Any]]:
    driver = run.get("tool", {}).get("driver", {})
    return {
        rule["id"]: rule
        for rule in driver.get("rules", [])
        if isinstance(rule, dict) and "id" in rule
    }


def _severity_of(result: dict[str, Any], rule: dict[str, Any]) -> str:
    """Resolve a result's severity band, preferring the most specific source.

    `security-severity` wins over `level` because it is what the rule author
    actually asserted. For the GitLab ruleset the two routinely disagree --
    `security-severity: "High"` with `level: warning` -- and trusting `level`
    there reports a High as medium.
    """
    properties = rule.get("properties") or {}
    declared = severity_from_property(properties.get("security-severity"))
    if declared:
        return declared

    level = result.get("level")
    if not level:
        level = (rule.get("defaultConfiguration") or {}).get("level")
    return LEVEL_TO_SEVERITY.get(level, "info")


def _location_of(result: dict[str, Any], strip_prefix: str) -> str:
    """Render a result's first location as `path:line`, or `-` if it has none.

    OSV-Scanner reports manifest-level findings with an absolute `file://` URI
    and no line number, so both are optional. GitHub resolves absolute URIs
    itself on upload; this only affects how the path reads in an issue.
    """
    locations = result.get("locations") or []
    if not locations:
        return "-"

    physical = locations[0].get("physicalLocation") or {}
    uri = (physical.get("artifactLocation") or {}).get("uri", "")
    if uri.startswith("file://"):
        uri = uri[len("file://") :]
    if strip_prefix and uri.startswith(strip_prefix):
        uri = uri[len(strip_prefix) :]
    uri = uri.lstrip("/") or "-"

    line = (physical.get("region") or {}).get("startLine")
    return f"{uri}:{line}" if line else uri


def _first_line(text: str) -> str:
    """Collapse a message to one table-safe, inert line.

    Everything here is scanner-controlled: rule messages interpolate matched
    source, and OSV advisory summaries are upstream text. Three things have to
    be neutralised, not just the obvious one:

    - `|` would shift the markdown table's columns.
    - `<` would let the message render as HTML. `<details><summary>` in
      particular collapses everything after it, hiding the rest of the table.
    - `<!--` would let a message forge a second `<!-- spvs-scan-id: ... -->`
      marker. The triage job identifies a scope's issue by that marker, so a
      forged one makes it update or close the wrong issue. Escaping `<` covers
      this case too, which is why it is done here rather than by stripping the
      marker text specifically.
    """
    line = " ".join(text.split())
    if len(line) > 160:
        line = line[:157].rstrip() + "..."
    return line.replace("|", "\\|").replace("<", "&lt;")


def _code_cell(text: str) -> str:
    """Make a value safe to wrap in a markdown code span inside a table.

    Rule ids and file paths land here. A path containing a backtick would end
    the code span early; one containing `|` would shift the row's columns. Both
    are legal on disk and so reachable from a pull request.
    """
    return text.replace("`", "'").replace("|", "\\|")


def read_sarif(path: pathlib.Path, strip_prefix: str) -> list[dict[str, Any]]:
    """Extract findings from one SARIF file."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScanDataError(f"{path.name}: {exc}") from exc

    if not isinstance(document, dict):
        raise ScanDataError(f"{path.name}: top level is not a SARIF object")

    findings = []
    for run in document.get("runs") or []:
        tool = (run.get("tool", {}).get("driver", {}).get("name")) or path.stem
        rules = _rules_by_id(run)
        for result in run.get("results") or []:
            rule_id = result.get("ruleId", "(no rule id)")
            rule = rules.get(rule_id, {})
            findings.append(
                {
                    "tool": tool,
                    "severity": _severity_of(result, rule),
                    "rule": rule_id,
                    "location": _location_of(result, strip_prefix),
                    "message": _first_line(
                        (result.get("message") or {}).get("text", "")
                    ),
                }
            )
    return findings


def read_pip_audit(path: pathlib.Path) -> list[dict[str, Any]]:
    """Extract findings from one `pip-audit --format json` report.

    pip-audit is kept next to OSV-Scanner as a second opinion from a different
    advisory path: it queries PyPI's own advisory database via the Python
    Packaging Advisory API, and `--strict` turns a dependency it cannot
    collect into an error rather than a silently skipped line. It has no SARIF
    output, hence this second reader.

    Not, as an earlier version of this comment claimed, because OSV-Scanner
    reads a manifest as written -- it resolves transitive dependencies by
    default, which is measurable: a requirements file containing only
    `requests==2.19.0` yields urllib3 and idna advisories, and the tool ships a
    `--no-resolve` flag to switch that off.
    """
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScanDataError(f"{path.name}: {exc}") from exc

    # pip-audit emits either {"dependencies": [...]} or a bare list, depending
    # on version and whether --format=json was given a requirements file.
    dependencies = (
        document.get("dependencies", [])
        if isinstance(document, dict)
        else document
    )

    findings = []
    for dependency in dependencies or []:
        name = dependency.get("name", "(unknown)")
        version = dependency.get("version", "?")
        for vuln in dependency.get("vulns") or []:
            fixed = ", ".join(vuln.get("fix_versions") or []) or "none published"
            findings.append(
                {
                    "tool": "pip-audit",
                    # pip-audit reports no severity at all, so this band is a
                    # placeholder and not a judgement. Do not read a
                    # remediation deadline off a `pip-audit` row: look the
                    # advisory id up in OSV or GHSA and use that rating.
                    # SECURITY_SCANNING.md says the same under "Remediation
                    # policy", because the issue body is where someone will
                    # actually be making that mistake.
                    "severity": "medium",
                    "rule": vuln.get("id", "(no id)"),
                    "location": f"{name}=={version}",
                    "message": _first_line(
                        f"Severity not reported by pip-audit; rate from the "
                        f"advisory. {vuln.get('description', '')} "
                        f"Fixed in: {fixed}."
                    ),
                }
            )
    return findings


def collect(
    input_dir: pathlib.Path,
    strip_prefix: str,
    expected_tools: list[str] | None = None,
) -> dict[str, list[dict]]:
    """Group every report in `input_dir` by the scope encoded in its filename.

    `expected_tools` names the tools that must have reported on every scope
    found. It closes the gap between "this report is unreadable" -- which was
    already fatal -- and "this report never arrived", which was not: a scope
    whose SAST report is missing but whose SCA report is clean rendered as
    `0 findings`, and the triage job closed its issue as resolved without the
    SAST results ever being consulted. An absent report is as much a scan
    failure as a corrupt one, and has to be as loud.

    pip-audit is deliberately never an expected tool: it legitimately produces
    no report for a scope with no requirements file.
    """
    scopes: dict[str, list[dict[str, Any]]] = {}
    seen_tools: dict[str, set[str]] = {}
    errors: list[str] = []

    for path in sorted(input_dir.iterdir()):
        if path.is_dir():
            continue
        if path.suffix == ".sarif":
            reader = read_sarif
        elif path.suffix == ".json" and path.name.startswith("pip-audit__"):
            reader = lambda p, _prefix: read_pip_audit(p)  # noqa: E731
        else:
            continue

        if "__" not in path.stem:
            errors.append(f"{path.name}: expected a <tool>__<scope> filename")
            continue
        tool, scope = path.stem.split("__", 1)

        try:
            scopes.setdefault(scope, []).extend(reader(path, strip_prefix))
            seen_tools.setdefault(scope, set()).add(tool)
        except ScanDataError as exc:
            errors.append(str(exc))

    for scope in sorted(scopes):
        missing = sorted(set(expected_tools or []) - seen_tools.get(scope, set()))
        if missing:
            errors.append(
                f"{scope}: no report from {', '.join(missing)}; "
                "a missing report is a scan failure, not a clean scan"
            )

    if errors:
        raise ScanDataError(
            "could not read scanner output; refusing to report a clean scan:\n  "
            + "\n  ".join(errors)
        )
    return scopes


def render(scope: str, findings: list[dict[str, Any]], scanned_on: str) -> str:
    """Render one scope's findings as a GitHub issue body."""
    lines = [
        f"<!-- spvs-scan-id: {scope} -->",
        "",
    ]

    if not findings:
        lines += [
            f"No findings for `{scope}` as of {scanned_on}.",
            "",
            "This issue is closed automatically when a scan comes back clean.",
        ]
        return "\n".join(lines) + "\n"

    counts = {
        severity: sum(1 for f in findings if f["severity"] == severity)
        for severity in SEVERITIES
    }
    summary = ", ".join(
        f"{counts[s]} {s}" for s in SEVERITIES if counts[s]
    )

    lines += [
        f"Automated scan of `{scope}` on {scanned_on} found "
        f"**{len(findings)} finding(s)** ({summary}).",
        "",
        "| Severity | Tool | Rule | Location | Detail |",
        "|---|---|---|---|---|",
    ]

    findings.sort(
        key=lambda f: (SEVERITIES.index(f["severity"]), f["tool"], f["rule"])
    )
    for finding in findings:
        lines.append(
            f"| {finding['severity']} | {finding['tool']} "
            f"| `{_code_cell(finding['rule'])}` "
            f"| `{_code_cell(finding['location'])}` | {finding['message']} |"
        )

    lines += [
        "",
        "Full detail for the SARIF-reporting scanners, including code flows and "
        "fix guidance, is under **Security → Code scanning**, filtered to this "
        "scope's categories. `pip-audit` rows are the exception: pip-audit has "
        "no SARIF output, so the table above is the whole record for those.",
        "",
        "This issue is updated in place by each scan rather than reopened, and "
        "closes automatically once the scan comes back clean. Remediation "
        "timeframes and the process for accepting a finding or suppressing a "
        "false positive are in `SECURITY_SCANNING.md` at the repository root. "
        "Named rather than linked: GitHub resolves a relative link in an issue "
        "body against the repository root, not the issue URL, so the obvious "
        "`../blob/main/...` form silently 404s.",
    ]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", required=True, type=pathlib.Path)
    parser.add_argument("--output-dir", required=True, type=pathlib.Path)
    parser.add_argument(
        "--strip-prefix",
        default="",
        help="Absolute path to strip from reported locations, normally "
        "$GITHUB_WORKSPACE, so paths read as repo-relative.",
    )
    parser.add_argument(
        "--scanned-on",
        default=datetime.date.today().isoformat(),
        help="Date shown in the issue body. Defaults to today.",
    )
    parser.add_argument(
        "--expect",
        default="",
        help="Comma-separated tool prefixes that must have reported on every "
        "scope found, e.g. 'opengrep,osv-scanner'. A scope missing one of "
        "these fails rather than rendering as clean.",
    )
    args = parser.parse_args(argv)
    expected_tools = [t for t in args.expect.split(",") if t.strip()]

    if not args.input_dir.is_dir():
        print(f"::error::no such input directory: {args.input_dir}", file=sys.stderr)
        return 2

    try:
        scopes = collect(
            args.input_dir,
            args.strip_prefix.rstrip("/"),
            [t.strip() for t in expected_tools],
        )
    except ScanDataError as exc:
        print(f"::error::{exc}", file=sys.stderr)
        return 1

    args.output_dir.mkdir(parents=True, exist_ok=True)
    index = {}
    for scope, findings in sorted(scopes.items()):
        (args.output_dir / f"{scope}.md").write_text(
            render(scope, findings, args.scanned_on), encoding="utf-8"
        )
        index[scope] = len(findings)

    (args.output_dir / "index.json").write_text(
        json.dumps(index, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    print(f"Rendered {len(index)} scope(s): {json.dumps(index, sort_keys=True)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
