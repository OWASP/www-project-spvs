"""Tests for the lint / IaC / DAST / tool-currency checks."""

from __future__ import annotations

import base64

import pytest

from spvs_check.checks import ci_scanners


def _b64(text: str) -> dict:
    return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


WORKFLOWS_PATH = "/repos/acme/widgets/contents/.github/workflows"
TREE_PATH = "/repos/acme/widgets/git/trees/main"
PROTECTION_PATH = "/repos/acme/widgets/branches/main/protection"


def _ctx():
    return {"owner": "acme", "repo": "widgets", "default_branch": "main"}


def _with_workflows(files: dict[str, str]) -> dict:
    """Canned responses for a repo whose .github/workflows holds `files`."""
    listing = [{"name": name, "path": f".github/workflows/{name}"} for name in files]
    responses = {WORKFLOWS_PATH: (200, listing)}
    for name, text in files.items():
        responses[f"{WORKFLOWS_PATH}/{name}"] = (200, _b64(text))
    return responses


LINT_ON_PR = """
on: pull_request
jobs:
  lint:
    name: Lint
    steps:
      - run: ruff check .
"""

LINT_ON_SCHEDULE_ONLY = """
on: schedule
jobs:
  lint:
    steps:
      - run: eslint src/
"""

NO_LINT = """
on: pull_request
jobs:
  build:
    steps:
      - run: make build
"""


# ---------- V3.7.22 lint in CI ----------


def test_lint_on_pull_request_passes(fake_client_factory):
    client = fake_client_factory(_with_workflows({"ci.yml": LINT_ON_PR}))
    result = ci_scanners.check_v3_7_22_lint_in_ci(client, _ctx())
    assert result["status"] == "pass"
    assert "ci.yml" in result["evidence"]


def test_lint_that_only_runs_nightly_fails(fake_client_factory):
    """The control says "on every pull request"; a nightly lint does not satisfy it."""
    client = fake_client_factory(_with_workflows({"ci.yml": LINT_ON_SCHEDULE_ONLY}))
    result = ci_scanners.check_v3_7_22_lint_in_ci(client, _ctx())
    assert result["status"] == "fail"
    assert "none run on `pull_request`" in result["evidence"]


def test_no_linter_at_all_fails_with_low_confidence(fake_client_factory):
    """Signature-based detection can miss a custom wrapper, so it says so."""
    client = fake_client_factory(_with_workflows({"ci.yml": NO_LINT}))
    result = ci_scanners.check_v3_7_22_lint_in_ci(client, _ctx())
    assert result["status"] == "fail"
    assert result["confidence"] == "low"


def test_lint_detected_as_a_marketplace_action(fake_client_factory):
    client = fake_client_factory(
        _with_workflows({"ci.yml": "on: pull_request\njobs:\n  l:\n    steps:\n      - uses: github/super-linter@v5\n"})
    )
    assert ci_scanners.check_v3_7_22_lint_in_ci(client, _ctx())["status"] == "pass"


def test_no_workflows_is_skipped(fake_client_factory):
    client = fake_client_factory({WORKFLOWS_PATH: (404, None)})
    assert ci_scanners.check_v3_7_22_lint_in_ci(client, _ctx())["status"] == "skipped"


# ---------- V3.7.23 lint gates merge ----------


def test_lint_in_required_status_checks_passes(fake_client_factory):
    responses = _with_workflows({"ci.yml": LINT_ON_PR})
    responses[PROTECTION_PATH] = (200, {"required_status_checks": {"contexts": ["Lint", "build"]}})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_23_lint_gates_merge(client, _ctx())
    assert result["status"] == "pass"
    assert "Lint" in result["evidence"]


def test_lint_runs_but_is_not_required_fails(fake_client_factory):
    """The distinction the check exists for: running is not gating."""
    responses = _with_workflows({"ci.yml": LINT_ON_PR})
    responses[PROTECTION_PATH] = (200, {"required_status_checks": {"contexts": ["build"]}})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_23_lint_gates_merge(client, _ctx())
    assert result["status"] == "fail"
    assert "advisory, not blocking" in result["evidence"]


def test_lint_matched_by_job_id_when_no_name_is_set(fake_client_factory):
    responses = _with_workflows(
        {"ci.yml": "on: pull_request\njobs:\n  lint:\n    steps:\n      - run: ruff check .\n"}
    )
    responses[PROTECTION_PATH] = (200, {"required_status_checks": {"contexts": ["lint"]}})
    client = fake_client_factory(responses)
    assert ci_scanners.check_v3_7_23_lint_gates_merge(client, _ctx())["status"] == "pass"


