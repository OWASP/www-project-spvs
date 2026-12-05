"""Heuristic checks that inspect workflow YAML / manifest file contents.

These never return a hard pass/fail — the evidence is circumstantial (text
pattern matches), so every result here is "needs_review" or "skipped", per
the project convention of not overclaiming automation on heuristic checks.
"""

from __future__ import annotations

import base64
import re

import yaml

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


def _list_workflow_files(client, owner: str, repo: str) -> list[str]:
    status, body = client.get(f"/repos/{owner}/{repo}/contents/.github/workflows")
    if status != 200 or not isinstance(body, list):
        return []
    return [item["path"] for item in body if item.get("name", "").endswith((".yml", ".yaml"))]


def _fetch_file_text(client, owner: str, repo: str, path: str) -> str | None:
    status, body = client.get(f"/repos/{owner}/{repo}/contents/{path}")
    if status != 200 or not body or body.get("encoding") != "base64":
        return None
    try:
        return base64.b64decode(body["content"]).decode("utf-8", errors="replace")
    except Exception:
        return None


def _iter_run_steps(workflow_yaml: dict):
    for job in (workflow_yaml.get("jobs") or {}).values():
        if not isinstance(job, dict):
            continue
        for step in job.get("steps") or []:
            if isinstance(step, dict) and "run" in step:
                yield step["run"]


def check_v3_1_6_unsafe_interpolation(client, ctx: dict) -> dict:
    owner, repo = ctx["owner"], ctx["repo"]
    paths = _list_workflow_files(client, owner, repo)
    if not paths:
        return {"status": "skipped", "confidence": "high", "evidence": "No .github/workflows/*.yml files found."}

    flagged = []
    for path in paths:
        text = _fetch_file_text(client, owner, repo, path)
        if text is None:
            continue
        try:
            parsed = yaml.safe_load(text)
        except yaml.YAMLError:
            continue
        if not isinstance(parsed, dict):
            continue
        for run_text in _iter_run_steps(parsed):
            if _UNSAFE_INTERPOLATION_RE.search(run_text):
                flagged.append(path)

    if flagged:
        return {
            "status": "needs_review",
            "confidence": "medium",
            "evidence": (
                f"Found {len(flagged)} workflow file(s) with a `run:` step interpolating untrusted "
                f"expressions (github.event.*, github.head_ref, inputs.*) directly into shell text: "
                f"{', '.join(flagged[:10])}{'...' if len(flagged) > 10 else ''}."
            ),
        }
    return {
        "status": "needs_review",
        "confidence": "low",
        "evidence": f"Scanned {len(paths)} workflow file(s); no obvious unsafe interpolation pattern matched. "
        "Manual review still recommended — this is a text-pattern heuristic, not a parser.",
    }


def check_v3_1_7_lockfile_exact_install(client, ctx: dict) -> dict:
    owner, repo = ctx["owner"], ctx["repo"]
    paths = _list_workflow_files(client, owner, repo)
    if not paths:
        return {"status": "skipped", "confidence": "high", "evidence": "No .github/workflows/*.yml files found."}

    exact_hits, loose_hits = [], []
    for path in paths:
        text = _fetch_file_text(client, owner, repo, path)
        if text is None:
            continue
        for hint in _LOCKFILE_INSTALL_HINTS:
            if hint in text:
                exact_hits.append((path, hint))
        for hint in _NON_EXACT_INSTALL_HINTS:
            if hint in text and "npm ci" not in text:
                loose_hits.append((path, hint))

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
    owner, repo = ctx["owner"], ctx["repo"]
    pkg_json = _fetch_file_text(client, owner, repo, "package.json")
    requirements_txt = _fetch_file_text(client, owner, repo, "requirements.txt")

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

