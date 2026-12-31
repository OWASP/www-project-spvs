# spvs-webapp-visualizer

**Shape:** browser app (one self-contained HTML file, built from TypeScript)
**Covers:** all 291 SPVS 2.0 controls, Levels 1-3, every CSV field
**Part of:** the [SPVS community tools](../) set

An interactive visualizer for the OWASP Secure Pipeline Verification
Standard 2.0. Eleven views over one data model: explore the shape of the
standard, assess a team against it, and trace controls to NIST and the
OWASP CI/CD Top 10.

> **Status: all 11 views render real data.** Every view works from the
> bundled standard with nothing loaded, and an uploaded workbook overlays
> onto all of them. Depth varies — see [What each view does](#what-each-view-does).

![Control web — the standard by level, with nothing loaded](screenshots/control-web.png)

## Quick start

1. Open **`spvs-visualizer.html`** in a browser. That is the whole app:
   one file, no server, no install, nothing fetched at runtime.
2. You immediately see the standard itself — all 291 controls. **There is
   no empty state and nothing to load first.**
3. To see where *you* stand, fill in
   [`spvs-xlsx-audit-workbook`](../spvs-xlsx-audit-workbook/) and drop the
   `.xlsx` onto **Upload workbook**. The same picture recolours from "what
   the standard contains" to "what we have done".

Your assessment stays in this browser. It is never sent anywhere — the
page's Content-Security-Policy permits no network destination at all —
and **Delete my data** removes it.

## Uploading an audit workbook

Upload a filled-in workbook and every view recolours in place. Nothing
else about the page changes — the same eleven views, now answering "where
are we" instead of "what is there".

![Periodic table with an assessment loaded, every control coloured by status](screenshots/periodic-table.png)

Only the audit columns are read: Status, Owner, Evidence / Link, Notes and
Last Reviewed, keyed by Req ID. Control text, level and mappings always
come from the bundled CSV, so an old workbook cannot drag stale
requirement wording in with it.

Anything the import could not use is reported rather than silently
dropped — control ids the standard does not know, status values outside
the dropdown, and evidence links that were not `http`/`https`.

### How workbook statuses score

| Workbook status | Scores | In the denominator? |
|---|---|---|
| Implemented | 1 | yes |
| **N/A - Compensating Control** | **1** | **yes** |
| In Progress | 0.5 | yes |
| Not Started | 0 | yes |
| Not Applicable | — | **no** |
| *(blank)* | 0 | yes, as not assessed |

`N/A - Compensating Control` is not `Not Applicable`. The workbook's own
README defines it as meeting the intent a different way, so it counts as
met and keeps its own glyph. Treating it as not-applicable would let a
team that met fifty controls via compensating measures look unassessed
rather than complete.

Completion is always shown beside **assessed coverage**, so a half-finished
assessment is not mistaken for a failing one. When nothing is applicable
the figure is `N/A`, never 0% or 100%.

## Reading .xlsx without a dependency

An `.xlsx` is a ZIP of XML, so reading one needs an inflate. The obvious
library, SheetJS `xlsx`, is stuck on npm at 0.18.5 with two unfixed
high-severity advisories (prototype pollution and ReDoS) and would fail
this project's own dependency-audit gate.

Instead [`src/app/data/zip.ts`](src/app/data/zip.ts) walks the ZIP central
directory and hands the bytes to the platform's `DecompressionStream`,
and [`src/app/data/xlsx.ts`](src/app/data/xlsx.ts) parses the XML with the
platform's `DOMParser` — which does not resolve external entities, so an
uploaded file cannot use XXE to reach the filesystem or the network.
**No new runtime dependency.**

Uploads are treated as hostile: a 2 MB cap, caps on entry count and
inflated size (checked *while* inflating, so a zip bomb is rejected
before it is expanded), encrypted and ZIP64 archives refused, and path
traversal in entry names rejected.

## Why one big HTML file

The other tools here open by double-clicking, and this one had to as
well. That rules out a normal JavaScript build: `<script type="module">`
is subject to CORS *even for a file in the same folder*, and under
`file://` the page's origin is `null`, so the browser refuses its own
bundle. A classic inline script has no such restriction.

So `npm run build` compiles to a single IIFE chunk and
[`src/build/bundle-single-file.mjs`](src/build/bundle-single-file.mjs) inlines it.
The trade-off is no code-splitting: every view ships in one file. For a
local file with no network that beats twenty round trips, but the bundle
grows with the view count and is worth watching.

The Content-Security-Policy stays strict — the inline script is pinned by
**sha256 hash**, not opened up with `unsafe-inline`, so only that exact
script may run.

## Layout

```
spvs-visualizer.html   the whole app -- open this
README.md              this file
src/                   everything else: sources, data, tests, build config
```

The tool root holds only the finished page and its documentation. Source,
the bundled CSV, tests and build config all live under `src/`.

## What each view does

Every view renders the standard with **no assessment loaded** — there is
no empty state anywhere. Uploading a workbook recolours them.

| | View | With no upload | With an assessment |
|---|---|---|---|
| 1 | Control web | 291 controls by level | coloured by status |
| 2 | Sunburst | zoomable stage/sub/control hierarchy | status on the control ring |
| 3 | Subway map | 48 stops sized by control count | completion ring per stop |
| 4 | Periodic table | every control as a tile | tiles by status |
| 5 | Density heatmap | 48 x 3 counts, sortable | adds a completion column |
| 6 | Framework lookup | external ID to SPVS controls, both ways | — |
| 7 | Gap radar | share of each stage each level covers | completion per stage |
| 8 | Matrix | all 291 by stage and sub-category | coloured by status |
| 9 | Scope diff | what changes between target levels | — |
| 10 | Version history | controls by source version, renumbering table | — |
| 11 | Attack replay | 3 draft scenarios, step by step | which cited controls you meet |

Views 6, 9 and 10 describe the standard itself, so an assessment does not
change them.

**2. Zoomable sunburst** — the same stage/sub-category/control hierarchy
as a zoomable wheel instead of the control web's flat view, for drilling
into one branch rather than taking in all 291 controls at once.

![Zoomable sunburst with an assessment loaded, zoomed into one stage](screenshots/zoomable-sunburst.png)

**3. Subway map** — the standard's 48 sub-categories as stops along five
stage lines, read in pipeline order rather than radially.

![Subway map: 48 stops along five stage lines, completion ring per stop](screenshots/subway-map.png)

**5. Density heatmap** — a 48 (sub-category) by 3 (level) grid, shaded
darker where more controls land. A question about the standard itself,
not your team, until an assessment adds a completion column.

![Density heatmap: 48 by 3 counts, with a completion column](screenshots/density-heatmap.png)

**6. Framework lookup** — a search tool rather than a chart: type an
external NIST 800-53, SSDF or CI/CD Top 10 identifier and get the SPVS
controls it corresponds to, in either direction.

![Framework lookup: an external identifier matched to SPVS controls](screenshots/framework-lookup.png)

**7. Gap radar** — which stages are furthest from the target, at each of
the three cumulative target levels. The chart and the table carry the same
numbers, so the view is readable either way.

![Gap radar: completion by stage at each target level](screenshots/gap-radar.png)

**8. Matrix** — the standard as a spreadsheet, stage across the columns
and sub-category down the rows, built for an unguided scan rather than
any pre-built question.

![Matrix: all 291 controls by stage and sub-category, coloured by status](screenshots/matrix.png)

**9. Scope diff** — what a higher target level adds and a lower one
drops, compared directly. One of the few views that works with zero
data, since it compares the standard against itself.

![Scope diff: what changes between a target of L1 and L2](screenshots/scope-diff.png)

**10. Version history** — a stacked bar per SPVS version, plus a table of
every control renumbered since an earlier version, so a control that
moved number doesn't look like it vanished.

![Version history: controls by source version, with a renumbering table](screenshots/version-history.png)

**11. Attack replay** — an attack walked step by step, each step naming
the controls that would prevent, detect or limit it. The scenarios are
this tool's own illustrations, not SPVS content, and say so on screen;
the build fails if one cites a control ID that does not exist.

![Attack replay: a poisoned dependency, step by step](screenshots/attack-replay.png)

### Honest about depth

The brief asks for more than is built. Filters are per-view rather than
global, there is no shared detail panel yet, the matrix is read-only
(status is set by re-uploading the workbook), and SVG/PNG export is not
wired up. Everything listed above renders real data from the CSV.

## Development

```bash
cd toolkit/spvs-webapp-visualizer/src
npm install
npm run dev      # Vite dev server with hot reload
npm test         # unit tests (parser, fixtures, provenance)
npm run check    # svelte-check, TypeScript strict
npm run build    # produces spvs-visualizer.html
```

Dependency versions are **exact, never ranges**. A range would let an
upstream release change what the app does with no change here, and the
committed HTML would then no longer match the committed source.

Runtime dependencies are Svelte and five `d3-*` sub-packages. D3 does
layout **maths only** — Svelte owns the DOM — so `d3-selection` is
deliberately absent and there is no second DOM owner to fight with.

## Data

`data/OWASP_SPVS_2.0_-en_Requirements.csv` is a verbatim copy of
`2.0/OWASP_SPVS_2.0_-en_Requirements.csv`, bundled so the built page is
self-contained. [`src/data/SOURCE.txt`](src/data/SOURCE.txt) records the source
commit, and `tests/csv-drift.test.ts` **fails the build** if the copy ever
stops being byte-identical to the canonical file.

Nothing about the standard is hardcoded in the UI. Every control name,
level and mapping is read from that CSV, so loading an updated one needs
no code change.

### What the data says

Verified by `tests/fixtures.test.ts`, which exists so that a future CSV
changing the shape of the standard fails loudly instead of quietly
rendering a different picture:

| Stage | L1 | L2 | L3 | Total |
|---|---|---|---|---|
| V1 Plan | 28 | 28 | 8 | 64 |
| V2 Develop | 13 | 25 | 1 | 39 |
| V3 Integrate (CI*) | 32 | 49 | 20 | 101 |
| V4 Release (CD*) | 7 | 22 | 13 | 42 |
| V5 Operate | 5 | 22 | 18 | 45 |
| **All** | **85** | **146** | **60** | **291** |

48 sub-categories. All 291 controls map to NIST 800-53; 71 have no SSDF
mapping and 81 no CI/CD Top 10 mapping — a gap in the published
crosswalks, not missing data.

Two parsing rules worth knowing:

- **Levels are a minimum, and cumulative.** Exactly one level column is
  marked per control; a target of L2 includes every L1 and L2 control.
  A file with zero or two marks fails to parse rather than being guessed
  at, because guessing would silently move controls between bands and
  change every score.
- **800-53 IDs match exactly.** `CM-10(1)` is not `CM-10` — 44 of the
  enhancements in this file have their base ID present separately too.
  An "include enhancements" toggle widens a base query; an enhancement
  query stays exact, since `CM-10(1)` can only mean itself.

## Build phases

| Phase | Scope | Status |
|---|---|---|
| 0 | Parser, types, fixtures, tokens, shell, routing | **done** |
| 1 | Workbook upload, layers, scoring | **done** |
| 2 | All 11 views rendering real data | **done** |
| 3 | Global filters, shared detail panel, in-place editing | next |
| 4 | SVG/PNG export, keyboard navigation, accessibility audit | |

## Maintenance

`screenshots/*.png` are generated. After a visual change, regenerate all
eleven with:

```bash
cd toolkit/spvs-webapp-visualizer/src
npm run build
npx playwright install chromium   # once
npm run screenshot
```

[`build/screenshot.mjs`](src/build/screenshot.mjs) drives a real build of
the app with Playwright and a synthetic, deterministically-seeded audit
workbook, so a reshoot reproduces the same picture rather than a new
random one. Control web is shot first, with nothing loaded; the other
ten are shot after the fake workbook is uploaded.

## Licence and attribution

Source code under `src/` and `build/` is Apache-2.0, same as the rest of
`toolkit/` — see [`../LICENSE`](../LICENSE). Control text and other
documentation are CC BY-SA 4.0, same as the rest of this repository —
see [`LICENSE.md`](../../LICENSE.md). The control text is from the OWASP
Secure Pipeline Verification Standard 2.0,
<https://github.com/OWASP/www-project-spvs>.

This page bundles Svelte and five `d3-*` packages; their license notices
are in [`THIRD_PARTY_NOTICES`](THIRD_PARTY_NOTICES).

Community-maintained and unofficial: output from this tool is evidence
toward a self-assessment, not an OWASP-endorsed certification.
