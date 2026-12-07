"""Fetch and parse a repo's workflows and file tree once, for all checks to share.

Why this exists: the checks that inspect CI configuration (lint, IaC,
DAST, secret handling, scanner version currency, dependency pinning) all
need the same two things -- the contents of `.github/workflows/*` and a
listing of the repo's files. Fetching those per check meant re-reading
every workflow N times, which at a dozen such checks is an N-fold
amplification of API calls straight into the caller's rate limit.

Both indexes are built lazily and cached on the run's `ctx`, so selecting
only controls that don't need them costs nothing.

A note on parsing: a workflow's trigger key is `on:`, which YAML 1.1 (and
therefore PyYAML) parses as the *boolean* `True`, not the string `"on"`.
`parsed.get("on")` returns None for every real workflow file. `triggers`
below handles that; nothing else should be reading the raw key.
"""

from __future__ import annotations

import base64
import re
from dataclasses import dataclass, field

import yaml  # structural parsing of workflow YAML -- see requirements.txt for why

# `uses: owner/repo/optional/path@ref` -- the path segment is optional and
# only matters for actions published from a subdirectory.
_USES_RE = re.compile(r"^(?P<owner>[\w.-]+)/(?P<repo>[\w.-]+)(?P<path>/[\w./-]+)?@(?P<ref>.+)$")


@dataclass(frozen=True)
class ActionRef:
    """A pinned third-party action reference from a step's `uses:`."""

    owner: str
    repo: str
    ref: str

    @property
    def slug(self) -> str:
        return f"{self.owner}/{self.repo}"

    @property
    def is_sha_pinned(self) -> bool:
        """True if `ref` is a full 40-character commit SHA rather than a mutable tag."""
        return len(self.ref) == 40 and all(c in "0123456789abcdef" for c in self.ref.lower())


@dataclass
class Step:
    """One step, carrying enough context to say where a finding came from."""

    workflow_path: str
    job_id: str
    name: str
    run: str | None = None
    uses: str | None = None
    action: ActionRef | None = None
    env: dict = field(default_factory=dict)

    @property
    def location(self) -> str:
        return f"{self.workflow_path} (job `{self.job_id}`)"

    @property
    def searchable_text(self) -> str:
        """Everything a tool-detection pattern should match against.

        Includes `uses:` and `with:`/`env:` values, not just `run:` text --
        a scanner invoked as a marketplace action has no shell command to
        find, and one invoked via `run:` has no action ref.
        """
        parts = [self.run or "", self.uses or "", self.name or ""]
        parts.extend(str(value) for value in self.env.values())
        return "\n".join(parts)


@dataclass
class Workflow:
    path: str
    text: str
    parsed: dict

    @property
    def triggers(self) -> set[str]:
        """The event names in `on:`, normalized to strings.

        Handles all three shapes GitHub allows -- `on: push`,
        `on: [push, pull_request]`, and the mapping form -- plus PyYAML's
        coercion of the `on` key itself to boolean True (see module docstring).
        """
        raw = self.parsed.get("on", self.parsed.get(True))
        if isinstance(raw, str):
            return {raw}
        if isinstance(raw, list):
            return {str(item) for item in raw}
        if isinstance(raw, dict):
            return {str(key) for key in raw}
        return set()

    @property
    def jobs(self) -> dict:
        jobs = self.parsed.get("jobs")
        return jobs if isinstance(jobs, dict) else {}

    def job_display_names(self) -> dict[str, str]:
        """job_id -> the name a status check would report under.

        A job's status-check context is its `name:` if set, otherwise its
        job id. This is what V3.7.23 cross-references against branch
        protection's required_status_checks.
        """
        names = {}
        for job_id, job in self.jobs.items():
            names[str(job_id)] = str(job.get("name") or job_id) if isinstance(job, dict) else str(job_id)
        return names

    def steps(self) -> list[Step]:
        collected = []
        for job_id, job in self.jobs.items():
            if not isinstance(job, dict):
                continue
            job_env = job.get("env") if isinstance(job.get("env"), dict) else {}
            for raw_step in job.get("steps") or []:
                if not isinstance(raw_step, dict):
                    continue
                uses = raw_step.get("uses")
                step_env = raw_step.get("env") if isinstance(raw_step.get("env"), dict) else {}
                with_values = raw_step.get("with") if isinstance(raw_step.get("with"), dict) else {}
                collected.append(
                    Step(
                        workflow_path=self.path,
                        job_id=str(job_id),
                        name=str(raw_step.get("name") or ""),
                        run=raw_step.get("run") if isinstance(raw_step.get("run"), str) else None,
                        uses=str(uses) if uses else None,
                        action=_parse_uses(str(uses)) if uses else None,
                        env={**job_env, **step_env, **with_values},
                    )
                )
        return collected


