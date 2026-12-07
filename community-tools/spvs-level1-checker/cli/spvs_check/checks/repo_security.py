"""Checks backed by a single repo-level GitHub API field or endpoint.

Every check function here returns the same shape:
{"status": "pass"|"fail"|"needs_review"|"skipped"|"error", "confidence": "high"|"medium", "evidence": str}
-- "skipped" always means a permissions/scope problem with the caller's
token (403), not a judgment about the control itself.
"""

from __future__ import annotations

from spvs_check.workflow_analysis import get_branch_protection


def _get_repo(client, owner: str, repo: str):
    return client.get(f"/repos/{owner}/{repo}")


def check_v2_5_1_secret_scanning_enabled(client, ctx: dict) -> dict:
    """V2.5.1 No Hardcoded Credentials in Repositories -- secret scanning alone, no push protection required."""
    return _secret_scanning_status(client, ctx, include_push_protection=False)


def check_v3_7_7_secrets_detection_enabled(client, ctx: dict) -> dict:
    """V3.7.7 Secrets Detection Scanning in CI -- secret scanning AND push protection both required."""
    return _secret_scanning_status(client, ctx, include_push_protection=True)


def _secret_scanning_status(client, ctx: dict, include_push_protection: bool) -> dict:
    owner, repo = ctx["owner"], ctx["repo"]
    status, body = _get_repo(client, owner, repo)
    if status != 200 or body is None:
        return {"status": "error", "confidence": "high", "evidence": f"GET /repos/{owner}/{repo} returned {status}."}
    analysis = body.get("security_and_analysis") or {}
    scanning = (analysis.get("secret_scanning") or {}).get("status")
    push_protection = (analysis.get("secret_scanning_push_protection") or {}).get("status")
    if scanning != "enabled":
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": f"secret_scanning status={scanning!r} (private repos require GitHub Advanced Security).",
        }
    if include_push_protection and push_protection != "enabled":
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": f"secret_scanning enabled, but secret_scanning_push_protection status={push_protection!r}.",
        }
    evidence = "secret_scanning enabled"
    evidence += f", secret_scanning_push_protection={push_protection!r}" if include_push_protection else ""
    return {"status": "pass", "confidence": "high", "evidence": evidence + "."}


def check_v3_7_1_code_scanning_enabled(client, ctx: dict) -> dict:
    """V3.7.1 First Party Code Scanning in CI -- any analysis having run at all counts as enabled."""
    owner, repo = ctx["owner"], ctx["repo"]
    status, body = client.get(f"/repos/{owner}/{repo}/code-scanning/analyses", params={"per_page": 1})
    if status == 404:
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": "GET .../code-scanning/analyses returned 404; no code scanning analyses found.",
        }
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "GET .../code-scanning/analyses returned 403; token lacks code scanning access.",
        }
    if status != 200 or not body:
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": f"GET .../code-scanning/analyses returned {status} with no analyses.",
        }
    latest = body[0]
    return {
        "status": "pass",
        "confidence": "high",
        "evidence": f"Most recent code scanning analysis: tool={latest.get('tool', {}).get('name')!r}, "
        f"created_at={latest.get('created_at')!r}.",
    }


def check_v3_7_4_dependency_scanning_enabled(client, ctx: dict) -> dict:
    """V3.7.4 Dependency Scanning in CI -- this endpoint is boolean-by-status-code, not by body:
    204 means Dependabot alerts are on, 404 means they're off. There's no JSON payload either way.
    """
    owner, repo = ctx["owner"], ctx["repo"]
    status, _ = client.get(f"/repos/{owner}/{repo}/vulnerability-alerts")
    if status == 204:
        return {"status": "pass", "confidence": "high", "evidence": "Dependabot vulnerability alerts are enabled."}
    if status == 404:
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": "Dependabot vulnerability alerts are disabled (404 on vulnerability-alerts endpoint).",
        }
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "GET .../vulnerability-alerts returned 403; token lacks admin access on this repo.",
        }
    return {"status": "error", "confidence": "high", "evidence": f"GET .../vulnerability-alerts returned {status}."}


