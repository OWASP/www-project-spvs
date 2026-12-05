import json
from pathlib import Path

from spvs_check.checks import repo_security

FIXTURES = Path(__file__).parent / "fixtures"


def _load(name: str):
    return json.loads((FIXTURES / name).read_text())


def test_secret_scanning_enabled_passes(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets": (200, _load("repo_security_enabled.json"))})
    result = repo_security.check_v2_5_1_secret_scanning_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_secret_scanning_disabled_fails(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets": (200, _load("repo_security_disabled.json"))})
    result = repo_security.check_v2_5_1_secret_scanning_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"


def test_secrets_detection_requires_push_protection(fake_client_factory):
    body = _load("repo_security_enabled.json")
    body["security_and_analysis"]["secret_scanning_push_protection"]["status"] = "disabled"
    client = fake_client_factory({"/repos/acme/widgets": (200, body)})
    result = repo_security.check_v3_7_7_secrets_detection_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"
    assert "push_protection" in result["evidence"]


def test_branch_protection_with_required_reviews_passes(fake_client_factory):
    client = fake_client_factory(
        {"/repos/acme/widgets/branches/main/protection": (200, _load("branch_protection_with_reviews.json"))}
    )
    ctx = {"owner": "acme", "repo": "widgets", "default_branch": "main"}
    result = repo_security.check_v3_7_17_branch_protection(client, ctx)
    assert result["status"] == "pass"


def test_branch_protection_missing_fails(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/branches/main/protection": (404, None)})
    ctx = {"owner": "acme", "repo": "widgets", "default_branch": "main"}
    result = repo_security.check_v3_7_17_branch_protection(client, ctx)
    assert result["status"] == "fail"


def test_tag_protection_enabled_passes(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/tags/protection": (200, _load("tags_protection_enabled.json"))})
    result = repo_security.check_v3_13_7_immutable_release_tags(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_tag_protection_empty_fails(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/tags/protection": (200, [])})
    result = repo_security.check_v3_13_7_immutable_release_tags(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"


def test_dependency_scanning_enabled_on_204(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/vulnerability-alerts": (204, None)})
    result = repo_security.check_v3_7_4_dependency_scanning_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_dependency_scanning_disabled_on_404(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/vulnerability-alerts": (404, None)})
    result = repo_security.check_v3_7_4_dependency_scanning_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"


def test_code_scanning_enabled_with_analyses(fake_client_factory):
    client = fake_client_factory(
        {
            "/repos/acme/widgets/code-scanning/analyses": (
                200,
                [{"tool": {"name": "CodeQL"}, "created_at": "2026-01-01T00:00:00Z"}],
            )
        }
    )
    result = repo_security.check_v3_7_1_code_scanning_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_code_scanning_404_fails(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/code-scanning/analyses": (404, None)})
    result = repo_security.check_v3_7_1_code_scanning_enabled(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"
