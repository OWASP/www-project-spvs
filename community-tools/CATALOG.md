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

---

## spvs-level1-checker

> Automate what's checkable. Walk through what isn't.

**Author:** [cameronww7](https://github.com/cameronww7) · **Shapes:** CLI, GitHub Action, Claude Code skill · **Folder:** [`cameronww7-spvs-level1-checker/`](cameronww7-spvs-level1-checker/)

Of the 85 Level 1 controls, 14 are things a script can actually check
against a live GitHub repo or org (branch protection, secret scanning,
Dependabot, org MFA, workflow permissions, and a handful of others). The
rest are policy and process controls — no API tells you whether your
secrets policy exists. This tool is built around that split instead of
pretending it isn't there: one shared checking engine, three ways to use it.

| Coverage | |
|---|---|
| Automated (API-checked) | 14 / 85 Level 1 controls |
| Guided (conversational walkthrough) | 85 / 85 Level 1 controls |
| Stages | Plan, Develop, Integrate, Release, Operate |

**The three shapes:**
- **CLI** (`cli/`) — `spvs-check run --repo org/repo` hits the GitHub API
  directly and emits a JSON + Markdown report.
- **GitHub Action** (`github-action/`) — a thin wrapper around the same
  CLI, so the identical checks run in your own CI on a schedule or
  `workflow_dispatch`.
- **Claude Code skill** (`skill/`) — reads the CLI's JSON (if you have one)
  and walks you through the remaining 71 controls conversationally,
  producing one combined report either way.

```bash
cd cameronww7-spvs-level1-checker/cli
pip install -r requirements.txt
python -m spvs_check run --repo your-org/your-repo --token "$GITHUB_TOKEN"
```

Full docs: [`cameronww7-spvs-level1-checker/README.md`](cameronww7-spvs-level1-checker/README.md)

---

## spvs-audit-workbook

> A spreadsheet someone doing a GRC review already knows how to use.

**Author:** [cameronww7](https://github.com/cameronww7) · **Shape:** Excel workbook (`.xlsx`) · **Folder:** [`cameronww7-spvs-audit-workbook/`](cameronww7-spvs-audit-workbook/)

Not everyone auditing a pipeline wants to run a script — sometimes you just
want to hand someone a file. This is a generated `.xlsx` (never hand-edited
— see its [regeneration command](cameronww7-spvs-audit-workbook/README.md#maintenance))
covering all 291 controls across all three maturity levels, with real
spreadsheet mechanics: a `Status` dropdown with conditional-formatting
color coding, AutoFilter on every column, a frozen header row, and a
Dashboard sheet of live `COUNTIF`/`COUNTIFS` formulas that recompute as you
fill things in.

| Coverage | |
|---|---|
| Controls | All 291, Levels 1-3 |
| Stages | Plan, Develop, Integrate, Release, Operate |
| Sheets | Instructions, Controls, Dashboard |

**The Dashboard sheet**, rendered after opening the workbook fresh (every
count is 0 because nothing's been audited yet — these are live formulas,
not baked-in numbers):

![SPVS Audit Dashboard sheet showing live COUNTIF/COUNTIFS rollups by status, stage, and maturity level](assets/screenshots/audit-workbook-dashboard.png)

```bash
# Just open it -- Excel, LibreOffice Calc, or Google Sheets (import) all work
cameronww7-spvs-audit-workbook/SPVS_2.0_Audit_Workbook.xlsx
```

Full docs: [`cameronww7-spvs-audit-workbook/README.md`](cameronww7-spvs-audit-workbook/README.md)

---

## spvs-control-explorer

> Browse, search, and self-audit the whole standard without leaving your browser.

**Author:** [cameronww7](https://github.com/cameronww7) · **Shape:** static HTML/CSS/JS, no server, no build, no dependencies · **Folder:** [`cameronww7-spvs-control-explorer/`](cameronww7-spvs-control-explorer/)

Open one file and you get all 291 controls in a searchable, filterable,
sortable table — filters live both in a sidebar and as dropdowns right in
each column header — plus a slide-over panel per control for tracking your
own audit (status, owner, evidence, notes, your own tags), and a Dashboard
tab with six coverage metrics. Everything is saved to your browser's local
storage, with JSON export/import so you can back up or hand off an
in-progress audit.

| Coverage | |
|---|---|
| Controls | All 291, Levels 1-3 |
| Automated | None — this is a browsing/tracking tool, not a checker |
| Dashboard metrics | Overall progress, by stage, by maturity level, weakest-coverage tags, documentation coverage, review freshness |

**Browsing and filtering 291 controls, with the description as its own
column:**

![SPVS Control Explorer table view, dark mode, showing req ID, stage, sub-category, requirement, full description, level, tags, status, and last reviewed columns](assets/screenshots/control-explorer-controls-dark.png)

**The audit panel**, opened without losing your place in the table behind it:

![SPVS Control Explorer slide-over drawer open for a single control, showing its full description, pills for stage/sub-category/level/tags, and an audit form for status/owner/evidence/notes/tags](assets/screenshots/control-explorer-drawer-dark.png)

**The Dashboard tab's six metrics:**

![SPVS Control Explorer dashboard tab showing six metric cards: overall progress, progress by stage, progress by maturity level, weakest coverage areas, documentation coverage, and review freshness](assets/screenshots/control-explorer-dashboard-dark.png)

```bash
# Just open it directly -- file:// works
cameronww7-spvs-control-explorer/spvs-control-explorer.html
```

Full docs: [`cameronww7-spvs-control-explorer/README.md`](cameronww7-spvs-control-explorer/README.md)

---

Want to add yours to this page? See [Adding a New Tool](README.md#adding-a-new-tool) in the README.
