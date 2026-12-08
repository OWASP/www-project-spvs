"""Checks for the security/quality scanners a pipeline is expected to run.

Covers the SPVS "Continuous Security Checks" controls that no single
GitHub API field answers: whether a linter, IaC scanner or DAST tool
actually runs in CI, whether its findings gate a merge, and whether the
tool is on a current version.

Two deliberate design choices run through this module:

1. **A scanner that runs but doesn't gate is not the same as one that
   does.** V3.7.23 says lint findings are remediated *before merge*; a
   lint job that runs on every PR and is ignored satisfies nothing. So the
   checks that have a "before merge" clause cross-reference branch
   protection's required_status_checks rather than stopping at "the job
   exists".

2. **Absence of a tool is not always a failure.** A repo with no
   infrastructure-as-code in it cannot meaningfully fail an IaC-scanning
   control, so V3.7.10 looks at the repo's file tree first and reports
   `skipped` with the reason rather than a misleading `fail`.

Detection is signature-based: a step matches if its `uses:`, `run:`,
`name:`, `with:` or `env:` text mentions a known tool. That finds tools
invoked either as a marketplace action or as a shell command, and it will
miss a scanner wrapped in a bespoke script. A miss is reported as such --
these checks say what they looked for.
"""

from __future__ import annotations

from spvs_check.workflow_analysis import (
    get_branch_protection,
    get_latest_action_ref,
    get_repo_tree,
    get_workflow_index,
)

# ---------- tool signatures ----------
#
# Each entry is a case-insensitive substring matched against a step's
# searchable text. Keep action slugs ("owner/repo") distinct from command
# fragments ("ruff check") so both invocation styles are covered.

LINT_TOOLS = (
    "eslint", "ruff check", "ruff format", "flake8", "pylint", "golangci-lint", "rubocop",
    "cargo clippy", "github/super-linter", "biomejs/", "biome check", "prettier --check",
    "black --check", "stylelint", "shellcheck", "hadolint", "ktlint", "swiftlint",
    "checkstyle", "detekt", "reviewdog/",
)

IAC_SCANNERS = (
    "bridgecrewio/checkov", "checkov", "aquasecurity/tfsec", "tfsec",
    "aquasecurity/trivy-action", "trivy config", "tenable/terrascan", "terrascan",
    "checkmarx/kics", "kics", "snyk/actions/iac", "snyk iac",
    "cloudformation-guard", "cfn-lint", "cfn_nag", "datree",
)

DAST_TOOLS = (
    "zaproxy/action", "owasp zap", "zap-baseline", "zap-full-scan",
    "projectdiscovery/nuclei-action", "nuclei", "dastardly", "stackhawk", "arachni",
)

SAST_TOOLS = (
    "github/codeql-action", "codeql", "semgrep", "returntocorp/semgrep",
    "sonarsource/", "sonarqube", "snyk/actions/", "snyk code", "bandit",
    "securego/gosec", "gosec", "brakeman", "checkmarx", "veracode", "fortify",
)

SCA_TOOLS = (
    "actions/dependency-review-action", "snyk/actions", "snyk test",
    "aquasecurity/trivy-action", "trivy fs", "anchore/scan-action", "grype",
    "dependency-check", "ossf/scorecard-action", "osv-scanner", "renovate",
)

SECRETS_TOOLS = (
    "gitleaks/gitleaks-action", "gitleaks", "trufflesecurity/trufflehog", "trufflehog",
    "detect-secrets", "gitguardian/ggshield", "ggshield",
)

# Repo contents that mean "this project has infrastructure as code".
IAC_FILE_SUFFIXES = (".tf", ".tfvars", ".bicep", ".hcl")
IAC_FILE_NAMES = (
    "Dockerfile", "docker-compose.yml", "docker-compose.yaml",
    "serverless.yml", "serverless.yaml", "Chart.yaml", "kustomization.yaml",
    "template.yaml", "template.yml", "cloudformation.yaml", "cloudformation.yml",
)


def _no_workflows() -> dict:
    return {
        "status": "skipped",
        "confidence": "high",
        "evidence": "No .github/workflows/*.yml files found; there is no CI configuration to inspect.",
    }


def _describe(steps) -> str:
    """Render matched steps as 'path (job `id`)' locations, capped for readability."""
    locations = sorted({step.location for step in steps})
    shown = ", ".join(locations[:5])
    return f"{shown}{'...' if len(locations) > 5 else ''}"


# ---------- lint ----------