def test_lint_gating_handles_the_checks_array_form(fake_client_factory):
    """GitHub returns required checks as `contexts` and/or the newer `checks` array."""
    responses = _with_workflows({"ci.yml": LINT_ON_PR})
    responses[PROTECTION_PATH] = (200, {"required_status_checks": {"checks": [{"context": "Lint"}]}})
    client = fake_client_factory(responses)
    assert ci_scanners.check_v3_7_23_lint_gates_merge(client, _ctx())["status"] == "pass"


def test_no_branch_protection_at_all_fails(fake_client_factory):
    responses = _with_workflows({"ci.yml": LINT_ON_PR})
    responses[PROTECTION_PATH] = (404, None)
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_23_lint_gates_merge(client, _ctx())
    assert result["status"] == "fail"
    assert "no branch protection" in result["evidence"]


def test_protection_forbidden_is_skipped_not_failed(fake_client_factory):
    responses = _with_workflows({"ci.yml": LINT_ON_PR})
    responses[PROTECTION_PATH] = (403, None)
    client = fake_client_factory(responses)
    assert ci_scanners.check_v3_7_23_lint_gates_merge(client, _ctx())["status"] == "skipped"


# ---------- V3.7.10 IaC scanning ----------


def test_repo_with_no_iac_is_skipped_not_failed(fake_client_factory):
    """A repo with no Terraform or Dockerfile cannot meaningfully fail an IaC control."""
    responses = _with_workflows({"ci.yml": NO_LINT})
    responses[TREE_PATH] = (200, {"tree": [{"path": "src/app.py", "type": "blob"}]})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_10_iac_scanning(client, _ctx())
    assert result["status"] == "skipped"
    assert "No Infrastructure-as-Code files found" in result["evidence"]


def test_iac_present_and_scanned_on_pr_passes(fake_client_factory):
    responses = _with_workflows(
        {"ci.yml": "on: pull_request\njobs:\n  s:\n    steps:\n      - uses: bridgecrewio/checkov-action@v12\n"}
    )
    responses[TREE_PATH] = (200, {"tree": [{"path": "infra/main.tf", "type": "blob"}]})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_10_iac_scanning(client, _ctx())
    assert result["status"] == "pass"
    assert "1 IaC file(s) present" in result["evidence"]


def test_iac_present_but_unscanned_fails(fake_client_factory):
    responses = _with_workflows({"ci.yml": NO_LINT})
    responses[TREE_PATH] = (200, {"tree": [{"path": "Dockerfile", "type": "blob"}]})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_10_iac_scanning(client, _ctx())
    assert result["status"] == "fail"
    assert "no recognized IaC security scanner" in result["evidence"]


def test_iac_scanner_not_on_pull_request_fails(fake_client_factory):
    responses = _with_workflows(
        {"ci.yml": "on: schedule\njobs:\n  s:\n    steps:\n      - uses: aquasecurity/tfsec-action@v1\n"}
    )
    responses[TREE_PATH] = (200, {"tree": [{"path": "infra/main.tf", "type": "blob"}]})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_10_iac_scanning(client, _ctx())
    assert result["status"] == "fail"
    assert "not on `pull_request`" in result["evidence"]


def test_truncated_tree_does_not_produce_a_confident_negative(fake_client_factory):
    responses = _with_workflows({"ci.yml": NO_LINT})
    responses[TREE_PATH] = (200, {"tree": [], "truncated": True})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_10_iac_scanning(client, _ctx())
    assert result["status"] != "skipped"
    assert "truncated" in result["evidence"]


# ---------- V3.7.14 DAST ----------


def test_dast_detected_is_needs_review_never_pass(fake_client_factory):
    """Whether DAST ran against a live app is not knowable from workflow YAML."""
    client = fake_client_factory(
        _with_workflows({"ci.yml": "on: push\njobs:\n  d:\n    steps:\n      - uses: zaproxy/action-baseline@v0.12.0\n"})
    )
    result = ci_scanners.check_v3_7_14_dast(client, _ctx())
    assert result["status"] == "needs_review"
    assert result["confidence"] == "medium"


def test_dast_absent_is_needs_review_not_fail(fake_client_factory):
    """DAST commonly runs outside the repo's own CI, so absence here proves little."""
    client = fake_client_factory(_with_workflows({"ci.yml": NO_LINT}))
    result = ci_scanners.check_v3_7_14_dast(client, _ctx())
    assert result["status"] == "needs_review"
    assert result["confidence"] == "low"


