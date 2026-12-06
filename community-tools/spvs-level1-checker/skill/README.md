# spvs-level1-self-assessment

A Claude Code skill that conversationally walks a user through all 85
OWASP SPVS 2.0 Level 1 controls, optionally combining with a report from
the [`../cli`](../cli/) tool so the controls it already checked aren't
re-asked. `SKILL.md` is what Claude reads; this file is what a human reads
before installing it.

## Overview

Of the 85 Level 1 controls, the CLI automates 14 of them against a live
GitHub repo or org. The other 71 are policy and process controls with no
API to check them, documented secrets policies, training acknowledgement,
endpoint hardening, and so on. This skill is the conversational half of
that split: it interviews the user on whatever the CLI couldn't check (or
on all 85, if the CLI was never run), and produces one combined report in
the same schema and Markdown format the CLI itself uses.

It's read-only and advisory. It never modifies the user's repo or
pipeline, it only produces a report.

## Prerequisites

- A Claude Code installation that reads skills from `.claude/skills/`
  (project-level) or `~/.claude/skills/` (user-level).
- Nothing else required to run the manual walkthrough. A
  `spvs-check` CLI `report.json` (see [`../cli`](../cli/)) is optional,
  if present, it pre-fills the 14 automatable controls so the skill only
  interviews the user on the rest.

## Installation

Copy (or symlink) this folder into your project's `.claude/skills/`
directory, or your user-level `~/.claude/skills/`:

```bash
cp -r skill ~/.claude/skills/spvs-level1-self-assessment
```

## Usage

Ask Claude Code something like "run an SPVS Level 1 self-assessment on
this repo" or "help me fill out the controls my spvs-check report didn't
cover." The skill will:

1. Ask whether you have an existing CLI `report.json` and, if so, walk
   through confirming its findings.
2. Interview you on every remaining control, one at a time, asking for
   implementation status and a one-line evidence note.
3. Assemble a combined report and ask where to save the JSON and
   Markdown output.

## Example output

```markdown
# OWASP SPVS 2.0 Level 1 Self-Assessment Report

- Target: `my-org/my-repo`
- Generated: 2026-03-01T14:02:11Z
- Tool: spvs-level1-checker v0.1.0 (combined)

## Summary

| Status | Count |
|---|---|
| pass | 52 |
| fail | 9 |
| needs_review | 18 |
| skipped | 6 |

## Results

| req_id | Stage | Status | Confidence | Source | Evidence |
|---|---|---|---|---|---|
| V1.1.4 | Plan | pass | high | interview | Secrets policy doc: confluence/secrets-policy |
| V1.3.6 | Plan | pass | high | cli | Org setting two_factor_requirement_enabled=true. |
...
```

## Limitations

- Bundled control data (`references/level1-controls.csv`) is a point-in-
  time snapshot, not a live read of the SPVS repo, see
  [Maintenance](#maintenance) below for keeping it current.
- Only reads a CLI report if the user already has one; this skill doesn't
  call the GitHub API itself.
- Evidence notes are only as good as what the user provides, this is a
  self-assessment aid, not an independent verification of the user's
  claims the way the CLI's automated checks are.
- Never claim OWASP endorsement or official certification, this produces
  a community self-assessment report, not a compliance certificate.

## Maintenance

`references/level1-controls.csv` is a **bundled snapshot** of the 85
Level 1 rows from `2.0/OWASP_SPVS_2.0_-en_Requirements.csv` in the main
SPVS repo, bundled rather than referenced live because this skill runs
against *your* repo, which won't have the SPVS repo checked out.

If the SPVS 2.0 control set changes (or a new major version ships), this
file needs to be regenerated. From the root of the `www-project-spvs`
repo:

```bash
python3 -c "
import csv
with open('2.0/OWASP_SPVS_2.0_-en_Requirements.csv', newline='', encoding='utf-8') as f:
    rows = [r for r in csv.DictReader(f) if r.get('level 1', '').strip().upper() == 'X']
fields = ['category_id', 'category_name', 'sub-category_id', 'sub-category_name', 'req_id', 'req_name', 'req_description', 'tags']
with open('community-tools/spvs-level1-checker/skill/references/level1-controls.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, '') for k in fields})
print(f'Wrote {len(rows)} rows')
"
```

The CLI's `cli/spvs_check/data/level1_controls.csv` is generated the same
way and should be regenerated alongside this file so the two stay in sync.
