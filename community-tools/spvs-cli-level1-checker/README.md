# spvs-cli-level1-checker

**Shape:** Python CLI (`spvs-check`)
**Controls covered:** 26 of the 85 OWASP SPVS 2.0 Level 1 controls, automated
**Part of:** the [SPVS community tools](../) set

A command-line tool that checks a GitHub repo/org against the subset of
OWASP SPVS 2.0 **Level 1** controls that are verifiable from the GitHub
REST API and the repo's own CI configuration. Run `list-controls` to see
which of the 85 Level 1 controls that is (currently 26) — the rest require
policy/process evidence a script can't see, and are listed in every
report's `not_automatable` section for a human (or the companion
[Claude Code skill](../spvs-skill-level1-self-assessment/)) to follow up on.

This tool checks **your own repo/org** — not this OWASP SPVS repository,
which is documentation only and has no pipeline to check.

It warns rather than blocks: `--fail-on` defaults to `never`, so a run
always exits 0 and the report is the output. Gating is opt-in.

## Install

```bash
cd community-tools/spvs-cli-level1-checker
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Your first run, start to finish

**1. Make a token.** This is the step that goes wrong most often, and the
symptom is a report full of `skipped` rather than an error. Create a
fine-grained PAT scoped to the repo you want to check, with **read** access
to:

| Permission | Needed for |
|---|---|
| `Administration: read` | Branch protection, tag protection, workflow permissions |
| `Contents: read` | Workflow YAML, `.gitignore`, manifests, the file tree |
| `Secret scanning alerts: read` | V2.5.1, V3.7.7 |
| `Code scanning alerts: read` | V3.7.1 |
| `Dependabot alerts: read` | V3.7.4 |
| `Secrets: read` (metadata only) | V3.4.2 — names, never values |
| `Environments: read` | V4.5.4 |

For the two org-level controls (`V1.3.6` MFA, `V1.3.12` default workflow
permissions) you also need a token with org-admin read, and you must pass
`--org`.

**2. Run it.**

```bash
export GITHUB_TOKEN="github_pat_..."
python -m spvs_check run --repo your-org/your-repo --org your-org
```

**3. Read `spvs-report/report.md`.** Work the `fail` rows first — those are
the ones where an API said plainly that something is off. Then the
`needs_review` rows, which are pointers rather than verdicts: the tool
found a pattern worth a human look, or could only see circumstantial
evidence.

**4. Do the other 59.** Hand `report.json` to the
[skill](../spvs-skill-level1-self-assessment/), or import it into the
[control explorer](../spvs-webapp-control-explorer/), and answer the policy and
process controls from there. Both read this exact file.

**5. Keep it running.** The
[GitHub Action](../spvs-github-action-level1-checker/) runs this on a schedule and warns on
drift. Settings get turned off; that's most of what this catches.

## Authentication

Pass a token via `--token`, or set `GITHUB_TOKEN`/`GH_TOKEN` (the same
precedence the `gh` CLI uses). The token is held in memory only — it is
never logged, printed, or written to a report.

A token without the right access causes the affected checks to report
`skipped` with the HTTP status that caused it, rather than a false `fail`.

## Usage

```bash
# Everything this tool knows how to check, both JSON and Markdown
python -m spvs_check run --repo my-org/my-repo --org my-org --token "$GITHUB_TOKEN"

# Just the Integrate (CI) stage, Markdown only, and fail if anything fails
python -m spvs_check run --repo my-org/my-repo --stage integrate \
  --format markdown --fail-on fail

# One specific control
python -m spvs_check run --repo my-org/my-repo --controls V3.7.17

# Hide collaborator logins, for a report you'll publish as a CI artifact
python -m spvs_check run --repo my-org/my-repo --redact-identities

# Every Level 1 control and whether this tool automates it
python -m spvs_check list-controls
python -m spvs_check list-controls --format json   # machine-readable
```

Output lands in `--output-dir` (default `./spvs-report/`) as `report.json`
and/or `report.md`, using the schema documented in
[`spvs_check/report.py`](spvs_check/report.py).

## What it checks

26 controls across four areas. The ones worth calling out:

- **Repository security settings** — branch protection (including whether
  force pushes, deletions, or admin exemptions leave a way around it),
  tag protection, secret scanning and push protection, code scanning,
  Dependabot alerts.
- **CI scanners** — whether a linter, IaC scanner, or DAST tool actually
  runs, and whether it runs *on pull requests* rather than only nightly.
- **Whether scanners gate anything** — `V3.7.23` asks that lint findings
  are remediated *before merge*, so the check cross-references the lint
  job against the default branch's required status checks. A lint job that
  runs on every PR and is never required is reported as failing, because
  it stops nothing.
- **Scanner version currency** — detected scanner actions are compared
  against their latest published release.
- **Credential hygiene** — `.gitignore` coverage of sensitive file
  patterns, whether the pipeline sources credentials from a secret store
  or OIDC, repo-level secret visibility, and steps that print a
  `secrets.*` expression to the log.

`V3.7.10` (IaC scanning) checks the repo's file tree first: a repo with no
Terraform, Dockerfile or Helm chart reports `skipped` with that reason
rather than failing a control it cannot meaningfully fail.

## Why is everything `skipped`?

Almost always the token. In order of likelihood:

1. **Missing `Administration: read`.** Branch protection, tag protection,
   workflow permissions and Dependabot alerts all return `403` without it,
   and all report `skipped`.
2. **No `--org` passed.** `V1.3.6` and `V1.3.12` need it, and say so in
   their evidence string.
3. **A classic PAT where a fine-grained one was expected**, or the other
   way around — classic tokens need `repo` and `read:org`.
4. **Private repo without GitHub Advanced Security.** Secret scanning and
   code scanning simply aren't available, so those checks can't pass.

Every `skipped` result carries the HTTP status that caused it in its
evidence string. Read that before assuming the control itself failed.

## Testing

```bash
pip install -r requirements-dev.txt
PYTHONPATH=. pytest
```

237 tests run entirely against recorded fixture responses in
`tests/fixtures/` — they never call the live GitHub API.

## What this does and doesn't verify

`pass`/`fail` comes from checks with a direct, provable answer: an API
field, or a job that is demonstrably present in a PR-triggered workflow
*and* listed as a required status check. Anything circumstantial — a
pattern match in workflow text, a manifest pin, an RBAC role matrix —
reports `needs_review` with an evidence string. That's a pointer for a
human, not a verdict.

Scanner detection is signature-based: it looks for known tools by action
slug or command fragment. A scanner wrapped in a bespoke script will be
missed, and the evidence string says what was looked for so you can tell
the difference between "not there" and "not recognized".

This is a reference implementation maintained by the OWASP SPVS project,
and it is unofficial: a report from it is evidence toward a
self-assessment, not an OWASP-endorsed compliance certification. See
[`../README.md`](../README.md) for what that means and how to build on it.