# ---------- tool version currency ----------


def test_tool_on_latest_release_passes(fake_client_factory):
    responses = _with_workflows(
        {"ci.yml": "on: push\njobs:\n  s:\n    steps:\n      - uses: aquasecurity/trivy-action@0.20.0\n"}
    )
    responses["/repos/aquasecurity/trivy-action/releases/latest"] = (200, {"tag_name": "0.20.0"})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_11_iac_currency(client, _ctx())
    assert result["status"] == "pass"


def test_outdated_tool_is_needs_review_not_fail(fake_client_factory):
    """"Within an organization-defined timeframe" is a policy this tool doesn't know."""
    responses = _with_workflows(
        {"ci.yml": "on: push\njobs:\n  s:\n    steps:\n      - uses: aquasecurity/trivy-action@0.10.0\n"}
    )
    responses["/repos/aquasecurity/trivy-action/releases/latest"] = (200, {"tag_name": "0.20.0"})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_11_iac_currency(client, _ctx())
    assert result["status"] == "needs_review"
    assert "latest 0.20.0" in result["evidence"]


def test_v_prefix_difference_is_not_treated_as_outdated(fake_client_factory):
    responses = _with_workflows(
        {"ci.yml": "on: push\njobs:\n  s:\n    steps:\n      - uses: github/codeql-action@v3\n"}
    )
    responses["/repos/github/codeql-action/releases/latest"] = (200, {"tag_name": "3"})
    client = fake_client_factory(responses)
    assert ci_scanners.check_v3_7_2_sast_currency(client, _ctx())["status"] == "pass"


def test_sha_pinned_tool_cannot_be_version_compared(fake_client_factory):
    """A SHA pin is the right supply-chain answer but carries no version to compare."""
    sha = "a" * 40
    responses = _with_workflows(
        {"ci.yml": f"on: push\njobs:\n  s:\n    steps:\n      - uses: github/codeql-action@{sha}\n"}
    )
    responses["/repos/github/codeql-action/releases/latest"] = (200, {"tag_name": "v3"})
    client = fake_client_factory(responses)
    result = ci_scanners.check_v3_7_2_sast_currency(client, _ctx())
    assert result["status"] == "needs_review"
    assert "SHA-pinned" in result["evidence"]


def test_latest_release_falls_back_to_tags(fake_client_factory):
    responses = _with_workflows(
        {"ci.yml": "on: push\njobs:\n  s:\n    steps:\n      - uses: gitleaks/gitleaks-action@v2\n"}
    )
    responses["/repos/gitleaks/gitleaks-action/releases/latest"] = (404, None)
    responses["/repos/gitleaks/gitleaks-action/tags"] = (200, [{"name": "v2"}])
    client = fake_client_factory(responses)
    assert ci_scanners.check_v3_7_8_secrets_currency(client, _ctx())["status"] == "pass"


def test_shell_invoked_tool_has_no_readable_version(fake_client_factory):
    client = fake_client_factory(
        _with_workflows({"ci.yml": "on: push\njobs:\n  s:\n    steps:\n      - run: trivy fs .\n"})
    )
    result = ci_scanners.check_v3_7_5_sca_currency(client, _ctx())
    assert result["status"] == "needs_review"
    assert "shell command" in result["evidence"]


def test_absent_tool_is_skipped_for_currency(fake_client_factory):
    """There is no version to assess for a tool that isn't there; V3.7.1/4/7 cover absence."""
    client = fake_client_factory(_with_workflows({"ci.yml": NO_LINT}))
    assert ci_scanners.check_v3_7_8_secrets_currency(client, _ctx())["status"] == "skipped"


def test_latest_action_ref_is_fetched_once_per_slug(fake_client_factory):
    responses = _with_workflows(
        {
            "a.yml": "on: push\njobs:\n  s:\n    steps:\n      - uses: github/codeql-action@v3\n",
            "b.yml": "on: push\njobs:\n  s:\n    steps:\n      - uses: github/codeql-action@v3\n",
        }
    )
    responses["/repos/github/codeql-action/releases/latest"] = (200, {"tag_name": "v3"})
    client = fake_client_factory(responses)
    ci_scanners.check_v3_7_2_sast_currency(client, _ctx())
    release_calls = [p for p, _ in client.calls if p.endswith("/releases/latest")]
    assert len(release_calls) == 1
