"""Heuristic checks that inspect workflow YAML / manifest file contents.

These never return a hard pass/fail on a clean scan -- the evidence is
circumstantial (pattern matches), so absence of a hit means "this pattern
found nothing", not "the workflow is safe". A hit is stronger than a miss,
and the confidence field says which you're looking at.

Workflow files are read through workflow_analysis.get_workflow_index(),
which fetches and parses them once per run for every check that needs them.
"""

from __future__ import annotations

import re

import yaml

from spvs_check.workflow_analysis import get_file_text, get_workflow_index

# Matches a GitHub Actions expression referencing an untrusted input
# (PR title/body, branch name, workflow_dispatch input) directly inside
# `${{ }}`. This is the classic script-injection pattern: when such an
# expression is substituted into a `run:` shell step verbatim, an attacker
# who controls that input controls what the shell executes.
_UNSAFE_INTERPOLATION_RE = re.compile(
    r"\$\{\{\s*(github\.event\.|github\.head_ref|inputs\.)[^}]*\}\}"
)
_LOCKFILE_INSTALL_HINTS = {
    "npm ci": "npm ci",
    "yarn install --frozen-lockfile": "yarn --frozen-lockfile",
    "poetry install --no-update": "poetry --no-update",
    "pip install -r": "pip install -r (lockfile-pinned requirements)",
}
_NON_EXACT_INSTALL_HINTS = ["npm install", "yarn add", "pip install "]


def check_v3_1_6_unsafe_interpolation(client, ctx: dict) -> dict:
    """V3.1.6 No Interpolation of External Text into Pipeline Commands.

    Heuristic by design: a clean scan is weak evidence (low confidence) --
    it only proves this particular regex found nothing, not that the
    workflow is safe. A hit is stronger (medium confidence) since it's a
    concrete pattern match pointing at specific files to review.

    Structural, not textual: it walks parsed `run:` step bodies, so `run:`
    appearing inside a comment or another string field can't produce a
    false positive.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return {"status": "skipped", "confidence": "high", "evidence": "No .github/workflows/*.yml files found."}

    flagged = sorted({
        step.workflow_path
        for step in index.steps()
        if step.run and _UNSAFE_INTERPOLATION_RE.search(step.run)
    })

    if flagged:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": (
                f"Found {len(flagged)} workflow file(s) with a `run:` step interpolating untrusted "
                f"expressions (github.event.*, github.head_ref, inputs.*) directly into shell text: "
                f"{', '.join(flagged[:10])}{'...' if len(flagged) > 10 else ''}. "
                "Pass these through `env:` and reference them as quoted shell variables instead."
            ),
        }
    return {
        "status": "needs_review",
        "confidence": "low",
        "evidence": f"Scanned {len(index.workflows)} workflow file(s); no obvious unsafe interpolation pattern "
        "matched. Manual review still recommended — this is a pattern heuristic, not a proof.",
    }


def check_v3_1_7_lockfile_exact_install(client, ctx: dict) -> dict:
    """V3.1.7 Lockfile-Exact Dependency Installation -- plain text search (not YAML-structured)
    since install commands appear as free-form shell text inside `run:` steps either way.
    """
    index = get_workflow_index(client, ctx)
    if index.is_empty:
        return {"status": "skipped", "confidence": "high", "evidence": "No .github/workflows/*.yml files found."}

    exact_hits, loose_hits = [], []
    for workflow in index.workflows:
        for hint in _LOCKFILE_INSTALL_HINTS:
            if hint in workflow.text:
                exact_hits.append((workflow.path, hint))
        for hint in _NON_EXACT_INSTALL_HINTS:
            if hint in workflow.text and "npm ci" not in workflow.text:
                loose_hits.append((workflow.path, hint))

    if exact_hits and not loose_hits:
        return {
            "status": "pass",
            "confidence": "medium",
            "evidence": f"Found lockfile-exact install command(s): {exact_hits}.",
        }
    if loose_hits:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"Found non-exact install command(s) that may not respect the lockfile: {loose_hits}.",
        }
    return {
        "status": "skipped",
        "confidence": "low",
        "evidence": "No recognizable package-manager install command found in scanned workflows.",
    }


def check_v2_6_3_dependency_pinning(client, ctx: dict) -> dict:
    """V2.6.3 Dependency Version Pinning in package.json/requirements.txt at the repo root.

    Only checks these two manifest types -- extending to others (Gemfile,
    go.mod, etc.) would mean adding their own pin-detection regex below.
    """
    pkg_json = get_file_text(client, ctx, "package.json")
    requirements_txt = get_file_text(client, ctx, "requirements.txt")

    if pkg_json is None and requirements_txt is None:
        return {
            "status": "skipped",
            "confidence": "high",
            "evidence": "No package.json or requirements.txt found at repo root; this heuristic only checks those two manifest types.",
        }

    unpinned = []
    if pkg_json is not None:
        for line in pkg_json.splitlines():
            if re.search(r'"\s*:\s*"[\^~>]', line):
                unpinned.append(line.strip())
    if requirements_txt is not None:
        for line in requirements_txt.splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "==" not in line:
                unpinned.append(line)

    if unpinned:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": f"Found {len(unpinned)} dependency entr(ies) without an exact pin: "
            f"{unpinned[:10]}{'...' if len(unpinned) > 10 else ''}.",
        }
    return {
        "status": "pass",
        "confidence": "medium",
        "evidence": "All scanned dependency entries in package.json/requirements.txt appear exactly pinned.",
    }
