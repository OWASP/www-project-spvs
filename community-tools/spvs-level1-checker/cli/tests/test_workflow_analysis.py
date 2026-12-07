"""Tests for the shared workflow/file-tree index.

The caching tests matter as much as the parsing ones: the whole reason
this layer exists is that a dozen checks needing the same workflow files
must not each fetch them.
"""

from __future__ import annotations

import base64

from spvs_check.checks import workflow_inspection
from spvs_check.workflow_analysis import (
    RepoTree,
    Workflow,
    WorkflowIndex,
    _parse_uses,
    get_workflow_index,
)


def _b64(text: str) -> dict:
    return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


def _wf(text: str, path: str = ".github/workflows/ci.yml") -> Workflow:
    import yaml

    return Workflow(path=path, text=text, parsed=yaml.safe_load(text))


# ---------- the `on:` -> True trap ----------


def test_unquoted_on_key_is_still_read_as_triggers():
    """YAML 1.1 parses a bare `on:` key as boolean True, so .get("on") returns None.

    Every trigger-scoped check would silently report "no PR workflows"
    if this were handled naively.
    """
    workflow = _wf("on:\n  pull_request:\njobs:\n  lint:\n    steps:\n      - run: ruff check .\n")
    assert True in workflow.parsed, "precondition: PyYAML coerces the key"
    assert workflow.triggers == {"pull_request"}


def test_quoted_on_key_also_works():
    workflow = _wf('"on":\n  push:\njobs: {}\n')
    assert workflow.triggers == {"push"}


def test_scalar_trigger_form():
    assert _wf("on: push\njobs: {}\n").triggers == {"push"}


def test_list_trigger_form():
    assert _wf("on: [push, pull_request]\njobs: {}\n").triggers == {"push", "pull_request"}


def test_missing_trigger_is_an_empty_set_not_an_error():
    assert _wf("jobs: {}\n").triggers == set()


# ---------- action refs ----------


def test_parse_uses_extracts_owner_repo_ref():
    action = _parse_uses("actions/checkout@v4")
    assert (action.owner, action.repo, action.ref) == ("actions", "checkout", "v4")
    assert action.slug == "actions/checkout"


def test_parse_uses_handles_a_subdirectory_action():
    action = _parse_uses("snyk/actions/iac@master")
    assert action.slug == "snyk/actions"


def test_parse_uses_rejects_local_and_docker_refs():
    assert _parse_uses("./.github/actions/local") is None
    assert _parse_uses("docker://alpine:3.19") is None


def test_sha_pinning_is_detected():
    assert _parse_uses("actions/checkout@" + "a" * 40).is_sha_pinned
    assert not _parse_uses("actions/checkout@v4").is_sha_pinned


# ---------- step extraction ----------


WORKFLOW_WITH_ENV = """
on: pull_request
jobs:
  scan:
    name: Security Scan
    env:
      JOB_LEVEL: job-value
    steps:
      - name: Checkout
        uses: actions/checkout@v4
      - name: Trivy
        uses: aquasecurity/trivy-action@0.20.0
        with:
          scan-type: config
      - run: echo hello
        env:
          STEP_LEVEL: step-value
"""


def test_steps_carry_job_and_workflow_location():
    steps = _wf(WORKFLOW_WITH_ENV).steps()
    assert len(steps) == 3
    assert steps[0].job_id == "scan"
    assert steps[0].location == ".github/workflows/ci.yml (job `scan`)"


def test_searchable_text_includes_uses_with_and_env():
    steps = _wf(WORKFLOW_WITH_ENV).steps()
    trivy = steps[1]
    assert "aquasecurity/trivy-action" in trivy.searchable_text
    assert "config" in trivy.searchable_text, "with: values must be searchable"
    assert "job-value" in trivy.searchable_text, "job-level env must be inherited"
    assert "step-value" in steps[2].searchable_text


def test_job_display_name_prefers_the_name_field():
    """A job's status-check context is its `name:`, which is what V3.7.23 matches against."""
    assert _wf(WORKFLOW_WITH_ENV).job_display_names() == {"scan": "Security Scan"}


