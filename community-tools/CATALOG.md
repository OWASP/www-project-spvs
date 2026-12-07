# SPVS Community Tools Catalog

A tour of what's been built so far. If you're trying to decide whether any
of this is useful to you, or you just want to see what a tool here actually
looks like before cloning it, start here. For the mechanics of contributing
a tool of your own, see [`README.md`](README.md).

## Picking a tool

| If you want to... | Reach for... |
|---|---|
| Wire an automated check into your own CI, with no manual steps | [spvs-level1-checker](#spvs-level1-checker) (CLI / GitHub Action) |
| Get a running compliance score without writing anything | [spvs-level1-checker](#spvs-level1-checker) (Claude Code skill) |
| Hand a spreadsheet to someone doing a compliance review | [spvs-audit-workbook](#spvs-audit-workbook) |
| Interactively search, filter, and self-audit the whole standard in a browser | [spvs-control-explorer](#spvs-control-explorer) |

## The intended workflow

These were built as one toolkit, not four unrelated things. Each tool
produces or consumes the same `schema_version: "1.0"` report, so a full
Level 1 assessment looks like this:

```
  1. SCOPE      Open the explorer (or the workbook) and filter to Level 1.
                85 controls is an audit; 291 is a research project.
                   -> spvs-control-explorer, "Level 1 only" quick view

  2. AUTOMATE   Run the CLI against your repo. ~2 minutes, 26 controls
                answered with evidence, no questions asked.
                   -> python -m spvs_check run --repo you/yours --org you

  3. IMPORT     Load that report.json into the explorer. 26 rows arrive
                pre-filled, with the CLI's evidence in their notes.
                   -> Import button; it recognizes a CLI report by shape

  4. INTERVIEW  Hand the same report.json to the skill for the other 59.
                It skips what the CLI already answered.
                   -> "Help me finish the controls my report didn't cover"

  5. TRACK      Owner, evidence and notes per control live in the explorer
                or the workbook. This is the part that takes weeks.

  6. MONITOR    Run the Action weekly. It warns when a setting drifts back
                out of compliance -- which is most of what it catches.
                   -> fail-on: never until you've triaged, then fail-on: fail
```

**If you only want one thing:** run the CLI (step 2). It's the shortest
path from nothing to a concrete, evidenced answer about a real repo.

**If you're not on GitHub:** skip steps 2, 3 and 6. The skill and the
explorer/workbook cover all 85 controls without any API access.

---

## spvs-level1-checker

> Automate what's checkable. Walk through what isn't.

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp) · **Shapes:** CLI, GitHub Action, Claude Code skill · **Folder:** [`spvs-level1-checker/`](spvs-level1-checker/)

Of the 85 Level 1 controls, 26 are things a script can actually check
against a live GitHub repo or org — branch protection (including whether
force pushes leave a way around it), secret scanning, Dependabot, org MFA,
workflow permissions, whether a linter or IaC scanner runs on pull
requests, and whether any of it is a required status check rather than
advisory. The rest are policy and process controls: no API tells you
whether your secrets policy exists. This tool is built around that split
instead of pretending it isn't there — one shared checking engine, three
ways to use it.

| Coverage | |
|---|---|
| Automated (API-checked) | 26 / 85 Level 1 controls |
| Guided (conversational walkthrough) | 85 / 85 Level 1 controls |
| Stages | Plan, Develop, Integrate, Release, Operate |

**The three shapes:**
- **CLI** (`cli/`) — `spvs-check run --repo org/repo` hits the GitHub API
  directly and emits a JSON + Markdown report.
- **GitHub Action** (`github-action/`) — a thin wrapper around the same
  CLI, so the identical checks run in your own CI on a schedule or
  `workflow_dispatch`.
- **Claude Code skill** (`spvs-level1-self-assessment/`) — reads the CLI's JSON (if you have one)
  and walks you through the remaining 59 controls conversationally,
  producing one combined report either way.

```bash
cd spvs-level1-checker/cli
pip install -r requirements.txt
python -m spvs_check run --repo your-org/your-repo --token "$GITHUB_TOKEN"
```

Full docs: [`spvs-level1-checker/README.md`](spvs-level1-checker/README.md)

---

## spvs-audit-workbook

> A spreadsheet someone doing a GRC review already knows how to use.

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp) · **Shape:** Excel workbook (`.xlsx`) · **Folder:** [`spvs-audit-workbook/`](spvs-audit-workbook/)

Not everyone auditing a pipeline wants to run a script — sometimes you just
want to hand someone a file. This is a generated `.xlsx` (never hand-edited
— see its [regeneration command](spvs-audit-workbook/README.md#maintenance))
covering all 291 controls across all three maturity levels, with real
spreadsheet mechanics: a sortable, filterable Excel table, a `Status`
dropdown with conditional-formatting color coding, date validation on
`Last Reviewed`, the generated columns locked against stray edits, and a
Dashboard of live `COUNTIF`/`COUNTIFS` formulas feeding a KPI band and
three charts that recompute as you fill things in.

| Coverage | |
|---|---|
| Controls | All 291, Levels 1-3 |
| Stages | Plan, Develop, Integrate, Release, Operate |
| Sheets | Instructions, Controls, Dashboard |

**The Dashboard sheet**, shown with a sample audit in progress. Every
number here is a live formula over the Controls sheet, not a baked-in
value — a freshly generated workbook starts at zero across the board:

![SPVS Audit Dashboard with a KPI band, status doughnut, and coverage charts by stage and maturity level](assets/screenshots/audit-workbook-dashboard.png)

**The Controls sheet**, where the work actually happens — one row per
control, with Status, Owner, Evidence and Notes for you to fill in:

![SPVS Controls sheet showing color-coded statuses alongside owner, evidence and notes columns](assets/screenshots/audit-workbook-controls.png)

```bash
# Just open it -- Excel, LibreOffice Calc, or Google Sheets (import) all work
spvs-audit-workbook/SPVS_2.0_Audit_Workbook.xlsx
```

Full docs: [`spvs-audit-workbook/README.md`](spvs-audit-workbook/README.md)

---

## spvs-control-explorer

> Browse, search, and self-audit the whole standard without leaving your browser.

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp) · **Shape:** static HTML/CSS/JS, no server, no build, no dependencies · **Folder:** [`spvs-control-explorer/`](spvs-control-explorer/)

Open one file and you get all 291 controls in a searchable, filterable,
sortable table — filters live both in a sidebar and as dropdowns right in
each column header — plus a status dropdown in every row, bulk apply
across a filtered set, a slide-over panel per control for owner, evidence,
notes and your own tags, and a Dashboard tab with six coverage metrics.

It's built to be driven from the keyboard: `/` to search, `j`/`k` to move,
`1`-`4` to set a status, `Enter` to open. Most controls are one keystroke,
so an 85-control Level 1 pass is an afternoon rather than a week.

It also imports the CLI's `report.json`, which arrives with 26 Level 1
controls already answered and evidenced.

Everything stays in your browser — the page ships a Content-Security-Policy
that permits no network destination at all, so "nothing is sent anywhere"
is enforced rather than promised. JSON export is the backup; CSV and
Markdown export whatever you have filtered.

| Coverage | |
|---|---|
| Controls | All 291, Levels 1-3 |
| Automated | None directly — but imports the CLI's 26 automated results |
| Dashboard metrics | Overall progress, by stage, by maturity level, weakest-coverage tags, documentation coverage, review freshness |

**Browsing and auditing 291 controls**, in compact density, with status
editable straight from the row:

![SPVS Control Explorer table view, dark mode, showing req ID, stage, sub-category, requirement, full description, level, tags, an inline status dropdown, and last reviewed columns](assets/screenshots/control-explorer-controls-dark.png)

**The audit panel**, opened without losing your place in the table behind it:

![SPVS Control Explorer slide-over drawer open for a single control, showing its full description, pills for stage/sub-category/level/tags, and an audit form for status/owner/evidence/notes/tags](assets/screenshots/control-explorer-drawer-dark.png)

**The Dashboard tab's six metrics:**

![SPVS Control Explorer dashboard tab showing six metric cards: overall progress, progress by stage, progress by maturity level, weakest coverage areas, documentation coverage, and review freshness](assets/screenshots/control-explorer-dashboard-dark.png)

```bash
# Just open it directly -- file:// works
spvs-control-explorer/spvs-control-explorer.html
```

Full docs: [`spvs-control-explorer/README.md`](spvs-control-explorer/README.md)

---

Want to add yours to this page? See [Adding a New Tool](README.md#adding-a-new-tool) in the README.
