"""Checks for the Release (CD*) stage."""

from __future__ import annotations


def check_v4_5_4_human_approval_gate(client, ctx: dict) -> dict:
    """V4.5.4 Human Approval Gate for Agent-Triggered Deployment, via environment `required_reviewers` rules."""
    owner, repo = ctx["owner"], ctx["repo"]
    status, body = client.get(f"/repos/{owner}/{repo}/environments")
    if status == 404:
        return {"status": "fail", "confidence": "high", "evidence": "No deployment environments configured."}
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "GET .../environments returned 403; token lacks access to environment settings.",
        }
    if status != 200 or body is None:
        return {"status": "error", "confidence": "high", "evidence": f"GET .../environments returned {status}."}

    environments = body.get("environments") or []
    gated, ungated = [], []
    for env in environments:
        rules = env.get("protection_rules") or []
        if any(r.get("type") == "required_reviewers" for r in rules):
            gated.append(env["name"])
        else:
            ungated.append(env["name"])

    if not environments:
        return {"status": "fail", "confidence": "high", "evidence": "No deployment environments configured."}
    if ungated:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"Environment(s) without a required_reviewers protection rule: {', '.join(ungated)}. "
            f"Gated environment(s): {', '.join(gated) or 'none'}.",
        }
    return {
        "status": "pass",
        "confidence": "high",
        "evidence": f"All environment(s) require reviewer approval: {', '.join(gated)}.",
    }


def check_v4_9_1_prompt_version_control(client, ctx: dict) -> dict:
    """V4.9.1 System Prompt Version Control and Review -- lower-confidence by nature: commit
    history existing is only circumstantial evidence of an actual review process.
    """
    owner, repo = ctx["owner"], ctx["repo"]
    prompt_path = ctx.get("prompt_path")
    if not prompt_path:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "No --prompt-path supplied; this control only applies if system prompts are committed "
            "to this repo as files.",
        }
    status, body = client.get(f"/repos/{owner}/{repo}/commits", params={"path": prompt_path})
    if status == 404 or status != 200 or not body:
        return {
            "status": "fail",
            "confidence": "medium",
            "evidence": f"No commit history found for prompt-path={prompt_path!r}.",
        }
    return {
        "status": "needs_review",
        "confidence": "medium",
        "evidence": f"Found {len(body)} commit(s) touching {prompt_path!r}. Confirm these went through the same "
        "PR review process as code, and that history hasn't been force-pushed away.",
    }
