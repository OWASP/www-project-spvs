# spvs-level1-self-assessment (Claude Code skill)

A Claude Code skill that conversationally walks a user through all 85
OWASP SPVS 2.0 Level 1 controls, optionally combining with a report from
the [`../cli`](../cli/) tool so the automatable controls aren't re-asked.
See [`SKILL.md`](SKILL.md) for the full instructions Claude follows.

## Install

Copy (or symlink) this folder into your project's `.claude/skills/`
directory, or your user-level `~/.claude/skills/`:

```bash
cp -r skill ~/.claude/skills/spvs-level1-self-assessment
```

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
with open('community-tools/cameronww7-spvs-level1-checker/skill/references/level1-controls.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=fields)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, '') for k in fields})
print(f'Wrote {len(rows)} rows')
"
```

The CLI's `cli/spvs_check/data/level1_controls.csv` is generated the same
way and should be regenerated alongside this file so the two stay in sync.
