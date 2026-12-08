# spvs-webapp-visualizer

**Shape:** browser app (one self-contained HTML file, built from TypeScript)
**Covers:** all 291 SPVS 2.0 controls, Levels 1-3, every CSV field
**Part of:** the [SPVS community tools](../) set

An interactive visualizer for the OWASP Secure Pipeline Verification
Standard 2.0. Twenty views over one data model: explore the shape of the
standard, assess a team against it, trace controls to NIST and the OWASP
CI/CD Top 10, and plan how to close the gaps.

> **Status: in progress.** Phase 0 of 5 is complete — the data model,
> routing, design tokens and app shell. Each view says which phase it
> arrives in. See [Build phases](#build-phases).

## Quick start

Open **`spvs-visualizer.html`** in a browser. That is the whole app: one
file, no server, no install, nothing fetched at runtime.

## Why one big HTML file

The other tools here open by double-clicking, and this one had to as
well. That rules out a normal JavaScript build: `<script type="module">`
is subject to CORS *even for a file in the same folder*, and under
`file://` the page's origin is `null`, so the browser refuses its own
bundle. A classic inline script has no such restriction.

So `npm run build` compiles to a single IIFE chunk and
[`build/bundle-single-file.mjs`](build/bundle-single-file.mjs) inlines it.
The trade-off is no code-splitting: every view ships in one file. For a
local file with no network that beats twenty round trips, but the bundle
grows with the view count and is worth watching.

The Content-Security-Policy stays strict — the inline script is pinned by
**sha256 hash**, not opened up with `unsafe-inline`, so only that exact
script may run.

## Development

```bash
cd community-tools/spvs-webapp-visualizer
npm install
npm run dev      # Vite dev server with hot reload
npm test         # unit tests (parser, fixtures, provenance)
npm run check    # svelte-check, TypeScript strict
npm run build    # produces spvs-visualizer.html
```

Dependency versions are **exact, never ranges**. A range would let an
upstream release change what the app does with no change here, and the
committed HTML would then no longer match the committed source.

Runtime dependencies are Svelte and six `d3-*` sub-packages. D3 does
layout **maths only** — Svelte owns the DOM — so `d3-selection` is
deliberately absent and there is no second DOM owner to fight with.

## Data

`data/OWASP_SPVS_2.0_-en_Requirements.csv` is a verbatim copy of
`2.0/OWASP_SPVS_2.0_-en_Requirements.csv`, bundled so the built page is
self-contained. [`data/SOURCE.txt`](data/SOURCE.txt) records the source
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
| 1 | Filters, detail panel, views 1, 4, 5 | next |
| 2 | Layers, scoring, views 12, 10, 11 | |
| 3 | Views 7, 8, 9 | |
| 4 | Views 13-17 | |
| 5 | Views 2, 3, 6, 18, 19, 20 | |

## Licence and attribution

Tool and content are CC BY-SA 4.0, same as the rest of this repository —
see [`LICENSE.md`](../../LICENSE.md). The control text is from the OWASP
Secure Pipeline Verification Standard 2.0,
<https://github.com/OWASP/www-project-spvs>.

Community-maintained and unofficial: output from this tool is evidence
toward a self-assessment, not an OWASP-endorsed certification.