def check_v3_7_22_lint_in_ci(client, ctx: dict) -> dict:
    """V3.7.22 Lint Enforcement in CI -- a linter must run on every pull request.

    Scoped to pull_request-triggered workflows on purpose: a linter that
    only runs on a nightly schedule doesn't satisfy a control whose text is
    "on every pull request".
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return _no_workflows()

    pr_hits = index.find_tool(LINT_TOOLS, trigger="pull_request")
    if pr_hits:
        return {
            "status": "pass",
            "confidence": "medium",
            "evidence": f"Lint step(s) found in pull_request-triggered workflow(s): {_describe(pr_hits)}.",
        }

    any_hits = index.find_tool(LINT_TOOLS)
    if any_hits:
        return {
            "status": "fail",
            "confidence": "medium",
            "evidence": (
                f"Lint step(s) exist at {_describe(any_hits)} but none run on `pull_request`. "
                "This control requires linting on every pull request."
            ),
        }
    return {
        "status": "fail",
        "confidence": "low",
        "evidence": (
            f"No recognized linter found across {len(index.workflows)} workflow file(s). "
            "Detection is signature-based, so a linter invoked from a custom script would be missed — "
            "confirm by hand before treating this as definitive."
        ),
    }


def check_v3_7_23_lint_gates_merge(client, ctx: dict) -> dict:
    """V3.7.23 Lint Finding Remediation Before Merge -- the lint job must actually block.

    The distinction this check exists for: a lint job that runs on every PR
    and is never required is advisory. Only a job listed in the default
    branch's required_status_checks can stop a merge.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return _no_workflows()

    lint_steps = index.find_tool(LINT_TOOLS, trigger="pull_request")
    if not lint_steps:
        return {
            "status": "fail",
            "confidence": "medium",
            "evidence": "No lint job runs on pull_request, so lint findings cannot be gating merges (see V3.7.22).",
        }

    # The status-check context a job reports under is its `name:` if set,
    # otherwise its job id.
    lint_job_names = set()
    for workflow in index.workflows:
        display_names = workflow.job_display_names()
        for step in lint_steps:
            if step.workflow_path == workflow.path and step.job_id in display_names:
                lint_job_names.add(display_names[step.job_id])
                lint_job_names.add(step.job_id)

    status, body = get_branch_protection(client, ctx)
    if status == 403:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "Branch protection returned 403; token lacks admin access, so required status checks "
            "could not be read.",
        }
    if status == 404:
        return {
            "status": "fail",
            "confidence": "high",
            "evidence": f"Lint runs on pull_request ({_describe(lint_steps)}) but the default branch has no "
            "branch protection, so nothing requires it to pass before merge.",
        }
    if status != 200 or not isinstance(body, dict):
        return {
            "status": "error",
            "confidence": "high",
            "evidence": f"Could not read branch protection (HTTP {status}).",
        }

    required = body.get("required_status_checks") or {}
    contexts = set(required.get("contexts") or [])
    for check in required.get("checks") or []:
        if isinstance(check, dict) and check.get("context"):
            contexts.add(check["context"])

    matched = sorted(name for name in lint_job_names if name in contexts)
    if matched:
        return {
            "status": "pass",
            "confidence": "high",
            "evidence": f"Lint job(s) {', '.join(matched)} are required status checks on the default branch, "
            "so lint findings block merge.",
        }
    return {
        "status": "fail",
        "confidence": "medium",
        "evidence": (
            f"Lint runs on pull_request ({_describe(lint_steps)}) but no lint job appears in the default "
            f"branch's required status checks ({', '.join(sorted(contexts)) or 'none configured'}). "
            "Lint findings are advisory, not blocking."
        ),
    }


# ---------- IaC ----------


def check_v3_7_10_iac_scanning(client, ctx: dict) -> dict:
    """V3.7.10 IaC Security Scanning in CI -- scoped to repos that actually contain IaC.

    Checking the file tree first is what keeps this honest: a repo with no
    Terraform, Dockerfile or Helm chart in it has nothing for an IaC
    scanner to scan, and reporting `fail` there would be noise that trains
    people to ignore the report.
    """
    index = get_workflow_index(client, ctx)
    tree = get_repo_tree(client, ctx)
    iac_files = tree.matching(suffixes=IAC_FILE_SUFFIXES, names=IAC_FILE_NAMES)

    if not iac_files and not tree.truncated:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "No Infrastructure-as-Code files found in the repository (no .tf/.bicep/.hcl, "
            "Dockerfile, compose, Helm or CloudFormation templates), so this control does not apply.",
        }

    if index.is_empty:
        return _no_workflows()

    scope = f"{len(iac_files)} IaC file(s) present" if iac_files else "repo tree truncated, IaC presence unconfirmed"

    pr_hits = index.find_tool(IAC_SCANNERS, trigger="pull_request")
    if pr_hits:
        return {
            "status": "pass",
            "confidence": "medium",
            "evidence": f"{scope}; IaC scanner step(s) run on pull_request: {_describe(pr_hits)}.",
        }

    any_hits = index.find_tool(IAC_SCANNERS)
    if any_hits:
        return {
            "status": "fail",
            "confidence": "medium",
            "evidence": f"{scope}; IaC scanner found at {_describe(any_hits)} but not on `pull_request`. "
            "This control requires scanning every change before merge.",
        }
    return {
        "status": "fail",
        "confidence": "medium",
        "evidence": f"{scope}, but no recognized IaC security scanner (checkov, tfsec, trivy config, "
        f"terrascan, kics, snyk iac) runs in any of {len(index.workflows)} workflow file(s).",
    }


