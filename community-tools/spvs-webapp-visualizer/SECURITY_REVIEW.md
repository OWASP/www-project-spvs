# Security Review — spvs-webapp-visualizer

Review date: 2026-12-09. Branch: `security-review-spvs-webapp-visualizer-sast-sca` (off
`security-review-spvs-webapp-visualizer`, off `community-tools-visualizer`). Scope:
`community-tools/spvs-webapp-visualizer` only.

This document was updated the same day to reflect two follow-on changes made after the initial
pass: a deeper SAST sweep (automated tooling plus manual review) that found three additional
findings (F-3, F-4, F-5), and a product decision to remove 9 of the tool's 20 views, which reduces
the tool to 11 views and removes a dependency (`@plotly/d3-sankey`) that the first pass had
adopted as a replacement rather than eliminated. Both are folded into one current document rather
than kept as separate point-in-time snapshots.

## 1. Tool overview and threat model

### What it is, who runs it, where

An interactive, 11-view visualizer for the OWASP Secure Pipeline Verification Standard (SPVS)
2.0. It is a Svelte 5 + TypeScript + D3 application built with Vite and a custom post-build step
(`src/build/bundle-single-file.mjs`) into one self-contained file, `spvs-visualizer.html`, which is
committed directly to the repo alongside its source.

There is no server and no CLI. The tool is distributed and run two ways: (1) a user downloads or
clones the repo and double-clicks `spvs-visualizer.html`, opening it over `file://`; or (2) it is
served as a static page from the OWASP project's Jekyll site (the same GitHub Pages site this
repo builds). Both are the same artifact; the build step guards against committing anything
GitHub-Pages/Jekyll-incompatible (Liquid template syntax) or anything that would fail to run
under `file://`'s opaque origin (ES module `import`/`export`, which is CORS-blocked there).

### Inputs and outputs

| Channel | Direction | Trust |
|---|---|---|
| Bundled `data/OWASP_SPVS_2.0_-en_Requirements.csv` | in, build-time | Trusted (repo-controlled, drift-tested against the canonical copy) |
| `.xlsx` workbook upload (`UploadBar.svelte`) | in, runtime | **Untrusted** — the only attacker-influenced input |
| `localStorage` (`spvs_viz_layer_v1`) | in/out, runtime | Semi-trusted — written by this app, but read back exactly like an upload |
| Rendered DOM / 11 views | out | N/A (read-only display) |
| Network | none | `connect-src 'none'` in the CSP; no `fetch`/`XHR`/`WebSocket` anywhere in app code |

### Pseudocode data flow

```
BUILD TIME (trusted):
  2.0/OWASP_SPVS_2.0_-en_Requirements.csv (canonical)
    --copied verbatim, drift-tested--> src/data/OWASP_SPVS_2.0_-en_Requirements.csv
    --Vite `?raw` import--> parse.ts: parseStandard()
    --> Standard model (291 controls, 5 stages, 48 sub-categories)
    --> baked into the single-file bundle by bundle-single-file.mjs
    --> committed spvs-visualizer.html

RUNTIME, standard-only:
  Standard model --> 11 view components (read-only rendering, D3 layout maths, Svelte owns the DOM)

RUNTIME, workbook upload (UNTRUSTED):
  UploadBar.svelte: file.arrayBuffer()
    --size cap (2MB)--> importWorkbook()
    --> readSheet() --> ZipArchive.open() [zip.ts: entry-count cap, zip-bomb cap checked
        DURING inflate, encrypted/ZIP64 rejected, traversal-safe entry names, central-directory
        entry lengths bounds-checked (F-1)]
    --> DOMParser XML parse [xlsx.ts: no XXE, <parsererror> checked, cell column index
        bounds-checked against Excel's real ceiling before use (F-3)]
    --> row -> Req ID lookup against standard.byId [unknown IDs reported, never silently merged]
    --> Status -> STATUS_MAP lookup via hasOwnProperty guard (F-4) [unrecognised values reported,
        never guessed]
    --> safeLinks() [only http/https URLs survive; javascript:/data: rejected]
    --> Layer object (Object.create(null) entries)
    --> layerStore.set() --> localStorage.setItem() [JSON.stringify]

RUNTIME, reload:
  localStorage.getItem() --> JSON.parse() --> reviveLayer()
    [treated as untrusted: __proto__/constructor/prototype keys stripped,
     every field type-checked with a safe fallback, status validated against
     the known Status set via isStatus() (F-5)]
    --> Layer --> 11 views (overlay rendering)
```

