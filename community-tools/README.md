# Community Tools

Thank you for your interest in building tools for SPVS. This folder collects
community-built tools that **check or apply** OWASP SPVS controls against a
real pipeline — self-assessment scripts, CI integrations, spreadsheets, or
conversational assessment aids.

## How this differs from `community-controls/`

[`community-controls/`](../community-controls/) is for proposing **new
controls** to eventually be added to a future SPVS release — it's a staging
CSV with a review/adoption lifecycle. See the root
[`CONTRIBUTING.md`](../CONTRIBUTING.md) if that's what you're here for.

This folder is a different, parallel concept: tools that help a team check
their compliance with the controls that **already exist** in a released
SPVS version (currently [2.0](../2.0/)). A tool here doesn't change the
standard; it helps someone apply it.

### Types of Contributions

- **New tool:** A new `<your-github-username>-<tool-name>/` folder
  implementing one or more "shapes" (CLI, GitHub Action, spreadsheet, web
  app, Claude Code skill, etc.) plus a catalog row.
- **Tool updates:** Bug fixes, additional control coverage, or new shapes
  added to an existing tool folder.
- **Catalog edits:** Corrections to the catalog table itself (a broken
  link, a stale controls-covered count) without touching tool code.

## Adding a New Tool

1. Fork this repository and create a branch named descriptively (e.g.,
   `add-spvs-slack-digest-bot`).