# ---------- DAST ----------


def check_v3_7_14_dast(client, ctx: dict) -> dict:
    """V3.7.14 Dynamic Application Security Testing -- detection only, never a hard pass.

    DAST is run against a deployed, running application. Whether that
    happened, against what environment, and whether the results were acted
    on are all outside what a repo's workflow files can show, so a hit here
    is a pointer for a human rather than a verdict.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return _no_workflows()

    hits = index.find_tool(DAST_TOOLS)
    if hits:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"Possible DAST tooling found at {_describe(hits)}. Confirm it runs against a "
            "deployed application rather than a static target, and that findings are triaged.",
        }
    return {
        "status": "needs_review",
        "confidence": "low",
        "evidence": f"No recognized DAST tool (OWASP ZAP, Nuclei, Dastardly, StackHawk) found in "
        f"{len(index.workflows)} workflow file(s). DAST is often run outside the repo's own CI — "
        "confirm whether it runs elsewhere before recording this as a gap.",
    }


# ---------- scanner version currency ----------


def _check_tool_currency(client, ctx: dict, tools: tuple[str, ...], label: str) -> dict:
    """Shared body for the four "tool version currency" controls.

    Compares each detected scanner action's pinned ref against the latest
    release of that action. Deliberately not a hard fail: "vendor-supported
    version, updated within an organization-defined timeframe" depends on a
    timeframe this tool doesn't know. It reports the comparison and lets a
    human apply their own policy.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return _no_workflows()

    steps = index.find_tool(tools)
    actions = {step.action for step in steps if step.action is not None}
    if not actions:
        if steps:
            return {
                "status": "needs_review",
                "confidence": "low",
                "evidence": f"{label} tooling found at {_describe(steps)}, but invoked as a shell command "
                "rather than a pinned action, so its version can't be read from the workflow. "
                "Confirm the installed version is vendor-supported.",
            }
        return {
            "status": "skipped",
            "confidence": "medium",
            "evidence": f"No recognized {label} tool found in {len(index.workflows)} workflow file(s); "
            "there is no version to assess.",
        }

    current, outdated, unknown = [], [], []
    for action in sorted(actions, key=lambda a: a.slug):
        latest = get_latest_action_ref(client, ctx, action.slug)
        if latest is None:
            unknown.append(f"{action.slug}@{action.ref}")
        elif action.is_sha_pinned:
            # A SHA pin is the right supply-chain answer but says nothing
            # about which release it points at, so it can't be compared.
            unknown.append(f"{action.slug}@{action.ref[:7]} (SHA-pinned; latest release {latest})")
        elif action.ref.lstrip("v") == latest.lstrip("v"):
            current.append(f"{action.slug}@{action.ref}")
        else:
            outdated.append(f"{action.slug}@{action.ref} (latest {latest})")

    if outdated:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"{label} tool(s) behind the latest release: {', '.join(outdated)}. "
            f"{'Current: ' + ', '.join(current) + '. ' if current else ''}"
            "Compare against your organization's defined update timeframe.",
        }
    if current:
        return {
            "status": "pass",
            "confidence": "medium",
            "evidence": f"{label} tool(s) pinned to the latest release: {', '.join(current)}.",
        }
    return {
        "status": "needs_review",
        "confidence": "low",
        "evidence": f"{label} tool version could not be compared: {', '.join(unknown)}.",
    }


def check_v3_7_2_sast_currency(client, ctx: dict) -> dict:
    """V3.7.2 CI First Party Scanning Tool Version Currency."""
    return _check_tool_currency(client, ctx, SAST_TOOLS, "First-party code scanning")


def check_v3_7_5_sca_currency(client, ctx: dict) -> dict:
    """V3.7.5 CI Dependency Scanning Tool Version Currency."""
    return _check_tool_currency(client, ctx, SCA_TOOLS, "Dependency scanning")


def check_v3_7_8_secrets_currency(client, ctx: dict) -> dict:
    """V3.7.8 CI Secrets Detection Tool Version Currency."""
    return _check_tool_currency(client, ctx, SECRETS_TOOLS, "Secrets detection")


def check_v3_7_11_iac_currency(client, ctx: dict) -> dict:
    """V3.7.11 CI IaC Scanning Tool Version Currency."""
    return _check_tool_currency(client, ctx, IAC_SCANNERS, "IaC scanning")
