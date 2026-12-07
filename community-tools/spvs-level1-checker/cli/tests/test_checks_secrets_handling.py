"""Tests for the credential-hygiene checks."""

from __future__ import annotations

import base64

from spvs_check.checks import secrets_handling


def _b64(text: str) -> dict:
    return {"encoding": "base64", "content": base64.b64encode(text.encode()).decode()}


WORKFLOWS_PATH = "/repos/acme/widgets/contents/.github/workflows"
GITIGNORE_PATH = "/repos/acme/widgets/contents/.gitignore"
SECRETS_PATH = "/repos/acme/widgets/actions/secrets"
ENVIRONMENTS_PATH = "/repos/acme/widgets/environments"


def _ctx():
    return {"owner": "acme", "repo": "widgets", "default_branch": "main"}


def _with_workflow(text: str) -> dict:
    return {
        WORKFLOWS_PATH: (200, [{"name": "ci.yml", "path": ".github/workflows/ci.yml"}]),
        f"{WORKFLOWS_PATH}/ci.yml": (200, _b64(text)),
    }


FULL_GITIGNORE = """
# dependencies
node_modules/
.env
.env.*
*.pem
*.key
id_rsa
*.p12
.aws/
"""


# ---------- V1.8.2 ignore file coverage ----------


def test_comprehensive_gitignore_passes(fake_client_factory):
    client = fake_client_factory({GITIGNORE_PATH: (200, _b64(FULL_GITIGNORE))})
    result = secrets_handling.check_v1_8_2_ignore_file_coverage(client, _ctx())
    assert result["status"] == "pass"


def test_missing_gitignore_fails(fake_client_factory):
    client = fake_client_factory({GITIGNORE_PATH: (404, None)})
    result = secrets_handling.check_v1_8_2_ignore_file_coverage(client, _ctx())
    assert result["status"] == "fail"
    assert "No .gitignore found" in result["evidence"]


def test_partial_gitignore_needs_review_and_names_the_gaps(fake_client_factory):
    client = fake_client_factory({GITIGNORE_PATH: (200, _b64("node_modules/\n.env\n"))})
    result = secrets_handling.check_v1_8_2_ignore_file_coverage(client, _ctx())
    assert result["status"] == "needs_review"
    assert "private keys" in result["evidence"]


def test_commented_out_patterns_do_not_count_as_coverage(fake_client_factory):
    """A commented pattern excludes nothing; treating it as coverage would be a false pass."""
    client = fake_client_factory({GITIGNORE_PATH: (200, _b64("# .env\n# *.pem\nnode_modules/\n"))})
    result = secrets_handling.check_v1_8_2_ignore_file_coverage(client, _ctx())
    assert result["status"] == "fail"


# ---------- V3.4.1 secrets manager ----------


def test_secret_store_references_are_recognized(fake_client_factory):
    client = fake_client_factory(
        _with_workflow(
            "on: push\njobs:\n  d:\n    steps:\n"
            "      - run: deploy.sh\n        env:\n          API_KEY: ${{ secrets.API_KEY }}\n"
        )
    )
    result = secrets_handling.check_v3_4_1_secrets_manager(client, _ctx())
    assert result["status"] == "needs_review"
    assert "API_KEY" in result["evidence"]


def test_oidc_login_action_is_recognized(fake_client_factory):
    client = fake_client_factory(
        _with_workflow(
            "on: push\njobs:\n  d:\n    steps:\n      - uses: aws-actions/configure-aws-credentials@v4\n"
        )
    )
    result = secrets_handling.check_v3_4_1_secrets_manager(client, _ctx())
    assert "OIDC" in result["evidence"]


def test_no_credential_signals_is_low_confidence(fake_client_factory):
    client = fake_client_factory(_with_workflow("on: push\njobs:\n  b:\n    steps:\n      - run: make\n"))
    result = secrets_handling.check_v3_4_1_secrets_manager(client, _ctx())
    assert result["status"] == "needs_review"
    assert result["confidence"] == "low"


