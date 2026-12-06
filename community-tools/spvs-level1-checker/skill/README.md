```
  _____ _______      _______   _      ________      ________ _        __
 / ____|  __ \ \    / / ____| | |    |  ____\ \    / /  ____| |      /_ |
| (___ | |__) \ \  / / (___   | |    | |__   \ \  / /| |__  | |       | |
 \___ \|  ___/ \ \/ / \___ \  | |    |  __|   \ \/ / |  __| | |       | |
 ____) | |      \  /  ____) | | |____| |____   \  /  | |____| |____   | |
|_____/|_|       \/  |_____/  |______|______|   \/   |______|______|  |_|

  _____ ______ _      ______           _    _ _____ _____ _______
 / ____|  ____| |    |  ____|     /\  | |  | |  __ \_   _|__   __|
| (___ | |__  | |    | |__       /  \ | |  | | |  | || |    | |
 \___ \|  __| | |    |  __|     / /\ \| |  | | |  | || |    | |
 ____) | |____| |____| |       / ____ \ |__| | |__| || |_   | |
|_____/|______|______|_|      /_/    \_\____/|_____/_____|  |_|
```

*Accent: Evidence Blue. The color of a claim backed by a citation, not a guess.*

# 📋 SPVS Level 1 Self-Assessment

**Operational Title: Level 1 Compliance Interviewer**
Walks a user through every OWASP SPVS 2.0 Level 1 control an API can't check, and merges the result with any automated findings from the companion CLI into one report.

*The conversational half of the [`spvs-level1-checker`](../) toolkit: reach for this when you don't have the CLI's automated results yet, or want to finish the controls it can't check.*

![Claude Code Skill](https://img.shields.io/badge/claude--code-skill-5A67D8)
![Controls](https://img.shields.io/badge/controls-85-brightgreen)
![Focus](https://img.shields.io/badge/focus-OWASP%20SPVS%20Level%201-critical)
![License](https://img.shields.io/badge/license-CC--BY--SA--4.0-blue)

A Claude Code skill that walks you through a full OWASP SPVS 2.0 Level 1
self-assessment, control by control, and merges the result with any
automated findings from the companion CLI into one unified report you can
keep and re-run over time.

## Overview

Of the 85 Level 1 controls, the [`spvs-level1-checker`](../cli/) CLI
automates 14 of them against a live GitHub repo or org, branch protection,
secret scanning, org MFA, and a handful of others. The other 71 are policy
and process controls: no API tells you whether a secrets policy exists, or
whether developers acknowledged it. This skill is the conversational half
of that split. It interviews the user on whatever the CLI can't check (or
on all 85, if the CLI was never run), and produces one combined report in
the same schema and Markdown format the CLI itself uses.

It's read-only and advisory. It never modifies the user's repo or
pipeline, it only produces a report.

## How it flows

```
    ┌──────────────────────────────────────────┐
    │ Do you already have a spvs-check         │
    │ CLI report.json?                         │
    └──────────────────────────────────────────┘
               │                    │
              yes                  no
               │                    │
               ▼                    │
    ┌──────────────────────────┐    │
    │ 1. Confirm the CLI's 14  │    │
    │ automated results        │    │
    │ (don't re-derive them)   │    │
    └──────────────────────────┘    │
               │                    │
               └─────────┬──────────┘
                         ▼
    ┌──────────────────────────────────────────┐
    │ 2. Interview on everything left          │
    │ (up to all 85), one control at a time:   │
    │ status + a one-line evidence note        │
    └──────────────────────────────────────────┘
                         │
                         ▼
    ┌──────────────────────────────────────────┐
    │ 3. Merge CLI + interview results into    │
    │ one JSON report and a matching           │
    │ Markdown rendering                       │
    └──────────────────────────────────────────┘
                         │
                         ▼
    ┌──────────────────────────────────────────┐
    │ Offer to save both files                 │
    │ (never written without a path you give)  │
    └──────────────────────────────────────────┘
```

## Prerequisites

- A Claude Code installation that reads skills from `.claude/skills/`
  (project-level) or `~/.claude/skills/` (user-level).
- Nothing else required to run the manual walkthrough. A
  `spvs-check` CLI `report.json` (see [`../cli`](../cli/)) is optional,
  if present, it pre-fills the 14 automatable controls so the skill only
  interviews the user on the rest.

## Installation

Copy (or symlink) this folder into your skills directory:

```bash
# personal, applies in every project
cp -r skill ~/.claude/skills/spvs-level1-self-assessment

# project-level, this repo only
mkdir -p .claude/skills
cp -r skill .claude/skills/spvs-level1-self-assessment
```

Claude Code picks up skills from either location automatically, no
restart or manual registration required.

## Usage

Ask Claude Code something like:

```
Run an SPVS Level 1 self-assessment on this repo
```

```
Help me finish the controls my spvs-check report didn't cover
```

```
Am I SPVS compliant?
```

### Example run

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

## Coverage

| Source | Controls | How |
|---|---|---|
| CLI (optional, if you have a `report.json`) | 14 | Automated GitHub API checks, confirmed here rather than re-derived |
| This skill | Up to 71 (or all 85 with no CLI report) | Conversational interview, one control at a time, with an evidence note |

## Limitations

- Bundled control data (`references/level1-controls.csv`) is a point-in-
  time snapshot, not a live read of the SPVS repo, see
  [Maintenance](#maintenance) below for keeping it current.
- Only reads a CLI report if the user already has one, this skill doesn't
  call the GitHub API itself.
- Evidence notes are only as good as what the user provides, this is a
  self-assessment aid, not an independent verification of the user's
  claims the way the CLI's automated checks are.
- Never claim OWASP endorsement or official certification, this produces
  a community self-assessment report, not a compliance certificate.

## Related tools in this toolkit

- [`../cli/`](../cli/) automates 14 of the 85 controls against a live
  GitHub repo/org.
- [`../github-action/`](../github-action/) runs that same CLI in your own
  CI, instead of on demand in a chat session.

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

## License

[CC BY-SA 4.0](../../../LICENSE.md), same terms as the rest of this repo.