def _parse_uses(uses: str) -> ActionRef | None:
    """Parse `owner/repo@ref`. Returns None for local (`./path`) and docker refs."""
    match = _USES_RE.match(uses.strip())
    if not match:
        return None
    return ActionRef(owner=match["owner"], repo=match["repo"], ref=match["ref"])


class WorkflowIndex:
    """All of a repo's parsed workflows, fetched once."""

    def __init__(self, workflows: list[Workflow], unparseable: list[str]):
        self.workflows = workflows
        # Files that exist but failed to parse. Tracked rather than dropped
        # so a check can say "I could not read 2 of your 5 workflows"
        # instead of implying it found nothing.
        self.unparseable = unparseable

    @classmethod
    def build(cls, client, owner: str, repo: str) -> "WorkflowIndex":
        workflows: list[Workflow] = []
        unparseable: list[str] = []

        status, body = client.get(f"/repos/{owner}/{repo}/contents/.github/workflows")
        if status != 200 or not isinstance(body, list):
            return cls([], [])

        for item in body:
            name = item.get("name", "")
            if not name.endswith((".yml", ".yaml")):
                continue
            path = item["path"]
            text = _fetch_file_text(client, owner, repo, path)
            if text is None:
                unparseable.append(path)
                continue
            try:
                parsed = yaml.safe_load(text)
            except yaml.YAMLError:
                unparseable.append(path)
                continue
            if not isinstance(parsed, dict):
                unparseable.append(path)
                continue
            workflows.append(Workflow(path=path, text=text, parsed=parsed))

        return cls(workflows, unparseable)

    @property
    def is_empty(self) -> bool:
        return not self.workflows and not self.unparseable

    def steps(self) -> list[Step]:
        return [step for workflow in self.workflows for step in workflow.steps()]

    def workflows_on_trigger(self, trigger: str) -> list[Workflow]:
        return [workflow for workflow in self.workflows if trigger in workflow.triggers]

    def steps_on_trigger(self, trigger: str) -> list[Step]:
        return [step for workflow in self.workflows_on_trigger(trigger) for step in workflow.steps()]

    def find_tool(self, patterns: tuple[str, ...], trigger: str | None = None) -> list[Step]:
        """Steps whose searchable text matches any of `patterns` (case-insensitive substrings).

        Args:
            patterns: tool markers -- an action slug ("aquasecurity/trivy-action")
                or a command fragment ("ruff check").
            trigger: if given, only consider workflows that run on that event.
                V3.7.22 and V3.7.10 both say "on every pull request" / "before
                merge", so a tool that only runs on a nightly schedule does not
                satisfy them.
        """
        candidates = self.steps_on_trigger(trigger) if trigger else self.steps()
        lowered = tuple(pattern.lower() for pattern in patterns)
        return [
            step for step in candidates
            if any(pattern in step.searchable_text.lower() for pattern in lowered)
        ]


