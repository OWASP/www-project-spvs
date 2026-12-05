# SPVS Level 1 Checker (GitHub Action)

A thin composite action wrapping [`../cli`](../cli/) so you can run the same
OWASP SPVS 2.0 Level 1 checks as part of your own CI, instead of running the
CLI by hand. It installs and invokes the CLI directly — there is no separate
implementation to drift from the standalone tool.

## Adopting this in your own repo

Add a workflow such as `.github/workflows/spvs-check.yml`:

```yaml
name: SPVS Level 1 Self-Check
on:
  workflow_dispatch:
  schedule:
    - cron: "0 6 * * 1"  # weekly

jobs:
  spvs-check:
    runs-on: ubuntu-latest
    steps:
      - uses: OWASP/www-project-spvs/community-tools/cameronww7-spvs-level1-checker/github-action@main
        with:
          repo: ${{ github.repository }}
          github-token: ${{ secrets.SPVS_CHECK_TOKEN }}
          format: both
          fail-on: never
```

`secrets.SPVS_CHECK_TOKEN` must be a PAT with admin read access on the
target repo (and org-admin read if you also pass `org:` to run `V1.3.6`/
`V1.3.12`) — **do not rely on the default `${{ github.token }}`**, it
doesn't carry the scopes most of these checks need. See
[`../cli/README.md`](../cli/README.md#authentication) for the exact scopes.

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

## Outputs

`report-json-path`, `report-markdown-path`, `pass-count`, `fail-count`. The
report directory is also uploaded as a workflow artifact named
`spvs-level1-report`.