def test_job_display_name_falls_back_to_the_job_id():
    assert _wf("on: push\njobs:\n  lint:\n    steps: []\n").job_display_names() == {"lint": "lint"}


# ---------- index behavior ----------


def test_find_tool_can_scope_to_a_trigger():
    index = WorkflowIndex(
        [
            _wf("on: schedule\njobs:\n  l:\n    steps:\n      - run: ruff check .\n", "nightly.yml"),
            _wf("on: pull_request\njobs:\n  b:\n    steps:\n      - run: make build\n", "pr.yml"),
        ],
        [],
    )
    assert len(index.find_tool(("ruff check",))) == 1
    assert index.find_tool(("ruff check",), trigger="pull_request") == []


def test_unparseable_workflows_are_tracked_not_dropped(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/.github/workflows": (
                200,
                [
                    {"name": "ok.yml", "path": ".github/workflows/ok.yml"},
                    {"name": "broken.yml", "path": ".github/workflows/broken.yml"},
                ],
            ),
            "/repos/acme/widgets/contents/.github/workflows/ok.yml": (200, _b64("on: push\njobs: {}\n")),
            "/repos/acme/widgets/contents/.github/workflows/broken.yml": (200, _b64("{{ not: valid: yaml")),
        }
    )
    index = WorkflowIndex.build(client, "acme", "widgets")
    assert len(index.workflows) == 1
    assert index.unparseable == [".github/workflows/broken.yml"]
    assert not index.is_empty, "a repo with an unreadable workflow is not a repo with no workflows"


def test_non_yaml_files_in_the_workflows_dir_are_ignored(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/.github/workflows": (
                200,
                [{"name": "README.md", "path": ".github/workflows/README.md"}],
            )
        }
    )
    assert WorkflowIndex.build(client, "acme", "widgets").is_empty


def test_index_is_fetched_once_and_shared_across_checks(fake_client_factory):
    """The point of this layer: two checks needing workflows cost one fetch."""
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/.github/workflows": (
                200,
                [{"name": "ci.yml", "path": ".github/workflows/ci.yml"}],
            ),
            "/repos/acme/widgets/contents/.github/workflows/ci.yml": (
                200,
                _b64("on: pull_request\njobs:\n  b:\n    steps:\n      - run: npm ci\n"),
            ),
        }
    )
    ctx = {"owner": "acme", "repo": "widgets"}
    workflow_inspection.check_v3_1_6_unsafe_interpolation(client, ctx)
    workflow_inspection.check_v3_1_7_lockfile_exact_install(client, ctx)

    listing_calls = [path for path, _ in client.calls if path.endswith("/contents/.github/workflows")]
    assert len(listing_calls) == 1, f"workflows listed {len(listing_calls)} times; index is not being reused"


# ---------- repo tree ----------


def test_repo_tree_matches_by_suffix_and_basename():
    tree = RepoTree(["infra/main.tf", "app/Dockerfile", "src/app.py", "docs/readme.md"], truncated=False)
    assert tree.matching(suffixes=(".tf",)) == ["infra/main.tf"]
    assert tree.matching(names=("Dockerfile",)) == ["app/Dockerfile"]
    assert len(tree.matching(suffixes=(".tf",), names=("Dockerfile",))) == 2


def test_repo_tree_ignores_directories(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/git/trees/main": (
                200,
                {"tree": [{"path": "infra", "type": "tree"}, {"path": "infra/main.tf", "type": "blob"}]},
            )
        }
    )
    tree = RepoTree.build(client, "acme", "widgets", "main")
    assert tree.paths == ["infra/main.tf"]


def test_repo_tree_records_truncation(fake_client_factory):
    """A truncated listing can prove a file exists but never that one is absent."""
    client = fake_client_factory(
        {"/repos/acme/widgets/git/trees/main": (200, {"tree": [], "truncated": True})}
    )
    assert RepoTree.build(client, "acme", "widgets", "main").truncated