def check_v3_7_17_branch_protection(client, ctx: dict) -> dict:
    """V3.7.17 Branch Protection Rule Enforcement on the repo's default branch.

    Looks past `required_pull_request_reviews` at the settings that decide
    whether the rule can be walked around: force pushes and deletions
    rewrite history regardless of how many reviews were required, and
    `enforce_admins` is what stops the rule applying to everyone except the
    people most able to bypass it. A branch requiring two reviews while
    allowing force pushes is not a protected branch.
    """
    branch = ctx.get("default_branch")
    if not branch:
        return {"status": "error", "confidence": "high", "evidence": "Default branch unknown; could not resolve repo."}

    status, body = get_branch_protection(client, ctx)
    if status == 404:
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": f"No branch protection configured on default branch {branch!r}.",
        }
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "GET .../protection returned 403; token lacks admin access on this repo.",
        }
    if status != 200 or not isinstance(body, dict):
        return {"status": "error", "confidence": "high", "evidence": f"GET .../protection returned {status}."}

    required_reviews = body.get("required_pull_request_reviews")
    review_count = (required_reviews or {}).get("required_approving_review_count", 0)
    required_checks = body.get("required_status_checks") or {}
    contexts = list(required_checks.get("contexts") or [])
    contexts += [c["context"] for c in required_checks.get("checks") or [] if isinstance(c, dict) and c.get("context")]

    # These three default to permissive when absent from the payload.
    enforce_admins = bool((body.get("enforce_admins") or {}).get("enabled"))
    allow_force_pushes = bool((body.get("allow_force_pushes") or {}).get("enabled"))
    allow_deletions = bool((body.get("allow_deletions") or {}).get("enabled"))

    weaknesses = []
    if not required_reviews:
        weaknesses.append("pull request reviews are not required")
    if not contexts:
        weaknesses.append("no required status checks")
    if allow_force_pushes:
        weaknesses.append("force pushes are allowed, so history can be rewritten")
    if allow_deletions:
        weaknesses.append("branch deletion is allowed")
    if not enforce_admins:
        weaknesses.append("administrators are exempt (enforce_admins is off)")

    detail = (
        f"Branch protection on {branch!r}: {review_count} required review(s), "
        f"{len(contexts)} required status check(s)."
    )

    if not weaknesses:
        return {"status": "pass", "confidence": "high", "evidence": f"{detail} No bypass paths found."}
    if required_reviews and not allow_force_pushes and not allow_deletions:
        # Reviews required and history protected: the control's core intent
        # is met, with gaps worth naming rather than failing over.
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"{detail} Gaps: {'; '.join(weaknesses)}.",
        }
    return {
        "status": "fail",
        "confidence": "high",
        "evidence": f"{detail} Protection can be bypassed: {'; '.join(weaknesses)}.",
    }


def check_v3_13_7_immutable_release_tags(client, ctx: dict) -> dict:
    """V3.13.7 Immutable Release Tags and Version References -- any tag protection rule counts as a pass."""
    owner, repo = ctx["owner"], ctx["repo"]
    status, body = client.get(f"/repos/{owner}/{repo}/tags/protection")
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "GET .../tags/protection returned 403; token lacks admin access on this repo.",
        }
    if status != 200 or body is None:
        return {"status": "error", "confidence": "high", "evidence": f"GET .../tags/protection returned {status}."}
    if body:
        patterns = [t.get("pattern") for t in body]
        return {
            "status": "pass",
            "confidence": "high",
            "evidence": f"Tag protection rules exist for pattern(s): {', '.join(patterns)}.",
        }
    return {
        "status": "fail",
        "confidence": "medium",
        "evidence": "No tag protection rules configured; release tags can be deleted or moved.",
    }