2. Create a folder named `<your-github-username>-<tool-name>/` under
   `community-tools/`. Pick whichever shape(s) fit your tool — a single
   script is fine, you don't need to cover every control or build more
   than one interface. See [Folder Layout](#folder-layout) below for the
   conventions existing tools follow.

3. Build your tool. If it reproduces control metadata (names,
   descriptions, levels, tags) from a release CSV, bundle a generated
   snapshot rather than requiring the SPVS repo to be checked out at
   runtime — see [`cameronww7-spvs-level1-checker/skill/README.md`](cameronww7-spvs-level1-checker/skill/README.md#maintenance)
   for a worked example of this pattern, including the regeneration
   command.

4. Add a `README.md` inside your folder covering:
   - What the tool does and which shape(s) it takes
   - Which SPVS version, stage(s), and level(s) it covers (and how much
     is automated vs. requires a guided manual review)
   - How to install and run it
   - Any data/privacy considerations (does it call external APIs, where
     does audit data get stored, etc.)
   - The [disclaimer](#disclaimer) below, or a link to it

5. Add one row to the [Catalog](#catalog) table in this file, in the same
   PR — see [Catalog Columns](#catalog-columns) for what goes in each one.

6. Open a pull request against `main`. One tool per PR is preferred. Your
   description should address:
   - What the tool does and which SPVS controls/stages/levels it covers
   - How much of that coverage is automated vs. a guided manual process
   - How you tested it (unit tests, a manual walkthrough, screenshots —
     whatever's appropriate for the shape)
   - Any data/privacy considerations worth flagging for reviewers

### Folder Layout

Tool folders aren't a fixed schema like the control CSVs, but existing
tools follow a consistent shape. A single-shape tool can be as simple as:

```
community-tools/<username>-<tool-name>/
  README.md
```

A multi-shape tool keeps each interface in its own subfolder, with a
top-level README tying them together:

```
community-tools/<username>-<tool-name>/
  README.md                  # overview, links to each shape below
  cli/                       # e.g. a script or CLI
    README.md
  github-action/             # e.g. a reusable GitHub Action wrapping the CLI
    README.md
  skill/                     # e.g. a Claude Code skill
    README.md
```

If your tool generates a bundled data snapshot (see step 3 above), keep
the generator script alongside the data it produces, and document the
regeneration command in that shape's README.

### Catalog Columns

| Column | What to enter |
|---|---|
| `Tool` | A short, lowercase-hyphenated name matching your folder (without the username prefix) |
| `Author` | A link to your GitHub profile |
| `Shape(s)` | What it is: CLI, GitHub Action, Claude Code skill, Excel workbook, static HTML/JS, etc. — comma-separated if more than one |
| `Stages Covered` | Which SPVS pipeline stages it addresses (Plan, Develop, Integrate, Release, Operate) |
| `Controls Covered` | SPVS version, level(s), and a rough coverage figure, e.g. `SPVS 2.0 Level 1 — 14/85 automated, 85/85 via guided review` |
| `Link` | Relative link to your tool's folder |

### Example: Adding a New Tool

**Folder added:**
```
community-tools/octocat-spvs-slack-digest/
  README.md
  digest.py
  requirements.txt
```

**`README.md` excerpt:**
> # spvs-slack-digest
>
> **Author:** [octocat](https://github.com/octocat)
> **Controls covered:** reads any `spvs-level1-checker` or
> `spvs-control-explorer` export JSON — coverage depends on your own audit
> **Shape:** CLI (cron-friendly script)
>
> Posts a weekly Slack summary of your SPVS audit progress (counts by
> status, newly-stale reviews) by reading an exported audit JSON. Does not
> call any SPVS or OWASP service — only your own Slack webhook.

**Catalog row added:**
```
| spvs-slack-digest | [octocat](https://github.com/octocat) | CLI | N/A (reporting layer) | Reads any exported audit JSON | [`octocat-spvs-slack-digest/`](octocat-spvs-slack-digest/) |
```

**PR description:**
> **What this does:** Reads a `spvs-control-explorer` or `spvs-level1-checker`
> export JSON and posts a weekly summary to a Slack webhook.
>
> **Coverage:** Not control-specific — works with whatever audit data you
> already have from either existing tool.
>
> **Testing:** Unit tests against a fixture export JSON; manually verified
> the Slack message renders correctly against a real test webhook.
>
> **Data/privacy:** Runs locally or in your own CI; only outbound call is
> to the Slack webhook URL you configure. No data sent anywhere else.

## Catalog

| Tool | Author | Shape(s) | Stages Covered | Controls Covered | Link |
|---|---|---|---|---|---|
| spvs-level1-checker | [cameronww7](https://github.com/cameronww7) | CLI, GitHub Action, Claude Code skill | Plan, Develop, Integrate, Release, Operate | SPVS 2.0 Level 1 — 14/85 automated, 85/85 via guided review | [`cameronww7-spvs-level1-checker/`](cameronww7-spvs-level1-checker/) |
| spvs-audit-workbook | [cameronww7](https://github.com/cameronww7) | Excel workbook | Plan, Develop, Integrate, Release, Operate | SPVS 2.0 — all 291 controls, Levels 1-3 | [`cameronww7-spvs-audit-workbook/`](cameronww7-spvs-audit-workbook/) |
| spvs-control-explorer | [cameronww7](https://github.com/cameronww7) | Static HTML/JS (browser-based) | Plan, Develop, Integrate, Release, Operate | SPVS 2.0 — all 291 controls, Levels 1-3 | [`cameronww7-spvs-control-explorer/`](cameronww7-spvs-control-explorer/) |

## For Maintainers: Reviewing a New Tool PR

1. Confirm the folder follows the `<github-username>-<tool-name>/`
   convention and includes a README covering what's listed in step 4 of
   [Adding a New Tool](#adding-a-new-tool), including the disclaimer.
2. Confirm the catalog row was added in the same PR and matches the
   columns in [Catalog Columns](#catalog-columns).
3. If the tool bundles control metadata, confirm the README documents a
   regeneration command tied to the source release CSV, so it doesn't
   silently drift out of date.
4. Spot-check for anything that would send audit data somewhere other
   than where the contributor's own README says it goes — these tools
   handle a team's self-assessment data, so unexpected network calls are
   worth pushing back on even though code review here isn't exhaustive.
5. Maintainers are not expected to deeply vet every tool's code quality;
   these are community-maintained and disclaimed as such. Obvious
   correctness or security issues are still worth a review comment.

---

Questions before you open a PR? Join [#owasp-spvs](https://owasp.slack.com/archives/C0AQW879656) on OWASP Slack.

## Disclaimer

Everything in this folder is community-maintained and unofficial. These
tools are not endorsed or warranted by OWASP, and a passing check is
evidence toward meeting a control, not a certification of compliance.
