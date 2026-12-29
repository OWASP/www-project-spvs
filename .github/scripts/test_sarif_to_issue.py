"""Tests for the scan reporter.

Run from the repository root:
    python3 -m pytest .github/scripts/

The cases that matter most are the negative ones. A reporter that renders an
empty table when a scanner crashed would let the triage job close a scope's
issue and report all clear, so "malformed input must fail loudly" is tested
as deliberately as the happy path.
"""

import json

import pytest

from sarif_to_issue import (
    ScanDataError,
    collect,
    cvss_to_severity,
    main,
    read_pip_audit,
    read_sarif,
    render,
    severity_from_property,
    word_to_severity,
)


def write_sarif(path, results, rules=None, tool="TestTool"):
    path.write_text(
        json.dumps(
            {
                "version": "2.1.0",
                "runs": [
                    {
                        "tool": {"driver": {"name": tool, "rules": rules or []}},
                        "results": results,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )


# ---------- severity resolution ----------


@pytest.mark.parametrize(
    "score,expected",
    [
        ("9.8", "critical"),
        ("9.0", "critical"),
        ("7.5", "high"),
        ("4.0", "medium"),
        ("0.1", "low"),
        ("0", "info"),
        ("not-a-number", None),
        (None, None),
    ],
)
def test_cvss_bands(score, expected):
    assert cvss_to_severity(score) == expected


def test_severity_prefers_cvss_over_level(tmp_path):
    """OSV-Scanner marks every result `warning`; the CVSS score is the truth.

    Trusting `level` here would report a 9.8 as medium.
    """
    path = tmp_path / "osv-scanner__demo.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "CVE-2024-0001",
                "level": "warning",
                "message": {"text": "Package 'x' is vulnerable"},
                "locations": [],
            }
        ],
        rules=[
            {"id": "CVE-2024-0001", "properties": {"security-severity": "9.8"}}
        ],
    )
    (finding,) = read_sarif(path, "")
    assert finding["severity"] == "critical"


@pytest.mark.parametrize(
    "word,expected",
    [
        # Every casing that appears in the pinned sast-rules commit.
        ("CRITICAL", "critical"),
        ("Critical", "critical"),
        ("HIGH", "high"),
        ("High", "high"),
        ("MEDIUM", "medium"),
        ("Medium", "medium"),
        ("Low", "low"),
        ("INFO", "info"),
        ("Info", "info"),
        ("not-a-band", None),
        (None, None),
        (7.5, None),
    ],
)
def test_word_valued_severity(word, expected):
    assert word_to_severity(word) == expected


def test_severity_from_property_accepts_both_dialects():
    """OSV-Scanner writes a CVSS number here; GitLab's rules write a word."""
    assert severity_from_property("9.8") == "critical"
    assert severity_from_property("CRITICAL") == "critical"
    assert severity_from_property("nonsense") is None


def test_gitlab_rule_severity_is_not_downgraded_by_level(tmp_path):
    """A real GitLab rule shape: word severity, disagreeing SARIF level.

    `security-severity: "High"` with `defaultConfiguration.level: warning` is
    the commonest combination in the pinned ruleset. Reading `level` reports it
    as medium, which is a 90-day remediation clock instead of 30.
    """
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "javascript_eval_rule-eval-with-expression",
                "message": {"text": "eval with expression"},
                "locations": [],
            }
        ],
        rules=[
            {
                "id": "javascript_eval_rule-eval-with-expression",
                "properties": {"security-severity": "High"},
                "defaultConfiguration": {"level": "warning"},
            }
        ],
    )
    (finding,) = read_sarif(path, "")
    assert finding["severity"] == "high"


def test_critical_gitlab_rule_is_reachable(tmp_path):
    """63 rules in the pinned set declare CRITICAL; none could reach it before."""
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[{"ruleId": "r", "message": {"text": "m"}, "locations": []}],
        rules=[
            {
                "id": "r",
                "properties": {"security-severity": "CRITICAL"},
                "defaultConfiguration": {"level": "error"},
            }
        ],
    )
    (finding,) = read_sarif(path, "")
    assert finding["severity"] == "critical"


