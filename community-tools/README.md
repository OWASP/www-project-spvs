# Community Tools

Thank you for your interest in building tools for SPVS. This folder collects
community-built tools that **check or apply** OWASP SPVS controls against a
real pipeline — self-assessment scripts, CI integrations, spreadsheets, or
conversational assessment aids.

Looking for what's already been built? See [`CATALOG.md`](CATALOG.md) for a
tour of every tool here, with screenshots and quick-start snippets. This
file covers how to contribute one of your own; see
[`DEVELOPMENT.md`](DEVELOPMENT.md) for the dependency/style/security
conventions your code should follow.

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

- **New tool:** A new `<tool-name>/` folder implementing one or more
  "shapes" (CLI, GitHub Action, spreadsheet, web app, Claude Code skill,
  etc.) plus a [`CATALOG.md`](CATALOG.md) entry. Attribution goes in your
  README/catalog entry's Author line (linked to your GitHub profile), not
  in the folder name.
- **Tool updates:** Bug fixes, additional control coverage, or new shapes
  added to an existing tool folder.
- **Catalog edits:** Corrections to [`CATALOG.md`](CATALOG.md) itself (a
  broken link, a stale coverage figure, a refreshed screenshot) without
  touching tool code.

## Adding a New Tool

1. Fork this repository and create a branch named descriptively (e.g.,
   `add-spvs-slack-digest-bot`).

2. Create a folder named `<tool-name>/` under `community-tools/`. Pick
   whichever shape(s) fit your tool — a single script is fine, you don't
   need to cover every control or build more than one interface. See
   [Folder Layout](#folder-layout) below for the conventions existing
   tools follow.

3. Build your tool, following [`DEVELOPMENT.md`](DEVELOPMENT.md)'s
   dependency, style, and security conventions. If it reproduces control
   metadata (names, descriptions, levels, tags) from a release CSV, bundle
   a generated snapshot rather than requiring the SPVS repo to be checked
   out at runtime — see [`spvs-level1-checker/spvs-level1-self-assessment/README.md`](spvs-level1-checker/spvs-level1-self-assessment/README.md#maintenance)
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

5. Add an entry for your tool to [`CATALOG.md`](CATALOG.md), in the same
   PR — see [Catalog Entry Contents](#catalog-entry-contents) for what to
   include, and the existing entries there for the expected format.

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
community-tools/<tool-name>/
  README.md
```

A multi-shape tool keeps each interface in its own subfolder, with a
top-level README tying them together:

```
community-tools/<tool-name>/
  README.md                  # overview, links to each shape below
  cli/                       # e.g. a script or CLI
    README.md
  github-action/             # e.g. a reusable GitHub Action wrapping the CLI
    README.md
  <skill-name>/              # e.g. a Claude Code skill (folder named for the skill)
    README.md
```

If your tool generates a bundled data snapshot (see step 3 above), keep
the generator script alongside the data it produces, and document the
regeneration command in that shape's README.

### Catalog Entry Contents

`CATALOG.md` is one section per tool, not a flat table — look at the
existing entries for tone and formatting, but each one should include:

| Piece | What to include |
|---|---|
| Heading + tagline | Your tool's name as a heading, and a one-line italic/blockquote pitch under it |
| Metadata line | Author (linked), Shape(s), and a relative link to your folder |
| Pitch paragraph | A few sentences on what it does and why it's useful |
| Coverage table | SPVS version, level(s), stages, and how much is automated vs. guided |
| Feature list or quick start | A short code block showing how to run it, and/or a bullet list of key features |
| Screenshot(s) | Encouraged for anything visual (a web app, a spreadsheet) — not practical for every shape, skip it if it wouldn't add anything |
| Link to full docs | Point back to your folder's own README for the details |

If your tool has screenshots, save them under
[`assets/screenshots/`](assets/screenshots/) with a filename prefixed by
your tool's name, and reference them with a relative path and descriptive
alt text.

### Example: Adding a New Tool

**Folder added:**
```
community-tools/spvs-slack-digest/
  README.md
  digest.py
  requirements.txt
```

**`README.md` excerpt:**
```markdown
# spvs-slack-digest

**Author:** [octocat](https://github.com/octocat)
**Controls covered:** reads any `spvs-level1-checker` or
`spvs-control-explorer` export JSON — coverage depends on your own audit
**Shape:** CLI (cron-friendly script)

Posts a weekly Slack summary of your SPVS audit progress (counts by
status, newly-stale reviews) by reading an exported audit JSON. Does not
call any SPVS or OWASP service — only your own Slack webhook.
```

**`CATALOG.md` entry added:**
````markdown
## spvs-slack-digest

> Get a Slack ping before anyone asks "so how's the audit going?"

**Author:** [octocat](https://github.com/octocat) · **Shape:** CLI ·
**Folder:** [`spvs-slack-digest/`](spvs-slack-digest/)

Posts a weekly Slack summary of your SPVS audit progress by reading an
exported audit JSON from either existing tool.

```bash
python digest.py --export spvs-audit-export.json --webhook "$SLACK_WEBHOOK_URL"
```
````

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

## For Maintainers: Reviewing a New Tool PR

1. Confirm the folder follows the `<tool-name>/` convention (no username
   prefix -- attribution belongs in the README/catalog Author line) and
   includes a README covering what's listed in step 4 of
   [Adding a New Tool](#adding-a-new-tool), including the disclaimer.
2. Confirm a [`CATALOG.md`](CATALOG.md) entry was added in the same PR,
   following the structure in [Catalog Entry Contents](#catalog-entry-contents).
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
