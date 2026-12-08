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

*The conversational half of the [SPVS community tools](../) set: reach for this when you don't have the CLI's automated results yet, or want to finish the controls it can't check.*

![Claude Code Skill](https://img.shields.io/badge/claude--code-skill-5A67D8)
![Controls](https://img.shields.io/badge/controls-85-brightgreen)
![Focus](https://img.shields.io/badge/focus-OWASP%20SPVS%20Level%201-critical)
![License](https://img.shields.io/badge/license-CC--BY--SA--4.0-blue)

A Claude Code skill that walks you through a full OWASP SPVS 2.0 Level 1
self-assessment, control by control, and merges the result with any
automated findings from the companion CLI into one unified report you can
keep, resume, and re-run over time.

## Overview

Of the 85 Level 1 controls, the `spvs-check` CLI automates 26 against a
live GitHub repo or org — branch protection, secret scanning, org MFA,
lint and IaC scanning in CI, and others. The other 59 are policy and
process controls: no API tells you whether a secrets policy exists, or
whether developers acknowledged it. This skill is the conversational half
of that split. It interviews the user on whatever the CLI can't check (or
on all 85, if the CLI was never run), and produces one combined report in
the same schema and Markdown format the CLI itself uses.

It's read-only and advisory. It never modifies your repo or pipeline — the
skill's frontmatter restricts it to read tools plus the single write you
explicitly ask for when saving the report.

## How it flows

```
    ┌──────────────────────────────────────────┐
    │ Do you already have a report?            │
    │ (spvs-check CLI, or a partial one from   │
    │  a previous session)                     │
    └──────────────────────────────────────────┘
               │                    │
              yes                  no
               │                    │
               ▼                    │
    ┌──────────────────────────┐    │
    │ 1. Check schema, age and │    │
    │ partial progress, then   │    │
    │ confirm what's already   │    │
    │ answered (don't redo it) │    │
    └──────────────────────────┘    │
               │                    │
               └─────────┬──────────┘
                         ▼
    ┌──────────────────────────────────────────┐
    │ 2. Interview on everything left, one     │
    │ sub-category at a time — "does this      │
    │ whole group apply?" first, then status   │
    │ plus an evidence note per control        │
    └──────────────────────────────────────────┘
                         │
                         ▼
    ┌──────────────────────────────────────────┐
    │ 3. Merge into one JSON report and a      │
    │ matching Markdown rendering              │
    └──────────────────────────────────────────┘
                         │
                         ▼
    ┌──────────────────────────────────────────┐
    │ 4. Say what to fix first — the failures, │
    │ in the standard's own stage order        │
    └──────────────────────────────────────────┘
                         │
                         ▼
    ┌──────────────────────────────────────────┐
    │ 5. Offer to save both files              │
    │ (never written without a path you give,  │
    │  never overwritten without confirming)   │
    └──────────────────────────────────────────┘
```

## Prerequisites

- A Claude Code installation that reads skills from `.claude/skills/`
  (project-level) or `~/.claude/skills/` (user-level).
- Nothing else is required to run the manual walkthrough. A `spvs-check`
  CLI `report.json` is optional — if present, it pre-fills the 26
  automatable controls so the skill only interviews you on the rest.

## Installation

Copy (or symlink) this folder into your skills directory. The folder name
matches the skill's `name`, so it can be copied as-is:

```bash
# personal, applies in every project
cp -r spvs-skill-level1-self-assessment ~/.claude/skills/

# project-level, this repo only
mkdir -p .claude/skills
cp -r spvs-skill-level1-self-assessment .claude/skills/
```

Claude Code picks up skills from either location automatically — no
restart or manual registration required. The skill is self-contained:
everything it reads lives in `references/`, so it works the same whether
or not the rest of this repo came along with it.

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

```
Pick up the SPVS assessment we started last month
```

### Example run

```markdown
# OWASP SPVS 2.0 Level 1 Self-Assessment Report

- Target: `my-org/my-repo`
- Generated: 2026-03-01T14:02:11Z
- Tool: spvs-skill-level1-self-assessment v0.1.0 (combined)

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
| CLI (optional, if you have a `report.json`) | 26 | Automated GitHub API checks, confirmed here rather than re-derived |
| This skill | Up to 59 (or all 85 with no CLI report) | Conversational interview, one sub-category at a time, with an evidence note |

The exact split is not hardcoded here — `references/control-to-tool-map.csv`
is generated from the CLI's own check registry, so it stays correct as
checks are added.

## What it won't do

- **Record a secret.** If you paste a credential as evidence, the skill
  says so and records where the secret lives instead. A conversation about
  secrets policy is exactly where that happens, which is why it's an
  explicit rule rather than a hope.
- **Write a file you didn't name**, or overwrite one without asking. A
  previous assessment is the thing worth diffing against.
- **Modify your repo or pipeline.** The frontmatter's `allowed-tools`
  enforces this rather than relying on instructions alone.

## Limitations

- Bundled control data (`references/level1-controls.csv`) is a point-in-
  time snapshot, not a live read of the SPVS repo — see
  [Maintenance](#maintenance) below for keeping it current.
- It only reads a CLI report if you already have one; this skill doesn't
  call the GitHub API itself.
- Evidence notes are only as good as what you provide. This is a
  self-assessment aid, not independent verification the way the CLI's
  automated checks are.
- It is not an OWASP endorsement or an official certification. This
  produces a community self-assessment report, not a compliance
  certificate.

## Related tools in this toolkit

- [`../spvs-cli-level1-checker/`](../spvs-cli-level1-checker/) automates 26 of the 85 controls against a live
  GitHub repo/org.
- [`../spvs-github-action-level1-checker/`](../spvs-github-action-level1-checker/) runs that same CLI in your own
  CI, warning on drift rather than blocking by default.
- [`../spvs-webapp-control-explorer/`](../spvs-webapp-control-explorer/) tracks the
  same assessment in a browser, and imports the same `report.json`.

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
out = 'community-tools/spvs-skill-level1-self-assessment/references/level1-controls.csv'
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, '') for k in fields})
print(f'Wrote {len(rows)} rows')
"
```

`references/control-to-tool-map.csv` is generated from the CLI's check
registry and should be regenerated whenever a check is added or removed:

```bash
cd community-tools/spvs-cli-level1-checker
PYTHONPATH=. python3 -m spvs_check list-controls --format json | python3 -c "
import csv, json, sys
data = json.load(sys.stdin)
out = '../spvs-skill-level1-self-assessment/references/control-to-tool-map.csv'
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['req_id', 'req_name', 'stage', 'checked_by'])
    for c in data['controls']:
        w.writerow([c['req_id'], c['req_name'], c['stage'],
                    'spvs-check CLI' if c['automated'] else 'interview'])
print(f\"Wrote {len(data['controls'])} rows\")
"
```

The CLI's own `cli/spvs_check/data/level1_controls.csv` is generated the
same way as the first file and should be regenerated alongside it so the
two stay in sync.

## License

[CC BY-SA 4.0](../../LICENSE.md), same terms as the rest of this repo.