### Assets

- Confidentiality of a team's self-assessment (status, owner, evidence links, notes) — held only
  in the browser's `localStorage`, never transmitted.
- Integrity of the SPVS control text and framework mappings shown to an assessor — these drive
  real security decisions.
- Availability and integrity of the tool itself, and of the wider OWASP Jekyll site build (a
  single bad artifact here can break the whole site's build, which is why the bundler fails loudly
  on Liquid-token collisions).
- Integrity of the committed `spvs-visualizer.html` matching its `src/` — the thing users actually
  run is a build artifact, not the reviewed source.

### Actors

Assessors/end users (run the file, upload a workbook); OWASP maintainers and contributors (review
and merge PRs); a malicious PR submitter; a compromised npm package maintainer (supply chain); an
attacker who crafts a malicious `.xlsx` and gets a victim to upload it; an attacker who iframes the
hosted copy for clickjacking.

### Trust boundaries

1. Uploaded bytes → application memory (crossed by `importWorkbook`/`readSheet`/`ZipArchive`).
2. `localStorage` → application memory (crossed by `reviveLayer`).
3. npm registry → build output (crossed at `npm install`/`npm run build` time, by whoever runs the
   build and commits the result).
4. `src/` → committed single-file artifact → Jekyll site → every visitor's browser (crossed by the
   build step and by whoever reviews/merges a PR that touches it).

### STRIDE

| Threat | Boundary / file | Assessment |
|---|---|---|
| **Spoofing** | n/a — no auth, no identity in this tool | Not applicable |
| **Tampering** — malicious `.xlsx` altering displayed assessment state | `workbook.ts`, `xlsx.ts`, `zip.ts` | Mitigated: size cap, zip-bomb cap, unknown-ID/status reporting instead of silent acceptance |
| **Tampering** — hand-edited/stale `localStorage` | `store.svelte.ts` | Mitigated: `reviveLayer()` type-checks every field, including status against the known set (F-5) |
| **Tampering** — committed build artifact silently diverging from `src/` | `bundle-single-file.mjs` | Mitigated: hash-verifies the inlined script against what it signs; confirmed the committed file rebuilds byte-identical from source every time this review re-ran the build (§6) |
| **Repudiation** | n/a — single-user local tool, nothing to repudiate | Not applicable |
| **Information Disclosure** — assessment data leaving the browser | CSP `connect-src 'none'`, no network code anywhere in `src/app` (confirmed by grep) | Well mitigated |
| **Information Disclosure** — `javascript:`/`data:` evidence link turned into a clickable script | `safeLinks()` in `workbook.ts` | Mitigated: protocol allowlist |
| **Information Disclosure** — raw exception/stack trace from a malformed upload | `zip.ts` | **Found and fixed**, F-1 |
| **Denial of Service** — zip bomb via crafted `.xlsx` | `zip.ts` | Mitigated: inflated-size cap enforced *during* streaming inflate |
| **Denial of Service** — out-of-range cell column reference growing an array toward billions of elements | `xlsx.ts` | **Found and fixed**, F-3 |
| **Elevation of Privilege** — prototype pollution / type confusion via upload or `localStorage` | `workbook.ts` (`STATUS_MAP` lookup, `Object.create(null)`), `store.svelte.ts` (`reviveLayer`, `isStatus`) | **Found and fixed**, F-4 and F-5 |
| **Elevation of Privilege** — XSS via a crafted control/evidence string rendered unescaped | All Svelte templates | Mitigated: no `{@html}`/`innerHTML`/`outerHTML`/`document.write` anywhere in `src/app` (confirmed by grep) |
| **Elevation of Privilege** — clickjacking of the hosted copy via iframe | CSP delivery mechanism | **Found, not fixed** — architectural, see Recommendations |
| **Supply chain** — compromised/abandoned direct dependency | `package.json` | `d3-sankey` found abandoned (F-2); its replacement `@plotly/d3-sankey` was itself later removed entirely when the Sankey view was dropped as a product decision — no longer a dependency at all |
| **Supply chain** — declared but unused dependencies | `package.json` | `d3-array`, `d3-force`, `d3-scale` are declared runtime dependencies with zero imports anywhere in `src/app` — pre-existing, unrelated to any fix in this review, flagged as R-7 |
| **Supply chain** — unreviewed/broken code reaching the committed artifact | repo process | No CI anywhere in this repo (R-1, not fixed — out of scope by user decision) |