def test_severity_falls_back_to_rule_default(tmp_path):
    """OpenGrep omits result.level and puts severity on the rule."""
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "spvs-tls-verification-disabled",
                "message": {"text": "TLS verification disabled"},
                "locations": [],
            }
        ],
        rules=[
            {
                "id": "spvs-tls-verification-disabled",
                "defaultConfiguration": {"level": "error"},
            }
        ],
    )
    (finding,) = read_sarif(path, "")
    assert finding["severity"] == "high"


def test_unknown_severity_degrades_to_info(tmp_path):
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[{"ruleId": "r", "message": {"text": "m"}, "locations": []}],
    )
    (finding,) = read_sarif(path, "")
    assert finding["severity"] == "info"


# ---------- location rendering ----------


def test_absolute_file_uri_is_stripped_to_repo_relative(tmp_path):
    path = tmp_path / "osv-scanner__demo.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "CVE-1",
                "message": {"text": "m"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {
                                "uri": "file:///work/repo/toolkit/t/src/requirements.txt"
                            }
                        }
                    }
                ],
            }
        ],
    )
    (finding,) = read_sarif(path, "/work/repo")
    assert finding["location"] == "toolkit/t/src/requirements.txt"


def test_relative_uri_with_line_number(tmp_path):
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "r",
                "message": {"text": "m"},
                "locations": [
                    {
                        "physicalLocation": {
                            "artifactLocation": {"uri": "src/app.js"},
                            "region": {"startLine": 42},
                        }
                    }
                ],
            }
        ],
    )
    (finding,) = read_sarif(path, "/work/repo")
    assert finding["location"] == "src/app.js:42"


def test_missing_location_is_tolerated(tmp_path):
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(path, results=[{"ruleId": "r", "message": {"text": "m"}}])
    (finding,) = read_sarif(path, "")
    assert finding["location"] == "-"


def test_pipe_in_message_is_escaped(tmp_path):
    """An unescaped pipe would break the markdown table it is rendered into."""
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[{"ruleId": "r", "message": {"text": "a | b"}, "locations": []}],
    )
    (finding,) = read_sarif(path, "")
    assert "|" not in finding["message"].replace("\\|", "")


# ---------- scanner-controlled text cannot alter the issue ----------


def test_message_cannot_forge_a_second_scan_marker(tmp_path):
    """The marker is the dedupe key; a forged one hijacks another scope's issue.

    Rule messages interpolate matched source and OSV summaries are upstream
    text, so this is reachable without touching the workflow.
    """
    path = tmp_path / "opengrep__evil.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "r",
                "message": {"text": "x <!-- spvs-scan-id: other-scope --> y"},
                "locations": [],
            }
        ],
    )
    body = render("evil", read_sarif(path, ""), "2026-12-28")
    assert body.count("<!-- spvs-scan-id:") == 1
    assert "<!-- spvs-scan-id: other-scope -->" not in body


def test_message_cannot_inject_html(tmp_path):
    """`<details>` would collapse and hide the rest of the finding table."""
    path = tmp_path / "opengrep__demo.sarif"
    write_sarif(
        path,
        results=[
            {
                "ruleId": "r",
                "message": {"text": "<details><summary>x</summary>hidden"},
                "locations": [],
            }
        ],
    )
    (finding,) = read_sarif(path, "")
    assert "<" not in finding["message"]


@pytest.mark.parametrize(
    "field,value",
    [("rule", "r|pipe"), ("location", "pa|th.py:2"), ("location", "ba`ck.py:3")],
)
def test_rule_and_location_cannot_break_the_table(field, value):
    """Both are wrapped in code spans and were interpolated unescaped.

    A path containing `|` shifts the row's columns; one containing a backtick
    ends the code span early. Both are legal filenames.
    """
    finding = {
        "tool": "opengrep",
        "severity": "high",
        "rule": "r",
        "location": "a.py:1",
        "message": "m",
    }
    finding[field] = value
    row = [
        line for line in render("s", [finding], "2026-12-28").splitlines()
        if line.startswith("| high |")
    ][0]
    assert row.count("|") - row.count("\\|") == 6
    assert row.count("`") % 2 == 0


