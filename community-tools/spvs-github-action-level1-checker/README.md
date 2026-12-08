# spvs-github-action-level1-checker

**Shape:** GitHub Actions composite action
**Controls covered:** the same 26 automated Level 1 controls as the CLI
**Part of:** the [SPVS community tools](../) set

A composite action wrapping [`../spvs-cli-level1-checker`](../spvs-cli-level1-checker/) so you can run the same
OWASP SPVS 2.0 Level 1 checks inside your own CI, instead of running the
CLI by hand. It installs and invokes the CLI directly — there is no
separate implementation to drift from the standalone tool.

## It warns; it does not block

`fail-on` defaults to `never`. A run always succeeds, and the findings
show up as a job summary plus one `::warning::` annotation per
non-passing control. That is deliberate: a compliance check that starts by
failing everyone's builds gets disabled in a week, and the first run
against a real repo will have findings.

The intended path:

1. **Start on a schedule, non-blocking.** Weekly is plenty — these
   settings don't change hourly. Read the job summary.
2. **Triage.** Fix what's real, and decide what's genuinely not
   applicable. Use `controls:` to scope the action to what you've agreed
   to hold.
3. **Then opt into gating.** Set `fail-on: fail` once the noise is gone,
   so a regression actually stops a build. `any-not-pass` is stricter
   still — it also trips on `needs_review`, `skipped` and `error`, which
   is usually too strict for CI but useful for a release checklist.

## Adopting this in your own repo

Add a workflow such as `.github/workflows/spvs-check.yml`:

```yaml
name: SPVS Level 1 Self-Check
on:
  workflow_dispatch:
  schedule:
    - cron: "0 6 * * 1"  # weekly, Monday morning

# This action needs no GITHUB_TOKEN scopes at all -- it authenticates with
# the PAT you pass in. Declaring an empty permissions block drops the
# default token to nothing, which is the same least-privilege idea SPVS
# V1.3.12 asks for.
permissions: {}

jobs:
  spvs-check:
    runs-on: ubuntu-latest
    steps:
      - uses: OWASP/www-project-spvs/community-tools/spvs-github-action-level1-checker@<commit-sha>
        with:
          repo: ${{ github.repository }}
          github-token: ${{ secrets.SPVS_CHECK_TOKEN }}
          format: both
          fail-on: never
          redact-identities: "true"
```

### Pin the action, don't track a branch

`@main` is a mutable ref: whoever controls this repo can change what runs
in your pipeline without you changing anything. Pin to a commit SHA (or a
release tag you have reviewed) and update it deliberately. That is the
same rule this action applies to its own dependencies — `actions/setup-python`
and `actions/upload-artifact` are both SHA-pinned in `action.yml`, and the
Python packages are exact-pinned in `requirements-action.txt` rather than
reusing the CLI's version ranges.

### The token

`secrets.SPVS_CHECK_TOKEN` must be a PAT with admin read access on the
target repo (and org-admin read if you also pass `org:` to run `V1.3.6`/
`V1.3.12`) — **do not rely on the default `${{ github.token }}`**, it
doesn't carry the scopes most of these checks need. See
[`../spvs-cli-level1-checker/README.md`](../spvs-cli-level1-checker/README.md#authentication) for the exact scopes,
and the "why is everything skipped?" section there if results come back
empty.

## Inputs

| Input | Required | Default | Description |
|---|---|---|---|
| `repo` | no | `${{ github.repository }}` | `OWNER/REPO` to check |
| `org` | no | `""` | Org, required for `V1.3.6`/`V1.3.12` |
| `github-token` | **yes** | — | Token with admin read scope; see above |
| `stages` | no | all | Comma-separated: `plan,develop,integrate,release,operate` |
| `controls` | no | — | Comma-separated req_ids, overrides `stages` |
| `format` | no | `both` | `json` \| `markdown` \| `both` |
| `fail-on` | no | `never` | `fail` \| `any-not-pass` \| `never` |
| `redact-identities` | no | `false` | Replace collaborator logins in evidence with counts |

## Outputs

`report-json-path`, `report-markdown-path`, `pass-count`, `fail-count`,
`needs-review-count`, `not-automatable-count`.

The report directory is also uploaded as a workflow artifact named
`spvs-level1-report`.

> **On the artifact:** workflow artifacts are readable by anyone with read
> access to the repo, and the `V1.8.1` RBAC check names the accounts that
> hold admin. Set `redact-identities: true` to replace those with counts if
> that artifact is more widely visible than the membership list itself.

## Where the results show up

- **Job summary** — the full Markdown report renders on the run's own
  page. No extra permissions needed.
- **Annotations** — one warning per non-passing control, visible in the
  run log and on the Actions summary.
- **Artifact** — `report.json` and `report.md` for anything downstream.

Deliberately not used: SARIF upload (requires `security-events: write`)
and PR comments (require `pull-requests: write`). Neither permission is
worth granting a reporting step, and `pull-requests: write` on a
`pull_request_target` workflow is a well-known escalation path.

## Files

```
action.yml                  # the composite action
render_summary.py           # job summary + warning annotations (stdlib only)
requirements-action.txt     # exact pins for the action's install path
README.md
```