### Ranked risk profile

1. **No CI/build gate** (Medium likelihood over time, Medium impact): nothing stops a future PR
   from shipping untested or malicious code into the trusted single-file artifact users run.
   Commit messages self-report verification; nothing enforces it. Recommendation only (§5).
2. **Malicious `.xlsx` upload**: the one real untrusted-input surface. Three distinct bugs were
   found and fixed here across both passes (F-1, F-3, F-4/F-5) — a bounds-check gap, a genuine
   denial-of-service via array over-allocation, and a type-confusion gap in status validation.
   None reached code execution; all were caught by tracing the untrusted-data path by hand and
   with `eslint-plugin-security`. Residual risk is now low.
3. **Clickjacking of the hosted copy**: Medium impact, if realized could be used for UI redressing
   against the "Delete my data" or "Upload workbook" controls. Architecturally blocked under the
   current `file://`-compatible, meta-tag-CSP design. Recommendation only (§5).
4. **Supply chain / dependency currency**: small blast radius (now 5 packages ship to the
   browser). `d3-sankey` was 7 years stale (F-2); its replacement was itself removed entirely as
   part of the view-reduction change, closing this out rather than merely mitigating it. The
   remaining d3-* packages and Svelte are all current.
5. **CC BY-SA-for-code ambiguity**: Low technical risk, a legal-clarity question for project leads.

## 2. License summary

- Outbound license is consistent everywhere it's declared: repo-root `LICENSE.md` (CC BY-SA 4.0,
  full text, applies "to the entire project content"), `src/package.json`
  (`"license": "CC-BY-SA-4.0"`), and the tool's own README ("Tool and content are CC BY-SA 4.0,
  same as the rest of this repository"). No inconsistency found.
- No per-file SPDX headers exist anywhere in the repo; none were expected or required given the
  single repo-wide license declaration.
- Flag, not a fix: CC BY-SA 4.0 is a content license (designed for prose, data, media), not a
  software license — it has no patent grant and its ShareAlike obligations are not written with
  compiled/bundled code in mind. This repo uses it for code as well as the SPVS standard text
  itself. That's a pre-existing, repo-wide decision outside this tool's own directory; it's noted
  here for OWASP project leads to consider, not something changed by this review.

## 3. Dependency table

Live-looked-up via `npm view` (npm registry) and the GitHub REST API on 2026-12-09.

### Ships to the browser (production)

| Package | Installed | Latest | License | Last activity | Status | Action |
|---|---|---|---|---|---|---|
| `svelte` | 5.60.2 | 5.60.2 | MIT | npm publish 2026-12-04 | Current | None |
| `d3-hierarchy` | 3.1.3 | 3.1.3 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-shape` | 3.2.1 | 3.2.1 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-array` | 3.2.5 | 3.2.5 | ISC | npm publish 2026-11-03 | Current, but **zero imports anywhere in `src/app`** | R-7, not actioned this review |
| `d3-force` | 3.0.1 | 3.0.1 | ISC | npm publish 2026-11-03 | Current, but **zero imports anywhere in `src/app`** | R-7, not actioned this review |
| `d3-scale` | 4.0.3 | 4.0.3 | ISC | npm publish 2026-11-03 | Current, but **zero imports anywhere in `src/app`** | R-7, not actioned this review |

