"""Checks that require an org-admin-scoped token (ctx["org"] must be set)."""

from __future__ import annotations


def check_v1_3_6_org_mfa_required(client, ctx: dict) -> dict:
    """V1.3.6 MFA on the Version Control System, read from the org's 2FA-requirement setting."""
    org = ctx.get("org")
    if not org:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "No --org supplied; this control requires an org-admin-scoped token.",
        }
    status, body = client.get(f"/orgs/{org}")
    if status == 403 or status == 404:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": f"GET /orgs/{org} returned {status}; token lacks org-admin access.",
        }
    if status != 200 or body is None:
        return {"status": "error", "confidence": "high", "evidence": f"GET /orgs/{org} returned {status}."}
    required = body.get("two_factor_requirement_enabled")
    if required is True:
        return {
            "status": "pass",
            "confidence": "high",
            "evidence": "Org setting two_factor_requirement_enabled=true.",
        }
    return {
        "status": "fail",
        "confidence": "high",
        "evidence": f"Org setting two_factor_requirement_enabled={required!r}.",
    }


def check_v1_3_12_default_workflow_permissions(client, ctx: dict) -> dict:
    """V1.3.12 Read-Only Default Workflow Permissions -- the least-privilege default for GITHUB_TOKEN."""
    owner, repo = ctx["owner"], ctx["repo"]
    status, body = client.get(f"/repos/{owner}/{repo}/actions/permissions/workflow")
    if status == 403 or status == 404:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": f"GET .../actions/permissions/workflow returned {status}; token lacks admin access on this repo.",
        }
    if status != 200 or body is None:
        return {
            "status": "error",
            "confidence": "high",
            "evidence": f"GET .../actions/permissions/workflow returned {status}.",
        }
    perms = body.get("default_workflow_permissions")
    if perms == "read":
        return {"status": "pass", "confidence": "high", "evidence": "default_workflow_permissions=read."}
    return {
        "status": "fail",
        "confidence": "high",
        "evidence": f"default_workflow_permissions={perms!r} (expected 'read').",
    }


def check_v1_8_1_rbac_in_version_control(client, ctx: dict) -> dict:
    """V1.8.1 RBAC in Version Control -- always needs_review: the API can list who has admin,
    but only a human knows whether that matches the org's intended role matrix.
    """
    owner, repo = ctx["owner"], ctx["repo"]
    collaborators = client.get_all_pages(f"/repos/{owner}/{repo}/collaborators", params={"affiliation": "direct"})
    if not collaborators:
        status, _ = client.get(f"/repos/{owner}/{repo}/collaborators")
        if status in (403, 404):
            return {
                "status": "skipped",
                "confidence": "high",
                "evidence": f"GET .../collaborators returned {status}; token lacks admin access on this repo.",
            }
    admins = [
        c["login"] for c in collaborators if c.get("permissions", {}).get("admin") or c.get("role_name") == "admin"
    ]
    return {
        "status": "needs_review",
        "confidence": "medium",
        "evidence": (
            f"Found {len(collaborators)} direct collaborator(s), {len(admins)} with admin "
            f"permission ({', '.join(admins) or 'none'}). Confirm this matches your documented "
            "role matrix; this tool cannot know your intended RBAC design."
        ),
    }