# ---------- pip-audit ----------


def test_pip_audit_reports_transitive_vulnerabilities(tmp_path):
    path = tmp_path / "pip-audit__demo.json"
    path.write_text(
        json.dumps(
            {
                "dependencies": [
                    {
                        "name": "urllib3",
                        "version": "1.24.1",
                        "vulns": [
                            {
                                "id": "GHSA-test",
                                "description": "CRLF injection",
                                "fix_versions": ["1.24.2"],
                            }
                        ],
                    },
                    {"name": "xlsxwriter", "version": "3.3.5", "vulns": []},
                ]
            }
        ),
        encoding="utf-8",
    )
    (finding,) = read_pip_audit(path)
    assert finding["rule"] == "GHSA-test"
    assert finding["location"] == "urllib3==1.24.1"
    assert "1.24.2" in finding["message"]


def test_pip_audit_accepts_a_bare_list(tmp_path):
    path = tmp_path / "pip-audit__demo.json"
    path.write_text(
        json.dumps([{"name": "x", "version": "1", "vulns": [{"id": "V-1"}]}]),
        encoding="utf-8",
    )
    (finding,) = read_pip_audit(path)
    assert finding["rule"] == "V-1"


# ---------- failing closed ----------


def test_malformed_sarif_raises_rather_than_reporting_clean(tmp_path):
    (tmp_path / "opengrep__demo.sarif").write_text("{not json", encoding="utf-8")
    with pytest.raises(ScanDataError):
        collect(tmp_path, "")


def test_truncated_sarif_raises(tmp_path):
    """A scanner killed mid-write leaves a valid prefix, not valid JSON."""
    (tmp_path / "opengrep__demo.sarif").write_text(
        '{"runs": [{"tool":', encoding="utf-8"
    )
    with pytest.raises(ScanDataError):
        collect(tmp_path, "")


def test_sarif_that_is_not_an_object_raises(tmp_path):
    (tmp_path / "opengrep__demo.sarif").write_text("[]", encoding="utf-8")
    with pytest.raises(ScanDataError):
        collect(tmp_path, "")


def test_filename_without_scope_separator_raises(tmp_path):
    write_sarif(tmp_path / "opengrep.sarif", results=[])
    with pytest.raises(ScanDataError):
        collect(tmp_path, "")


def test_missing_report_raises_rather_than_reporting_clean(tmp_path):
    """An absent report is as much a scan failure as a corrupt one.

    Before `expected_tools`, a scope whose SAST report never arrived but whose
    SCA report was clean rendered as `0 findings`, and triage closed its issue
    as resolved without the SAST results ever being read.
    """
    write_sarif(tmp_path / "osv-scanner__tool-a.sarif", results=[])
    with pytest.raises(ScanDataError, match="no report from opengrep"):
        collect(tmp_path, "", ["opengrep", "osv-scanner"])


def test_expected_tools_satisfied_does_not_raise(tmp_path):
    write_sarif(tmp_path / "osv-scanner__tool-a.sarif", results=[])
    write_sarif(tmp_path / "opengrep__tool-a.sarif", results=[])
    assert collect(tmp_path, "", ["opengrep", "osv-scanner"]) == {"tool-a": []}


def test_pip_audit_is_never_required(tmp_path):
    """A scope with no requirements file legitimately has no pip-audit report."""
    write_sarif(tmp_path / "opengrep__tool-a.sarif", results=[])
    assert collect(tmp_path, "", ["opengrep"]) == {"tool-a": []}


def test_main_exits_nonzero_when_an_expected_report_is_absent(tmp_path, capsys):
    source = tmp_path / "in"
    source.mkdir()
    write_sarif(source / "osv-scanner__tool-a.sarif", results=[])
    code = main(
        [
            "--input-dir", str(source),
            "--output-dir", str(tmp_path / "out"),
            "--expect", "opengrep,osv-scanner",
        ]
    )
    assert code == 1
    assert "no report from opengrep" in capsys.readouterr().err


