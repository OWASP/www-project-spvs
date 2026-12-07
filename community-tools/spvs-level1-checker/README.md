# spvs-level1-checker

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp)
**Controls covered:** all 85 OWASP SPVS 2.0 Level 1 controls (26 automated, 59 via guided manual review)
**Stages:** Plan, Develop, Integrate (CI), Release (CD), Operate

Analysis of the 85 Level 1 controls showed a hard split: some are directly
checkable via a single GitHub API call, some are checkable only with
circumstantial evidence (file/log inspection), and roughly half are pure
policy/process/attestation controls with no API surface at all (training
records, endpoint hardening, documented policies). No single script can
cover all 85 — so this is one shared checking engine exposed as three
interfaces, rather than three unrelated tools:

| Shape | Folder | What it does |
|---|---|---|
| CLI | [`cli/`](cli/) | The engine. Checks the 26 req_ids that are GitHub-API-checkable, against a repo/org you point it at. |
| GitHub Action | [`github-action/`](github-action/) | A thin wrapper so a company can run the same CLI inside their own CI, on a schedule or on-demand. |
| Claude Code skill | [`spvs-level1-self-assessment/`](spvs-level1-self-assessment/) | Conversationally walks a user through **all 85** controls — ingesting the CLI's JSON report for the automatable ones, then interviewing on the remaining policy/process controls. |

All three emit/consume the same report schema (see
[`cli/spvs_check/report.py`](cli/spvs_check/report.py)), so a CLI run, an
Action run, and a skill-assisted interview produce directly comparable
`report.json`/`report.md` output.

## Quick start

```bash
cd cli
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m spvs_check run --repo your-org/your-repo --token "$GITHUB_TOKEN"
```

See each subfolder's README for details: [`cli/README.md`](cli/README.md),
[`github-action/README.md`](github-action/README.md),
[`spvs-level1-self-assessment/README.md`](spvs-level1-self-assessment/README.md).

## Disclaimer

Community-maintained, unofficial, and not an OWASP-endorsed certification.
Automated checks report what a GitHub API field says *right now*; they are
evidence toward a Level 1 self-assessment, not a substitute for one.
