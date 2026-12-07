# spvs-check (CLI)

A command-line tool that checks a GitHub repo/org against the subset of
OWASP SPVS 2.0 **Level 1** controls that are directly verifiable via the
GitHub REST API. Run `list-controls` to see which of the 85 Level 1 controls
that is (currently 26) — the rest require policy/process evidence a script
can't see, and are listed in every report's `not_automatable` section for a
human (or the companion [Claude Code skill](../spvs-level1-self-assessment/)) to follow up on.

This tool checks **your own repo/org** — not this OWASP SPVS repository,
which is documentation only and has no pipeline to check.

## Install

```bash
cd cli
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Authentication

Pass a token via `--token`, or set `GITHUB_TOKEN`/`GH_TOKEN`. Two scope
tiers are used depending on which controls you run:

- **Repo-level checks** (most controls): a fine-grained PAT with
  `Administration: read`, `Secret scanning alerts: read`,
  `Code scanning alerts: read`, `Contents: read` on the target repo.
- **Org-level checks** (`V1.3.6`, `V1.3.12`): also pass `--org`, with a
  token that has org-admin read access. If omitted, those two checks report
  `status: "skipped"` rather than failing — they simply couldn't be run.

A token without admin access on the target repo will cause the
admin-gated checks (branch protection, tag protection, workflow
permissions, Dependabot alerts, RBAC) to report `skipped` with the HTTP
status that caused it, rather than a false `fail`.

## Usage

```bash
# Everything this tool knows how to check, both JSON and Markdown
python -m spvs_check run --repo my-org/my-repo --org my-org --token "$GITHUB_TOKEN"

# Just the Integrate (CI) stage, Markdown only, fail CI if anything fails
python -m spvs_check run --repo my-org/my-repo --stage integrate \
  --format markdown --fail-on fail

# One specific control
python -m spvs_check run --repo my-org/my-repo --controls V3.7.17

# See every Level 1 control and whether this tool automates it
python -m spvs_check list-controls
```

Output lands in `--output-dir` (default `./spvs-report/`) as `report.json`
and/or `report.md`, using the schema documented in
[`spvs_check/report.py`](spvs_check/report.py). The skill in `../spvs-level1-self-assessment/`
reads this same JSON.

### Sample output

```
$ python -m spvs_check run --repo my-org/my-repo --controls V3.7.17,V3.7.4
Wrote spvs-report/report.json
Wrote spvs-report/report.md
```

```markdown
## Summary
| Status | Count |
|---|---|
| pass | 1 |
| fail | 1 |
...
## Automated Results
| req_id | Stage | Status | Confidence | Evidence |
|---|---|---|---|---|
| V3.7.17 | Integrate (CI*) | pass | high | Branch protection on 'main' requires 1 approving review(s) before merge. |
| V3.7.4 | Integrate (CI*) | fail | high | Dependabot vulnerability alerts are disabled (404 on vulnerability-alerts endpoint). |
```

## Testing

```bash
pip install -r requirements-dev.txt
PYTHONPATH=. pytest
```

Unit tests run entirely against recorded fixture responses in
`tests/fixtures/` — they never call the live GitHub API.

## What this does and doesn't verify

`pass`/`fail` only comes from checks with a direct API answer. Anything
circumstantial (workflow YAML text patterns, manifest pinning, RBAC
role matrices) reports `needs_review` with an `evidence` string — it's a
pointer for a human, not a verdict. This tool is community-maintained and
unofficial; it is not an OWASP-endorsed compliance certification.