class RepoTree:
    """A flat listing of the repo's file paths at the default branch.

    One recursive trees call instead of walking the contents API directory
    by directory. Used to answer "does this repo even contain IaC?", which
    is the difference between a legitimate `skipped` and a misleading
    `fail` for V3.7.10.
    """

    def __init__(self, paths: list[str], truncated: bool):
        self.paths = paths
        # GitHub truncates very large trees. A truncated listing can prove
        # a file exists but never that one is absent, so checks must not
        # report a confident negative from one.
        self.truncated = truncated

    @classmethod
    def build(cls, client, owner: str, repo: str, ref: str) -> "RepoTree":
        status, body = client.get(f"/repos/{owner}/{repo}/git/trees/{ref}", params={"recursive": "1"})
        if status != 200 or not isinstance(body, dict):
            return cls([], truncated=True)
        paths = [entry["path"] for entry in body.get("tree", []) if entry.get("type") == "blob"]
        return cls(paths, truncated=bool(body.get("truncated")))

    def matching(self, suffixes: tuple[str, ...] = (), names: tuple[str, ...] = ()) -> list[str]:
        """Paths ending in one of `suffixes` or whose basename is in `names`."""
        hits = []
        for path in self.paths:
            basename = path.rsplit("/", 1)[-1]
            if (suffixes and path.endswith(suffixes)) or (names and basename in names):
                hits.append(path)
        return hits


def _fetch_file_text(client, owner: str, repo: str, path: str) -> str | None:
    """Fetch and decode a single file via the Contents API (base64-encoded in the response)."""
    status, body = client.get(f"/repos/{owner}/{repo}/contents/{path}")
    if status != 200 or not isinstance(body, dict) or body.get("encoding") != "base64":
        return None
    try:
        return base64.b64decode(body["content"]).decode("utf-8", errors="replace")
    except Exception:
        return None


# ---------- lazy accessors used by checks ----------
#
# Checks call these rather than building an index themselves, so the first
# check to need one pays for it and the rest reuse it.


def get_workflow_index(client, ctx: dict) -> WorkflowIndex:
    if "_workflow_index" not in ctx:
        ctx["_workflow_index"] = WorkflowIndex.build(client, ctx["owner"], ctx["repo"])
    return ctx["_workflow_index"]


def get_repo_tree(client, ctx: dict) -> RepoTree:
    if "_repo_tree" not in ctx:
        ref = ctx.get("default_branch") or "HEAD"
        ctx["_repo_tree"] = RepoTree.build(client, ctx["owner"], ctx["repo"], ref)
    return ctx["_repo_tree"]


def get_file_text(client, ctx: dict, path: str) -> str | None:
    """Fetch a repo file, caching by path so repeated reads cost one call."""
    cache = ctx.setdefault("_file_cache", {})
    if path not in cache:
        cache[path] = _fetch_file_text(client, ctx["owner"], ctx["repo"], path)
    return cache[path]


def get_branch_protection(client, ctx: dict) -> tuple[int, dict | None]:
    """Default-branch protection settings, shared by V3.7.17 and V3.7.23.

    Returns the raw (status, body) so each caller can still distinguish
    "no protection configured" (404) from "token can't see it" (403).
    """
    if "_branch_protection" not in ctx:
        branch = ctx.get("default_branch")
        if not branch:
            ctx["_branch_protection"] = (0, None)
        else:
            ctx["_branch_protection"] = client.get(
                f"/repos/{ctx['owner']}/{ctx['repo']}/branches/{branch}/protection"
            )
    return ctx["_branch_protection"]


def get_latest_action_ref(client, ctx: dict, slug: str) -> str | None:
    """Latest published release tag for an action repo, or None if it has none.

    Used by the "tool version currency" controls (V3.7.2/5/8/11). Cached
    per slug: several scanners commonly appear in more than one workflow.
    Falls back to the newest tag, since plenty of actions ship tags without
    cutting GitHub releases.
    """
    cache = ctx.setdefault("_latest_action_ref", {})
    if slug in cache:
        return cache[slug]

    status, body = client.get(f"/repos/{slug}/releases/latest")
    if status == 200 and isinstance(body, dict) and body.get("tag_name"):
        cache[slug] = body["tag_name"]
        return cache[slug]

    status, body = client.get(f"/repos/{slug}/tags", params={"per_page": 1})
    if status == 200 and isinstance(body, list) and body:
        cache[slug] = body[0].get("name")
        return cache[slug]

    cache[slug] = None
    return None