`d3-sankey` (abandoned, last GitHub commit 2019-09-02) was replaced with `@plotly/d3-sankey@0.12.3`
during the first pass (F-2). That replacement, along with its own nested `d3-array@2.12.1`,
`d3-path@1.0.9`, `d3-shape@1.3.7`, and `internmap@1.0.1`, and the `@types/d3-sankey` dev
dependency, were removed from the dependency tree entirely when the Sankey view was dropped in a
later, unrelated product change (commit `da4156b`). Neither package appears in the lockfile any
more; there is nothing left to track for either.

### Dev / build / test tooling

| Package | Installed | Latest | License | Last publish | Status | Action |
|---|---|---|---|---|---|---|
| `vite` | 8.4.2 | 8.4.2 | MIT | 2026-12-08 | Current | None |
| `vitest` | 5.1.2 | 5.1.2 | MIT | 2026-11-30 | Current | None |
| `svelte-check` | 4.7.9 | 4.7.9 | MIT | 2026-11-30 | Current | None |
| `@sveltejs/vite-plugin-svelte` | 7.3.3 | 7.3.3 | MIT | 2026-12-03 | Current | None |
| `jsdom` | 31.0.1 | 31.0.1 | MIT | 2026-11-13 | Current | None |
| `@playwright/test` | 1.65.2 | 1.65.2 | Apache-2.0 | 2026-12-09 | Current | None |
| `typescript` | 6.0.3 | 7.0.2 (major) | Apache-2.0 | n/a | Intentionally held — `svelte-check@4.7.9` (itself latest) declares `peerDependencies.typescript: "^5.0.0 || ^6.0.0"`; a bump to 7.x would break `svelte-check` | None — correctly justified, not stale |
| `@types/d3-array`, `@types/d3-force`, `@types/d3-hierarchy`, `@types/d3-scale`, `@types/d3-shape`, `@types/node` | pinned, exact | — | MIT | — | Current, tracks their runtime packages | None |

### Vulnerability scan

`npm audit` and `npm audit --omit=dev` both report **0 vulnerabilities**, reconfirmed after every
change in both review passes, including the final state after the view-removal change. No
vendored third-party code, no CDN-loaded scripts (none exist — CSP `default-src 'none'` would
block them anyway and none were found in either the dev `index.html` or the built
`spvs-visualizer.html`), no Docker usage, no GitHub Actions in this repo to pin.

Secrets scanning was also repeated across the current tree and full git history using
`detect-secrets` and `trufflehog` (regex and entropy modes) in addition to the manual pattern
search from the first pass. No real secrets found in either pass; see F-list below for the one
automated hit, which is a false positive.

### License compatibility

Every direct and transitive runtime dependency is MIT or ISC — all permissive, all compatible as
inputs to a CC-BY-SA-4.0-licensed project (no copyleft, no "unknown," nothing requiring
replacement).

## 4. Findings

