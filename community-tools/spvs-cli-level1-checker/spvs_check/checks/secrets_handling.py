"""Checks for how a repo and its pipeline handle credentials.

Covers the SPVS Credential Hygiene controls that are visible from a repo's
own configuration: ignore-file coverage, whether the pipeline sources
credentials from a secret store, who can see those secrets, and whether
any step risks printing one into the log.

**This module never reads a secret value, and must not be changed to.**
GitHub's secrets API returns names and metadata only -- there is no
endpoint that returns a value, by design. A checker that needed plaintext
secrets to verify secret handling would be a worse problem than the one it
was measuring.
"""

from __future__ import annotations

import re

from spvs_check.workflow_analysis import get_file_text, get_workflow_index

# Patterns a version-control ignore file is expected to cover. Each entry
# is (label, matchers): a line matching any matcher counts as covering it.
SENSITIVE_IGNORE_PATTERNS = (
    ("environment files (.env)", (".env",)),
    ("private keys (*.pem/*.key)", (".pem", ".key")),
    ("SSH keys (id_rsa)", ("id_rsa", "id_ed25519", ".ssh")),
    ("keystores (*.p12/*.pfx/*.jks)", (".p12", ".pfx", ".jks", ".keystore")),
    ("cloud credentials", ("credentials", ".aws", ".gcloud", "gcloud", "azureProfile", "service-account")),
)

# `${{ secrets.NAME }}` -- how a workflow pulls a value out of the store.
_SECRETS_EXPR_RE = re.compile(r"\$\{\{\s*secrets\.([A-Za-z_][A-Za-z0-9_]*)\s*\}\}")

# A step that writes a secret expression to stdout. GitHub masks registered
# secret values in logs, so this is a risk of *defeating* that masking
# (via transformation, base64, or splitting) rather than a guaranteed leak.
_ECHOES_SECRET_RE = re.compile(
    r"(?:echo|print|printf|cat|console\.log|write-host)\b[^\n]*\$\{\{\s*secrets\.",
    re.IGNORECASE,
)

# Actions that obtain short-lived cloud credentials via OIDC rather than a
# long-lived stored secret -- the stronger answer to V3.4.1.
OIDC_LOGIN_ACTIONS = (
    "aws-actions/configure-aws-credentials",
    "google-github-actions/auth",
    "azure/login",
    "hashicorp/vault-action",
    "hashicorp/setup-terraform",
    "aws-actions/amazon-ecr-login",
)

SECRET_MANAGER_TOOLS = (
    "hashicorp/vault-action", "vault read", "aws secretsmanager", "gcloud secrets",
    "az keyvault", "1password/load-secrets-action", "op read", "bitwarden/sm-action",
    "doppler", "infisical",
)


def check_v1_8_2_ignore_file_coverage(client, ctx: dict) -> dict:
    """V1.8.2 Ignore File Coverage for Sensitive Content."""
    gitignore = get_file_text(client, ctx, ".gitignore")
    if gitignore is None:
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": "No .gitignore found at the repository root; nothing excludes sensitive files from commits.",
        }

    # Comments are not rules -- a commented-out pattern excludes nothing.
    active_lines = [
        line.strip().lower()
        for line in gitignore.splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    haystack = "\n".join(active_lines)

    covered, missing = [], []
    for label, matchers in SENSITIVE_IGNORE_PATTERNS:
        if any(matcher.lower() in haystack for matcher in matchers):
            covered.append(label)
        else:
            missing.append(label)

    if not missing:
        return {
            "status": "pass",
            "confidence": "medium",
            "evidence": f".gitignore covers all checked sensitive categories: {', '.join(covered)}.",
        }
    if covered:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f".gitignore covers {', '.join(covered)} but has no pattern for: {', '.join(missing)}. "
            "Confirm these are handled elsewhere (a global ignore file or an org template).",
        }
    return {
        "status": "fail",
        "confidence": "medium",
        "evidence": f".gitignore exists but matches none of the checked sensitive categories: "
        f"{', '.join(missing)}.",
    }