def test_main_exits_nonzero_on_malformed_input(tmp_path, capsys):
    source = tmp_path / "in"
    source.mkdir()
    (source / "opengrep__demo.sarif").write_text("{", encoding="utf-8")
    code = main(
        ["--input-dir", str(source), "--output-dir", str(tmp_path / "out")]
    )
    assert code == 1
    assert "::error::" in capsys.readouterr().err


def test_main_exits_nonzero_on_missing_input_dir(tmp_path):
    assert (
        main(
            [
                "--input-dir",
                str(tmp_path / "absent"),
                "--output-dir",
                str(tmp_path / "out"),
            ]
        )
        == 2
    )


# ---------- grouping and rendering ----------


def test_scopes_are_grouped_across_tools(tmp_path):
    write_sarif(
        tmp_path / "opengrep__tool-a.sarif",
        results=[{"ruleId": "r1", "message": {"text": "m"}, "locations": []}],
    )
    write_sarif(
        tmp_path / "osv-scanner__tool-a.sarif",
        results=[{"ruleId": "r2", "message": {"text": "m"}, "locations": []}],
    )
    write_sarif(tmp_path / "opengrep__tool-b.sarif", results=[])

    scopes = collect(tmp_path, "")
    assert sorted(scopes) == ["tool-a", "tool-b"]
    assert len(scopes["tool-a"]) == 2
    assert scopes["tool-b"] == []


def test_scope_name_containing_hyphens_survives(tmp_path):
    """`osv-scanner__spvs-xlsx-audit-workbook` must not split on the first dash.

    This is why the separator is `__` and not `-`.
    """
    write_sarif(
        tmp_path / "osv-scanner__spvs-xlsx-audit-workbook.sarif", results=[]
    )
    assert list(collect(tmp_path, "")) == ["spvs-xlsx-audit-workbook"]


def test_render_marker_and_table():
    body = render(
        "spvs-demo",
        [
            {
                "tool": "opengrep",
                "severity": "high",
                "rule": "spvs-tls-verification-disabled",
                "location": "src/x.py:9",
                "message": "TLS verification disabled",
            }
        ],
        "2026-12-27",
    )
    assert "<!-- spvs-scan-id: spvs-demo -->" in body
    assert "**1 finding(s)** (1 high)" in body
    assert "`spvs-tls-verification-disabled`" in body
    assert "`src/x.py:9`" in body


def test_render_sorts_worst_first():
    findings = [
        {"tool": "t", "severity": "low", "rule": "c", "location": "-", "message": ""},
        {"tool": "t", "severity": "critical", "rule": "a", "location": "-", "message": ""},
        {"tool": "t", "severity": "medium", "rule": "b", "location": "-", "message": ""},
    ]
    body = render("s", findings, "2026-12-27")
    assert body.index("| critical |") < body.index("| medium |") < body.index("| low |")


def test_render_clean_scope_says_so():
    body = render("spvs-demo", [], "2026-12-27")
    assert "<!-- spvs-scan-id: spvs-demo -->" in body
    assert "No findings" in body
    assert "|---" not in body


def test_main_writes_bodies_and_index(tmp_path):
    source, destination = tmp_path / "in", tmp_path / "out"
    source.mkdir()
    write_sarif(
        source / "opengrep__tool-a.sarif",
        results=[{"ruleId": "r", "message": {"text": "m"}, "locations": []}],
    )
    write_sarif(source / "opengrep__tool-b.sarif", results=[])

    assert (
        main(["--input-dir", str(source), "--output-dir", str(destination)]) == 0
    )
    index = json.loads((destination / "index.json").read_text())
    assert index == {"tool-a": 1, "tool-b": 0}
    assert (destination / "tool-a.md").exists()
    assert (destination / "tool-b.md").exists()
