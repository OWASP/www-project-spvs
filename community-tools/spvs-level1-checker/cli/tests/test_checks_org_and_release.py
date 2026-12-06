from spvs_check.checks import org_level, release_controls


def test_org_mfa_required_passes(fake_client_factory):
    client = fake_client_factory({"/orgs/acme": (200, {"two_factor_requirement_enabled": True})})
    result = org_level.check_v1_3_6_org_mfa_required(client, {"org": "acme"})
    assert result["status"] == "pass"


def test_org_mfa_required_fails(fake_client_factory):
    client = fake_client_factory({"/orgs/acme": (200, {"two_factor_requirement_enabled": False})})
    result = org_level.check_v1_3_6_org_mfa_required(client, {"org": "acme"})
    assert result["status"] == "fail"


def test_org_mfa_skipped_without_org(fake_client_factory):
    client = fake_client_factory({})
    result = org_level.check_v1_3_6_org_mfa_required(client, {"org": None})
    assert result["status"] == "skipped"


def test_default_workflow_permissions_read_passes(fake_client_factory):
    client = fake_client_factory(
        {"/repos/acme/widgets/actions/permissions/workflow": (200, {"default_workflow_permissions": "read"})}
    )
    result = org_level.check_v1_3_12_default_workflow_permissions(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_default_workflow_permissions_write_fails(fake_client_factory):
    client = fake_client_factory(
        {"/repos/acme/widgets/actions/permissions/workflow": (200, {"default_workflow_permissions": "write"})}
    )
    result = org_level.check_v1_3_12_default_workflow_permissions(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"


def test_rbac_reports_needs_review(fake_client_factory):
    collaborators = [
        {"login": "alice", "permissions": {"admin": True}},
        {"login": "bob", "permissions": {"admin": False}},
    ]
    client = fake_client_factory(pages={"/repos/acme/widgets/collaborators": collaborators})
    result = org_level.check_v1_8_1_rbac_in_version_control(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "needs_review"
    assert "alice" in result["evidence"]


def test_human_approval_gate_passes_when_all_environments_gated(fake_client_factory):
    body = {
        "environments": [
            {"name": "production", "protection_rules": [{"type": "required_reviewers"}]},
        ]
    }
    client = fake_client_factory({"/repos/acme/widgets/environments": (200, body)})
    result = release_controls.check_v4_5_4_human_approval_gate(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "pass"


def test_human_approval_gate_needs_review_when_ungated_env_exists(fake_client_factory):
    body = {
        "environments": [
            {"name": "staging", "protection_rules": []},
            {"name": "production", "protection_rules": [{"type": "required_reviewers"}]},
        ]
    }
    client = fake_client_factory({"/repos/acme/widgets/environments": (200, body)})
    result = release_controls.check_v4_5_4_human_approval_gate(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "needs_review"


def test_human_approval_gate_fails_with_no_environments(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/environments": (404, None)})
    result = release_controls.check_v4_5_4_human_approval_gate(client, {"owner": "acme", "repo": "widgets"})
    assert result["status"] == "fail"


def test_prompt_version_control_skipped_without_path(fake_client_factory):
    client = fake_client_factory({})
    result = release_controls.check_v4_9_1_prompt_version_control(client, {"owner": "acme", "repo": "widgets", "prompt_path": None})
    assert result["status"] == "skipped"


def test_prompt_version_control_fails_with_no_commits(fake_client_factory):
    client = fake_client_factory({"/repos/acme/widgets/commits": (404, None)})
    result = release_controls.check_v4_9_1_prompt_version_control(
        client, {"owner": "acme", "repo": "widgets", "prompt_path": "prompts/system.md"}
    )
    assert result["status"] == "fail"