| ID | Severity | File : line | Threat (§1) | Description | OWASP reference | Fix | Commit |
|---|---|---|---|---|---|---|---|
| F-1 | Low | `src/app/data/zip.ts:93` (pre-fix) | Information Disclosure / malicious-upload robustness gap | A ZIP central-directory entry's `nameLen`/`extraLen`/`commentLen` are read from attacker-controlled bytes and used to slice the entry name with no bounds check. A truncated or crafted `.xlsx` could make that slice run past the buffer, throwing a bare `RangeError` instead of the tool's `ZipError`, skipping `importWorkbook`'s intended "not a readable .xlsx" handling. | [OWASP ASVS — Validation, Sanitization and Encoding](https://github.com/OWASP/ASVS) | Added an explicit bounds check before the slice, raising `ZipError` like every other malformed-archive case. Added `src/tests/zip.test.ts`. | `93ef5d6` |
| F-2 | Medium | `src/package.json` (dependency) | Supply chain / dependency currency | `d3-sankey@0.12.3` is npm's latest published version of that package, but its GitHub repo's last commit was 2019-09-02 (~7 years), with 37 open issues and no maintainer activity since — functionally abandoned, though not formally archived. | [OWASP Top 10 2021 — A06: Vulnerable and Outdated Components](https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/) | Replaced with `@plotly/d3-sankey@0.12.3`, a maintained BSD-3-Clause fork with an identical export surface, verified with a pixel-identical rendering diff. Later superseded entirely: the Sankey view itself was removed as a product decision, taking `@plotly/d3-sankey` out of the dependency tree with it. | `c98a631`, superseded by `da4156b` |
| F-3 | High | `src/app/data/xlsx.ts` | Denial of Service (uncontrolled resource consumption) | A crafted cell reference such as `r="AAAAAAAAAAAAAAAAAAAA1"` produced a column index around 8×10²⁶ via `columnIndexFromRef()`, far beyond Excel's real column ceiling (16384) and JS's array length ceiling (~4.3×10⁹). The row-padding loop (`while (row.length < col) row.push("")`) then tried to grow an array toward billions of elements, burning CPU and memory before throwing a raw `RangeError` — a denial of service from a file small enough to sail through every ZIP-level size cap, since the attack is a single crafted attribute rather than a large file. Found via `eslint-plugin-security`'s `detect-object-injection` warning on the array write, which led to tracing where the index came from; reproduced the hang/crash empirically before fixing it. | [OWASP Cheat Sheet Series — Denial of Service Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html) | Added `MAX_COLUMN_INDEX = 16383` and reject any reference beyond it with `XlsxError`, matching every other malformed-input case in this file. Added a regression test using a crafted workbook helper. | `5c2c6c5` |
| F-4 | Medium | `src/app/layers/workbook.ts` | Type confusion / prototype-pollution-adjacent (CWE-1321 class) | `STATUS_MAP` is a plain object literal. A workbook Status cell of literally `"__proto__"` (case-insensitive) read back the object's own prototype instead of `undefined`, bypassing the `status === undefined` unknown-status check and storing an object where a `Status` string was expected, instead of being reported as unrecognised like every other unmapped value. Confirmed empirically (`STATUS_MAP["__proto__"]` resolves to `Object.prototype`, not `undefined`) before fixing. Found via the same `eslint-plugin-security` sweep that found F-3. | [OWASP Cheat Sheet Series — Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) | Guarded the lookup with an explicit `Object.prototype.hasOwnProperty.call(STATUS_MAP, key)` check. Added a regression test. | `0e7b50d` |
| F-5 | Medium | `src/app/layers/store.svelte.ts` | Type confusion / prototype-pollution-adjacent (CWE-1321 class) | `reviveLayer()` only checked `typeof e["status"] === "string"`, not that the string is one of the six known `Status` literals. A tampered or hand-edited `localStorage` entry with `status: "__proto__"` would pass that check and flow into scoring, where `STATUS_META[status]` and `counts[status]` index plain object literals keyed by status — the same lookup-into-a-plain-object pattern as F-4. `types.ts` already defined `isStatus()` for exactly this check; it was simply never wired into `reviveLayer`. This file had no test coverage at all before this fix. | [OWASP Cheat Sheet Series — Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html) | Used the existing `isStatus()` guard in place of the bare `typeof` check. Added `tests/store.test.ts`, covering a well-formed layer, the pre-existing `__proto__`-key-in-entries stripping, and this fix. | `db97870` |
| — | Info | `src/app/data/xlsx.ts:105-108` | Tampering (zip-slip) | `partName` resolution from a relationship `Target` attribute was traced end-to-end: it is only ever used as a lookup key into `ZipArchive`'s `entries` map, which already rejects `..`/leading-`/` entry names at parse time. No path-traversal is reachable since nothing is ever written to disk from this value. Reviewed, no change needed. | — | — | — |
| — | Info | repo-wide | Information Disclosure (secrets) | Grepped the tool's current tree and its full git history for API keys, tokens, passwords, and private-key markers across two passes, plus automated `detect-secrets` and `trufflehog` (regex and entropy modes) in the second pass. The only automated hit was the page's own CSP sha256 script hash in the built HTML — a public integrity value by design, not a secret. All other matches are SPVS control text describing secrets management as a standard requirement, or narrative scenario JSON. Confirmed clean. | — | — | — |
| — | Info | `src/app/**`, `src/build/**` | Information Disclosure (logging) | Grepped for `console.*`: the only usage is in the Node build script, logging file sizes and a hash prefix to the local terminal at build time. Confirmed clean. | — | — | — |
| — | Info | `src/app/**` | Injection (XSS) | Grepped for `innerHTML`, `outerHTML`, `document.write`, `{@html}`, `eval(`, `new Function(` across all app code: zero matches, including in the rewritten `Compare.svelte`. Confirmed clean. | [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html) | — | — |
| — | Info | `src/build/bundle-single-file.mjs` | Subprocess / shell injection | Grepped for `child_process`, `exec(`, `spawn(`: zero matches. The build script only uses `node:fs`, `node:crypto`, `node:path`. Confirmed clean. | — | — | — |
| — | Info | `src/app/layers/store.svelte.ts:41` | Unsafe deserialization | The one `JSON.parse` call in the app (on `localStorage` content) is immediately followed by `reviveLayer()`, which type-checks every field. `JSON.parse` itself does not execute code; this is the correct pattern. Confirmed safe. | [OWASP Deserialization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html) | — | — |
| — | Info | `src/app/views/Compare.svelte` | Regression risk from the view-removal change | Rewritten from a three-mode component (diff/teams/peers) to a single-purpose diff view after the teams and peers modes' call sites were deleted. Reviewed: no new user input, no new data source, strictly a subset of the previously-reviewed logic. Verified functionally identical to the prior diff mode via a Playwright screenshot. No new finding. | — | — | — |

