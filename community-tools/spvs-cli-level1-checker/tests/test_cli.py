"""Tests for the argument-handling and reporting layer in cli.py.

This module was previously untested, which is how two unhandled KeyError
crashes (`--controls V9.9.9` and `--stage integration`) shipped. Each of
those has a named regression test below.
"""

from __future__ import annotations

import json

import pytest

from spvs_check import cli


# ---------- argument parsing / validation ----------


def test_unknown_control_id_is_a_usage_error_not_a_crash():
    """Regression: `--controls V9.9.9` used to reach build_report and KeyError."""
    exit_code = cli.main(["run", "--repo", "a/b", "--controls", "V9.9.9"])
    assert exit_code == 2


def test_unknown_stage_is_a_usage_error_not_a_crash():
    """Regression: `--stage integration` used to raise KeyError from STAGE_ALIASES."""
    exit_code = cli.main(["run", "--repo", "a/b", "--stage", "integration"])
    assert exit_code == 2


def test_controls_list_tolerates_spaces_after_commas():
    """Regression: ' V1.1.2' silently matched nothing and was dropped."""
    assert cli._parse_controls("V1.1.1, V1.1.2") == ["V1.1.1", "V1.1.2"]


def test_stage_parsing_is_case_insensitive():
    assert cli._parse_stages("Operate, PLAN") == ["operate", "plan"]


def test_repo_without_a_slash_is_a_usage_error():
    assert cli.main(["run", "--repo", "no-slash"]) == 2


def test_select_req_ids_prefers_controls_over_stage():
    selected = cli._select_req_ids(["plan"], ["V3.7.17"])
    assert selected == ["V3.7.17"]


def test_select_req_ids_defaults_to_every_control():
    from spvs_check.controls import CONTROL_METADATA

    assert len(cli._select_req_ids(None, None)) == len(CONTROL_METADATA)


# ---------- token resolution ----------


def test_token_precedence_cli_over_env(monkeypatch):
    monkeypatch.setenv("GITHUB_TOKEN", "from-env")
    assert cli._resolve_token("from-flag") == "from-flag"


def test_token_falls_back_to_gh_token(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setenv("GH_TOKEN", "gh-cli-token")
    assert cli._resolve_token(None) == "gh-cli-token"


def test_missing_token_is_a_usage_error_when_checks_need_one(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    assert cli.main(["run", "--repo", "a/b", "--controls", "V3.7.17"]) == 2


def test_no_token_needed_when_nothing_selected_is_automatable(tmp_path, monkeypatch):
    """`--stage operate` has zero automatable controls, so it must not demand a token."""
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GH_TOKEN", raising=False)
    exit_code = cli.main(
        ["run", "--repo", "a/b", "--stage", "operate", "--output-dir", str(tmp_path), "--format", "json"]
    )
    assert exit_code == 0
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["summary"]["total_checked"] == 0
    assert report["summary"]["not_automatable"] == 5


# ---------- --fail-on exit codes ----------


@pytest.mark.parametrize(
    "fail_on,summary,expected",
    [
        ("never", {"fail": 3, "needs_review": 2}, 0),
        ("fail", {"fail": 0, "needs_review": 5}, 0),
        ("fail", {"fail": 1, "needs_review": 0}, 1),
        ("any-not-pass", {"fail": 0, "needs_review": 1}, 1),
        ("any-not-pass", {"fail": 0, "needs_review": 0}, 0),
    ],
)
def test_fail_on_exit_codes(fail_on, summary, expected, tmp_path, monkeypatch):
    """The gate is exit-code only; the report is written either way."""
    base = {"total_checked": 1, "pass": 1, "fail": 0, "needs_review": 0, "skipped": 0, "error": 0, "not_automatable": 0}
    base.update(summary)
    monkeypatch.setattr(
        cli, "build_report", lambda *a, **k: {"summary": base, "results": [], "not_automatable": []}
    )
    exit_code = cli.main(
        ["run", "--repo", "a/b", "--stage", "operate", "--fail-on", fail_on,
         "--output-dir", str(tmp_path), "--format", "json"]
    )
    assert exit_code == expected


# ---------- identity redaction ----------


def test_redact_identities_replaces_logins_with_a_count():
    evidence = "Found 3 direct collaborator(s), 2 with admin permission (alice, bob). Confirm this matches."
    redacted = cli._redact_identities(evidence)
    assert "alice" not in redacted
    assert "bob" not in redacted
    assert "(2 account(s), names redacted)" in redacted


def test_redact_identities_leaves_non_login_parentheticals_alone():
    evidence = "Dependabot vulnerability alerts are disabled (404 on vulnerability-alerts endpoint)."
    assert cli._redact_identities(evidence) == evidence


# ---------- check isolation ----------


def test_one_failing_check_does_not_abort_the_run(tmp_path, monkeypatch):
    """The deliberately broad `except Exception` must downgrade to one error result."""

    def _boom(client, ctx):
        raise RuntimeError("unexpected API shape")

    monkeypatch.setattr(cli, "CHECK_REGISTRY", {"V3.7.17": _boom, "V2.5.1": _boom})
    monkeypatch.setattr(cli, "GitHubClient", lambda *a, **k: _StubClient())

    exit_code = cli.main(
        ["run", "--repo", "a/b", "--token", "t", "--controls", "V3.7.17,V2.5.1",
         "--output-dir", str(tmp_path), "--format", "json"]
    )
    assert exit_code == 0
    report = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert report["summary"]["error"] == 2
    assert len(report["results"]) == 2


class _StubClient:
    def get(self, path, params=None):
        return 200, {"default_branch": "main"}

    def get_all_pages(self, path, params=None):
        return []


# ---------- list-controls ----------


def test_list_controls_json_is_machine_readable(capsys):
    assert cli.main(["list-controls", "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["total"] == 85
    assert len(payload["automated"]) + len(payload["not_automatable"]) == payload["total"]
    assert all("automated" in control for control in payload["controls"])