def test_secrets_manager_check_never_returns_a_hard_pass(fake_client_factory):
    """It can show credentials come from a store; it cannot prove none are hardcoded."""
    client = fake_client_factory(
        _with_workflow("on: push\njobs:\n  d:\n    steps:\n      - run: echo ${{ secrets.TOKEN }} > /dev/null\n")
    )
    assert secrets_handling.check_v3_4_1_secrets_manager(client, _ctx())["status"] == "needs_review"


# ---------- V3.4.2 secret visibility ----------


def test_repo_level_secrets_are_flagged_for_review(fake_client_factory):
    client = fake_client_factory(
        {
            SECRETS_PATH: (200, {"total_count": 2, "secrets": [{"name": "DEPLOY_KEY"}, {"name": "NPM_TOKEN"}]}),
            ENVIRONMENTS_PATH: (200, {"environments": [{"name": "production"}]}),
        }
    )
    result = secrets_handling.check_v3_4_2_secret_visibility(client, _ctx())
    assert result["status"] == "needs_review"
    assert "DEPLOY_KEY" in result["evidence"]
    assert "production" in result["evidence"]


def test_no_repo_secrets_is_skipped(fake_client_factory):
    client = fake_client_factory({SECRETS_PATH: (200, {"total_count": 0, "secrets": []})})
    assert secrets_handling.check_v3_4_2_secret_visibility(client, _ctx())["status"] == "skipped"


def test_secrets_forbidden_is_skipped(fake_client_factory):
    client = fake_client_factory({SECRETS_PATH: (403, None)})
    assert secrets_handling.check_v3_4_2_secret_visibility(client, _ctx())["status"] == "skipped"


def test_only_secret_names_ever_appear_in_evidence(fake_client_factory):
    """The API returns no values; this asserts the check never invents a path to one."""
    client = fake_client_factory(
        {
            SECRETS_PATH: (200, {"secrets": [{"name": "DEPLOY_KEY", "created_at": "2026-01-01T00:00:00Z"}]}),
            ENVIRONMENTS_PATH: (404, None),
        }
    )
    result = secrets_handling.check_v3_4_2_secret_visibility(client, _ctx())
    assert "DEPLOY_KEY" in result["evidence"]
    assert "2026-01-01" not in result["evidence"]


# ---------- V3.4.3 secret masking ----------


def test_echoing_a_secret_is_flagged(fake_client_factory):
    client = fake_client_factory(
        _with_workflow("on: push\njobs:\n  d:\n    steps:\n      - run: echo ${{ secrets.TOKEN }}\n")
    )
    result = secrets_handling.check_v3_4_3_secret_masking(client, _ctx())
    assert result["status"] == "needs_review"
    assert "masking is" in result["evidence"]


def test_using_a_secret_without_printing_it_passes(fake_client_factory):
    client = fake_client_factory(
        _with_workflow(
            "on: push\njobs:\n  d:\n    steps:\n"
            "      - run: curl -H \"Authorization: $TOKEN\" https://example.com\n"
            "        env:\n          TOKEN: ${{ secrets.TOKEN }}\n"
        )
    )
    assert secrets_handling.check_v3_4_3_secret_masking(client, _ctx())["status"] == "pass"


def test_masking_check_reports_its_own_blind_spot(fake_client_factory):
    """It reads workflow YAML, not what a called script does with the value."""
    client = fake_client_factory(_with_workflow("on: push\njobs:\n  b:\n    steps:\n      - run: ./deploy.sh\n"))
    result = secrets_handling.check_v3_4_3_secret_masking(client, _ctx())
    assert result["status"] == "pass"
    assert "not what a called script does" in result["evidence"]


def test_no_workflows_is_skipped(fake_client_factory):
    client = fake_client_factory({WORKFLOWS_PATH: (404, None)})
    assert secrets_handling.check_v3_4_3_secret_masking(client, _ctx())["status"] == "skipped"