def check_v3_4_1_secrets_manager(client, ctx: dict) -> dict:
    """V3.4.1 Secrets Manager or Built-In Credential Store.

    Always needs_review: this can show that credentials *are* sourced from
    the store, and can flag env values that look hardcoded, but it cannot
    prove no credential is hardcoded anywhere in the pipeline. A clean scan
    is the absence of one signal, not the presence of a guarantee.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "No .github/workflows/*.yml files found; there is no pipeline to inspect.",
        }

    secret_refs, oidc_steps, manager_steps = set(), [], []
    for step in index.steps():
        secret_refs.update(_SECRETS_EXPR_RE.findall(step.searchable_text))
        if step.action and step.action.slug.lower() in OIDC_LOGIN_ACTIONS:
            oidc_steps.append(step)
        if any(tool in step.searchable_text.lower() for tool in SECRET_MANAGER_TOOLS):
            manager_steps.append(step)

    signals = []
    if secret_refs:
        # Names only. Values are never fetched, logged, or reported.
        shown = ", ".join(sorted(secret_refs)[:8])
        signals.append(f"{len(secret_refs)} secret(s) referenced from the built-in store ({shown})")
    if oidc_steps:
        slugs = sorted({step.action.slug for step in oidc_steps if step.action})
        signals.append(f"OIDC/short-lived credential actions in use ({', '.join(slugs)})")
    if manager_steps:
        signals.append(f"external secrets manager referenced at {manager_steps[0].location}")

    if signals:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"Pipeline sources credentials from a managed store: {'; '.join(signals)}. "
            "Confirm no credential is hardcoded in a script, container image, or config file this "
            "check does not read.",
        }
    return {
        "status": "needs_review",
        "confidence": "low",
        "evidence": f"No `${{{{ secrets.* }}}}` references, OIDC login actions, or secrets-manager calls found "
        f"across {len(index.workflows)} workflow file(s). Either this pipeline needs no credentials, or it "
        "obtains them some other way — confirm by hand.",
    }


def check_v3_4_2_secret_visibility(client, ctx: dict) -> dict:
    """V3.4.2 Restricted Visibility of Pipeline Secrets.

    Reads secret *names* and visibility metadata. The GitHub API has no
    endpoint that returns a secret's value, which is why this check can
    exist at all -- see this module's docstring.
    """
    owner, repo = ctx["owner"], ctx["repo"]
    status, body = client.get(f"/repos/{owner}/{repo}/actions/secrets")
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "GET .../actions/secrets returned 403; token lacks admin access on this repo.",
        }
    if status != 200 or not isinstance(body, dict):
        return {
            "status": "error",
            "confidence": "high",
            "evidence": f"GET .../actions/secrets returned {status}.",
        }

    repo_secrets = body.get("secrets") or []
    if not repo_secrets:
        return {
            "status": "skipped",
            "confidence": "medium",
            "evidence": "No repository-level Actions secrets configured; there is nothing to restrict here. "
            "Org-level or environment secrets are not covered by this check.",
        }

    # Environment secrets inherit that environment's protection rules, so
    # they are the more restricted placement. Worth surfacing the split.
    env_status, env_body = client.get(f"/repos/{owner}/{repo}/environments")
    environments = []
    if env_status == 200 and isinstance(env_body, dict):
        environments = [env.get("name") for env in env_body.get("environments") or []]

    names = ", ".join(sorted(secret["name"] for secret in repo_secrets)[:10])
    return {
        "status": "needs_review",
        "confidence": "medium",
        "evidence": (
            f"{len(repo_secrets)} repository-level secret(s) configured ({names}), readable by any workflow "
            f"in this repo and by anyone with admin access. "
            f"{len(environments)} protected environment(s) configured ({', '.join(filter(None, environments)) or 'none'}). "
            "Confirm that secrets needing tighter control live in a protected environment rather than at repo level."
        ),
    }


def check_v3_4_3_secret_masking(client, ctx: dict) -> dict:
    """V3.4.3 Secret Masking in Pipeline Logs -- flags steps that print a secret.

    GitHub masks registered secret values in logs automatically, so a step
    that echoes one is usually redacted. It is still worth flagging: masking
    is defeated by transforming the value first (base64, jq, string
    slicing), and a step whose whole purpose is printing a secret is a
    design smell regardless of whether this particular log was scrubbed.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "No .github/workflows/*.yml files found; there are no pipeline logs to assess.",
        }

    flagged = [step for step in index.steps() if step.run and _ECHOES_SECRET_RE.search(step.run)]
    if flagged:
        locations = sorted({step.location for step in flagged})
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": (
                f"{len(flagged)} step(s) write a `secrets.*` expression to stdout: {', '.join(locations[:5])}"
                f"{'...' if len(locations) > 5 else ''}. GitHub masks registered values, but masking is "
                "defeated by transforming the secret first — confirm these steps need the value at all."
            ),
        }
    return {
        "status": "pass",
        "confidence": "medium",
        "evidence": f"No step in {len(index.workflows)} workflow file(s) writes a `secrets.*` expression "
        "to stdout. Note this checks workflow YAML only, not what a called script does with the value.",
    }
