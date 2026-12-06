import base64

from spvs_check.checks import workflow_inspection


def _b64(text: str) -> dict:
    return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


UNSAFE_WORKFLOW = """
on: pull_request
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: echo "${{ github.event.pull_request.title }}"
"""

SAFE_WORKFLOW = """
on: push
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - run: npm ci
"""


def test_unsafe_interpolation_detected(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/.github/workflows": (200, [{"name": "ci.yml", "path": ".github/workflows/ci.yml"}]),
            "/repos/acme/widgets/contents/.github/workflows/ci.yml": (200, _b64(UNSAFE_WORKFLOW)),
        }
    )
    result = workflow_inspection.check_v3_1_6_unsafe_interpolation(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "needs_review"
    assert "ci.yml" in result["evidence"]


def test_no_workflows_found_is_skipped(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/contents/.github/workflows": (404, None)})
    result = workflow_inspection.check_v3_1_6_unsafe_interpolation(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "skipped"


def test_lockfile_exact_install_detected(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/.github/workflows": (200, [{"name": "ci.yml", "path": ".github/workflows/ci.yml"}]),
            "/repos/acme/widgets/contents/.github/workflows/ci.yml": (200, _b64(SAFE_WORKFLOW)),
        }
    )
    result = workflow_inspection.check_v3_1_7_lockfile_exact_install(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_dependency_pinning_flags_unpinned_requirements(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/package.json": (404, None),
            "/repos/acme/widgets/contents/requirements.txt": (200, _b64("requests>=2.0\nflask==2.0.0\n")),
        }
    )
    result = workflow_inspection.check_v2_6_3_dependency_pinning(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "needs_review"
    assert "requests>=2.0" in str(result["evidence"])


def test_dependency_pinning_passes_when_fully_pinned(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/package.json": (404, None),
            "/repos/acme/widgets/contents/requirements.txt": (200, _b64("flask==2.0.0\n")),
        }
    )
    result = workflow_inspection.check_v2_6_3_dependency_pinning(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_dependency_pinning_skipped_with_no_manifest(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/contents/package.json": (404, None),
            "/repos/acme/widgets/contents/requirements.txt": (404, None),
        }
    )
    result = workflow_inspection.check_v2_6_3_dependency_pinning(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "skipped"