## 5. Unfixed items and recommendations

These were identified but deliberately not changed, either because the fix is architecturally
blocked, because it would expand scope beyond this tool's own directory, or because it's a policy
question for project leads rather than a code fix:

- R-1 — No CI/CD anywhere in this repository. There is no `.github/workflows` directory at
  all; `npm run check`/`npm test`/`npm run build` are run manually, and commit messages
  self-report the results. Recommendation: add a workflow scoped to this tool via a `paths:`
  filter (e.g. `.github/workflows/spvs-webapp-visualizer.yml`) running
  `npm ci && npm run check && npm test && npm run build` on push/PR, with
  `permissions: contents: read` and any marketplace actions pinned to a full commit SHA. Left out
  of this review by explicit user decision, since it touches repo-root `.github/` rather than the
  tool's own directory.
- R-2 — No Dependabot/Renovate config. Nothing currently watches for new releases or
  advisories on this tool's exact-pinned dependencies. Recommendation: a `.github/dependabot.yml`
  entry scoped to `/community-tools/spvs-webapp-visualizer/src` (npm ecosystem, weekly). Same
  out-of-scope reasoning as R-1.
- R-3 — Clickjacking / `frame-ancestors`. The CSP is delivered via a `<meta>` tag (required,
  since `file://` has no HTTP response to carry headers), and browsers explicitly ignore
  `frame-ancestors` when set via `<meta>` — it is HTTP-header-only by spec. Since the built HTML is
  also served from the OWASP Jekyll static site on GitHub Pages, which offers no mechanism to set
  custom response headers, there is currently no way to block iframe-embedding of the hosted copy
  within this architecture. Recommendation: if the OWASP site is ever moved off GitHub Pages to
  a host that supports custom headers, add `X-Frame-Options: DENY` and/or a header-delivered
  `frame-ancestors 'none'` at that layer. Not fixable from within this tool's own files today.
- R-4 — CC BY-SA 4.0 applied to code. Noted in §2. A licensing-policy question for OWASP
  project leads, not a unilateral change for this review to make.
- R-5 — No linter (ESLint/Prettier). Only TypeScript strict mode and `svelte-check` are
  enforced; there's no automated style/correctness linting committed to this project.
  `eslint-plugin-security` was used ad hoc in a scratch directory for this review (it is what
  found F-3 and F-4) but was not added as a project dependency. Recommendation: introduce
  `eslint` + `typescript-eslint` + `eslint-plugin-svelte` + `eslint-plugin-security` with a `lint`
  script, as its own follow-up PR — a new tool and its own version/config decisions don't belong
  folded into a security-fix commit series.
- R-6 — `SECURITY.md` (repo root) is minimal beyond the Security Review section this review
  added: an email-the-leaders instruction, no PGP key, no disclosure SLA. Repo-wide governance,
  left to project leads rather than changed by a tool-scoped review.
- R-7 — `d3-array`, `d3-force`, and `d3-scale` are declared runtime dependencies in `package.json`
  with zero imports anywhere in `src/app`, confirmed by grepping every `from "d3-"` import in the
  tool both before and after the view-removal change. Pre-existing, not caused by anything in
  either review pass. Recommendation: remove the three unused entries from `package.json`'s
  `dependencies` and regenerate the lockfile, as its own small follow-up change, since it touches
  dependency declarations rather than a specific security bug and the project's own stated policy
  is to keep this list exact.
- semgrep could not be used for this review: its engine (`semgrep-core`) crashed on every input
  tried in the environment used, including a trivial one-line file, independent of content or
  size, pointing to an environment limitation rather than a code issue. `eslint-plugin-security`
  was used as a working fallback and found two of the three new findings in this update (F-3,
  F-4); the third (F-5) was found by checking for the same bug pattern elsewhere in the codebase
  after fixing F-4.

## 6. Baseline versus final build and test results

| Check | Baseline (before any change) | After first pass (F-1, F-2) | Current (after F-3, F-4, F-5, and the view-removal change) |
|---|---|---|---|
| `npm install` | 126 packages, 0 vulnerabilities | 126 packages, 0 vulnerabilities | 118 packages, 0 vulnerabilities |
| `npm audit` / `--omit=dev` | 0 vulnerabilities | 0 vulnerabilities | 0 vulnerabilities |
| `npm run check` (svelte-check) | 291 files, 0 errors, 0 warnings | 293 files, 0 errors, 0 warnings | 280 files, 0 errors, 0 warnings |
| `npm test` (vitest) | 6 test files, 101 passed / 3 skipped (104 total) | 7 test files, 102 passed / 3 skipped (105 total) | 8 test files, 102 passed / 3 skipped (105 total) — net unchanged: F-3/F-4/F-5 added 3 tests and `store.test.ts` added 3 more, the view-removal change removed 5 "roadmap ordering" tests whose subject (`layers/roadmap.ts`) was deleted with the Roadmap view |
| `npm run build` | Succeeds; output is byte-identical to the committed `spvs-visualizer.html` | Succeeds; Sankey view confirmed pixel-identical before/after the dependency swap | Succeeds; output is byte-identical to the committed `spvs-visualizer.html`; bundle shrank from 321 kB to 275 kB with the view-removal change |

No baseline regressed at any point across either pass; nothing was reverted.

---

## Summary

Reviewed `community-tools/spvs-webapp-visualizer` end to end across two passes plus this update:
threat model, licensing, dependency currency, secrets, and a security-focused code read of its one
untrusted-input path (`.xlsx` upload) and its `localStorage` persistence, both by hand and with
`eslint-plugin-security`.

Five findings were fixed and committed:
1. A ZIP parser bounds-check gap that let a malformed upload throw a raw, uncaught error (F-1,
   `93ef5d6`).
2. `d3-sankey`, abandoned upstream since 2019, swapped for the actively maintained
   `@plotly/d3-sankey` fork (F-2, `c98a631`) — later removed entirely, not just replaced, when the
   Sankey view was dropped as a product decision (`da4156b`).
3. A genuine denial-of-service in `.xlsx` cell-reference parsing that could hang or crash the
   browser tab from a tiny crafted file (F-3, `5c2c6c5`).
4. A `"__proto__"`-keyed Status value bypassing unknown-status detection in the workbook importer
   (F-4, `0e7b50d`).
5. The same class of gap in `localStorage` reload, where an existing but unused `isStatus()` guard
   was wired in (F-5, `db97870`).

Separately, the tool was reduced from 20 views to 11 (9 views removed as a product decision, not a
security fix), which incidentally resolved the F-2 dependency entirely rather than leaving it as a
kept replacement, and shrank the shipped bundle by about 46 kB.

Needs a human decision: whether to add the scoped CI workflow and Dependabot config (R-1, R-2,
left out since they'd touch repo-root `.github/`, not this tool's directory); whether OWASP
project leads want to revisit CC BY-SA 4.0 as a license for code (R-4); and whether to remove the
three declared-but-unused `d3-*` dependencies (R-7). The clickjacking gap (R-3) has no available
fix under the current GitHub-Pages-hosted, `file://`-compatible architecture.
