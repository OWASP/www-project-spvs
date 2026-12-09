# Security Review — spvs-webapp-visualizer

Review date: 2026-12-09. Branch: `security-review-spvs-webapp-visualizer` (off
`community-tools-visualizer`). Scope: `community-tools/spvs-webapp-visualizer` only.

## 1. Tool overview and threat model

### What it is, who runs it, where

An interactive, 20-view visualizer for the OWASP Secure Pipeline Verification Standard (SPVS)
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
| Rendered DOM / 20 views | out | N/A (read-only display) |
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
  Standard model --> 20 view components (read-only rendering, D3 layout maths, Svelte owns the DOM)

RUNTIME, workbook upload (UNTRUSTED):
  UploadBar.svelte: file.arrayBuffer()
    --size cap (2MB)--> importWorkbook()
    --> readSheet() --> ZipArchive.open() [zip.ts: entry-count cap, zip-bomb cap checked
        DURING inflate, encrypted/ZIP64 rejected, traversal-safe entry names]
    --> DOMParser XML parse [xlsx.ts: no XXE, <parsererror> checked]
    --> row -> Req ID lookup against standard.byId [unknown IDs reported, never silently merged]
    --> Status -> fixed STATUS_MAP lookup [unrecognised values reported, never guessed]
    --> safeLinks() [only http/https URLs survive; javascript:/data: rejected]
    --> Layer object (Object.create(null) entries)
    --> layerStore.set() --> localStorage.setItem() [JSON.stringify]

RUNTIME, reload:
  localStorage.getItem() --> JSON.parse() --> reviveLayer()
    [treated as untrusted: __proto__/constructor/prototype keys stripped,
     every field type-checked with a safe fallback]
    --> Layer --> 20 views (overlay rendering)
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
| **Tampering** — hand-edited/stale `localStorage` | `store.svelte.ts` | Mitigated: `reviveLayer()` type-checks every field |
| **Tampering** — committed build artifact silently diverging from `src/` | `bundle-single-file.mjs` | Mitigated: hash-verifies the inlined script against what it signs; this review additionally confirmed the committed file rebuilds byte-identical from source (§6) |
| **Repudiation** | n/a — single-user local tool, nothing to repudiate | Not applicable |
| **Information Disclosure** — assessment data leaving the browser | CSP `connect-src 'none'`, no network code anywhere in `src/app` (confirmed by grep) | Well mitigated |
| **Information Disclosure** — `javascript:`/`data:` evidence link turned into a clickable script | `safeLinks()` in `workbook.ts` | Mitigated: protocol allowlist |
| **Information Disclosure** — raw exception/stack trace from a malformed upload | `zip.ts` | **Found and fixed**, see Finding F-1 |
| **Denial of Service** — zip bomb via crafted `.xlsx` | `zip.ts` | Mitigated: inflated-size cap enforced *during* streaming inflate |
| **Elevation of Privilege** — prototype pollution via upload or `localStorage` | `workbook.ts` (`Object.create(null)`), `store.svelte.ts` (`reviveLayer`) | Mitigated |
| **Elevation of Privilege** — XSS via a crafted control/evidence string rendered unescaped | All Svelte templates | Mitigated: no `{@html}`/`innerHTML`/`outerHTML`/`document.write` anywhere in `src/app` (confirmed by grep) |
| **Elevation of Privilege** — clickjacking of the hosted copy via iframe | CSP delivery mechanism | **Found, not fixed** — architectural, see Recommendations |
| **Supply chain** — compromised/abandoned direct dependency | `package.json` | `d3-sankey` found abandoned (**Finding F-2**, fixed); everything else current (§3) |
| **Supply chain** — unreviewed/broken code reaching the committed artifact | repo process | No CI anywhere in this repo (**Recommendation R-1**, not fixed — out of scope by user decision) |

### Ranked risk profile

1. **No CI/build gate** (Medium likelihood over time, Medium impact): nothing stops a future PR
   from shipping untested or malicious code into the trusted single-file artifact users run.
   Commit messages self-report verification; nothing enforces it. Recommendation only (§5).
2. **Supply chain / dependency currency**: small blast radius (7 packages ship to the browser),
   but `d3-sankey` was 7 years stale. **Fixed** (Finding F-2).
3. **Clickjacking of the hosted copy**: Medium impact, if realized could be used for UI redressing
   against the "Delete my data" or "Upload workbook" controls. Architecturally blocked under the
   current `file://`-compatible, meta-tag-CSP design. Recommendation only (§5).
4. **Malicious `.xlsx` upload**: the one real untrusted-input surface, already heavily hardened;
   residual gap was the zip bounds-check. **Fixed** (Finding F-1). Low residual risk.
5. **CC BY-SA-for-code ambiguity**: Low technical risk, a legal-clarity question for project leads.

## 2. License summary

- Outbound license is consistent everywhere it's declared: repo-root `LICENSE.md` (CC BY-SA 4.0,
  full text, applies "to the entire project content"), `src/package.json`
  (`"license": "CC-BY-SA-4.0"`), and the tool's own README ("Tool and content are CC BY-SA 4.0,
  same as the rest of this repository"). No inconsistency found.
- No per-file SPDX headers exist anywhere in the repo; none were expected or required given the
  single repo-wide license declaration.
- **Flag, not a fix**: CC BY-SA 4.0 is a content license (designed for prose, data, media), not a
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
| `d3-array` | 3.2.5 | 3.2.5 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-force` | 3.0.1 | 3.0.1 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-hierarchy` | 3.1.3 | 3.1.3 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-scale` | 4.0.3 | 4.0.3 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-shape` | 3.2.1 | 3.2.1 | ISC | npm publish 2026-11-03 | Current | None |
| `d3-sankey` | ~~0.12.3~~ | 0.12.3 (npm "latest") | ISC | **GitHub last commit 2019-09-02**, repo not archived but 37 open issues, no activity since | **Abandoned** | **Replaced** with `@plotly/d3-sankey@0.12.3` (Finding F-2) |
| `@plotly/d3-sankey` (new) | 0.12.3 | 0.12.3 | BSD-3-Clause | repo merges through 2026-06-08 | Maintained fork, API-identical | Adopted |

### Dev / build / test tooling

| Package | Installed | Latest | License | Last publish | Status | Action |
|---|---|---|---|---|---|---|
| `vite` | 8.4.2 | 8.4.2 | MIT | 2026-12-08 | Current | None |
| `vitest` | 5.1.2 | 5.1.2 | MIT | 2026-11-30 | Current | None |
| `svelte-check` | 4.7.9 | 4.7.9 | MIT | 2026-11-30 | Current | None |
| `@sveltejs/vite-plugin-svelte` | 7.3.3 | 7.3.3 | MIT | 2026-12-03 | Current | None |
| `jsdom` | 31.0.1 | 31.0.1 | MIT | 2026-11-13 | Current | None |
| `@playwright/test` | 1.65.2 | 1.65.2 | Apache-2.0 | 2026-12-09 | Current | None |
| `typescript` | 6.0.3 | 7.0.2 (major) | Apache-2.0 | n/a | **Intentionally held** — `svelte-check@4.7.9` (itself latest) declares `peerDependencies.typescript: "^5.0.0 \|\| ^6.0.0"`; a bump to 7.x would break `svelte-check` | None — correctly justified, not stale |
| `@types/d3-array`, `@types/d3-force`, `@types/d3-hierarchy`, `@types/d3-sankey`, `@types/d3-scale`, `@types/d3-shape`, `@types/node` | pinned, exact | — | MIT | — | Current, tracks their runtime packages | None |

### Vulnerability scan

`npm audit` and `npm audit --omit=dev` both report **0 vulnerabilities**, both before and after the
`d3-sankey` → `@plotly/d3-sankey` swap. No vendored third-party code, no CDN-loaded scripts (none
exist — CSP `default-src 'none'` would block them anyway and none were found in either the dev
`index.html` or the built `spvs-visualizer.html`), no Docker usage, no GitHub Actions in this repo
to pin.

### License compatibility

Every direct and transitive runtime dependency is MIT, ISC, or BSD-3-Clause — all permissive, all
compatible as inputs to a CC-BY-SA-4.0-licensed project (no copyleft, no "unknown," nothing
requiring replacement under Phase 2's criteria beyond the `d3-sankey` currency swap already made).

## 4. Findings

| ID | Severity | File : line | Threat (§1) | Description | OWASP reference | Fix | Commit |
|---|---|---|---|---|---|---|---|
| F-1 | Low | `src/app/data/zip.ts:93` (pre-fix) | Information Disclosure / malicious-upload DoS-ish robustness gap | A ZIP central-directory entry's `nameLen`/`extraLen`/`commentLen` are read from attacker-controlled bytes and used to slice the entry name with no bounds check. A truncated or crafted `.xlsx` could make that slice run past the buffer, throwing a bare `RangeError` instead of the tool's `ZipError`, skipping `importWorkbook`'s intended "not a readable .xlsx" handling and surfacing a raw exception through the upload path instead. | [OWASP ASVS v5 — V5: Validation, Sanitization and Encoding](https://github.com/OWASP/ASVS) | Added an explicit bounds check (`p + 46 + nameLen + extraLen + commentLen <= data.byteLength`) before the slice, raising `ZipError` like every other malformed-archive case. Added `src/tests/zip.test.ts` with a crafted overrunning central-directory entry, confirmed it reproduces the bare `RangeError` pre-fix and `ZipError` post-fix. | `93ef5d6` |
| F-2 | Medium | `src/package.json` (dependency) | Supply chain / dependency currency | `d3-sankey@0.12.3` is npm's latest published version of that package, but its GitHub repo's last commit was 2019-09-02 (~7 years), with 37 open issues and no maintainer activity since — functionally abandoned, though not formally archived. | [OWASP Dependency-Check / Component Analysis guidance (Top 10 CI/CD Security Risks, CICD-SEC-9: Improper Artifact Integrity Validation)](https://owasp.org/www-project-top-10-ci-cd-security-risks/) | Replaced with `@plotly/d3-sankey@0.12.3`, a maintained BSD-3-Clause fork with an identical export surface (confirmed by inspecting its published source: `sankey`, `sankeyCenter`, `sankeyLeft`, `sankeyRight`, `sankeyJustify`, `sankeyLinkHorizontal`) and real merged PRs through 2026. Verified with a Playwright screenshot diff that the Sankey view renders pixel-identical output before and after. Added `app/plotly-d3-sankey.d.ts` to point the existing `@types/d3-sankey` declarations at the fork's module name. | `c98a631` |
| — | Info | `src/app/data/xlsx.ts:105-108` | Tampering (zip-slip) | `partName` resolution from a relationship `Target` attribute was traced end-to-end: it is only ever used as a lookup key into `ZipArchive`'s `entries` map, which already rejects `..`/leading-`/` entry names at parse time (`zip.ts:96`). No path-traversal is reachable here since nothing is ever written to disk from this value. **Reviewed, no change needed.** | — | — | — |
| — | Info | repo-wide | Information Disclosure (secrets) | Grepped the tool's current tree and its full git history for API keys, tokens, passwords, and private-key markers. The only matches are SPVS control text describing *secrets management as a standard requirement* (e.g. "Secret Masking in Pipeline Logs") and narrative scenario JSON — no actual secret material. **Confirmed clean, evidence-based.** | — | — | — |
| — | Info | `src/app/**`, `src/build/**` | Information Disclosure (logging) | Grepped for `console.*`: the only usage is in the Node build script (`bundle-single-file.mjs:130-131`), logging file sizes and a hash prefix to the local terminal at build time — not browser app code, no assessment data involved. **Confirmed clean.** | — | — | — |
| — | Info | `src/app/**` | Injection (XSS) | Grepped for `innerHTML`, `outerHTML`, `document.write`, `{@html}`, `eval(`, `new Function(` across all app code: zero matches. All dynamic text goes through Svelte's text interpolation (auto-escaped). **Confirmed clean.** | [OWASP XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html) | — | — |
| — | Info | `src/build/bundle-single-file.mjs` | Subprocess / shell injection | Grepped for `child_process`, `exec(`, `spawn(` in both `app/` and `build/`: zero matches. The build script only uses `node:fs`, `node:crypto`, `node:path`. **Confirmed clean.** | — | — | — |
| — | Info | `src/app/layers/store.svelte.ts:41` | Unsafe deserialization | The one `JSON.parse` call in the app (on `localStorage` content) is immediately followed by `reviveLayer()`, which type-checks every field and strips `__proto__`/`constructor`/`prototype` keys before use. `JSON.parse` itself does not execute code; this is the correct pattern. **Confirmed safe, no change needed.** | [OWASP Deserialization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html) | — | — |

## 5. Unfixed items and recommendations

These were identified but deliberately not changed, either because the fix is architecturally
blocked, because it would expand scope beyond this tool's own directory, or because it's a policy
question for project leads rather than a code fix:

- **R-1 — No CI/CD anywhere in this repository.** There is no `.github/workflows` directory at
  all; `npm run check`/`npm test`/`npm run build` are run manually, and commit messages
  self-report the results. **Recommendation**: add a workflow scoped to this tool via a `paths:`
  filter (e.g. `.github/workflows/spvs-webapp-visualizer.yml`) running
  `npm ci && npm run check && npm test && npm run build` on push/PR, with
  `permissions: contents: read` and any marketplace actions pinned to a full commit SHA. Left out
  of this review by explicit user decision, since it touches repo-root `.github/` rather than the
  tool's own directory.
- **R-2 — No Dependabot/Renovate config.** Nothing currently watches for new releases or
  advisories on this tool's exact-pinned dependencies. **Recommendation**: a `.github/dependabot.yml`
  entry scoped to `/community-tools/spvs-webapp-visualizer/src` (npm ecosystem, weekly). Same
  out-of-scope reasoning as R-1.
- **R-3 — Clickjacking / `frame-ancestors`.** The CSP is delivered via a `<meta>` tag (required,
  since `file://` has no HTTP response to carry headers), and browsers explicitly ignore
  `frame-ancestors` when set via `<meta>` — it is HTTP-header-only by spec. Since the built HTML is
  also served from the OWASP Jekyll static site on GitHub Pages, which offers no mechanism to set
  custom response headers, there is currently no way to block iframe-embedding of the hosted copy
  within this architecture. **Recommendation**: if the OWASP site is ever moved off GitHub Pages to
  a host that supports custom headers, add `X-Frame-Options: DENY` and/or a header-delivered
  `frame-ancestors 'none'` at that layer. Not fixable from within this tool's own files today.
- **R-4 — CC BY-SA 4.0 applied to code.** Noted in §2. A licensing-policy question for OWASP
  project leads, not a unilateral change for this review to make.
- **R-5 — No linter (ESLint/Prettier).** Only TypeScript strict mode and `svelte-check` are
  enforced; there's no automated style/correctness linting. **Recommendation**: introduce
  `eslint` + `typescript-eslint` + `eslint-plugin-svelte` with a `lint` script, as its own
  follow-up PR — a new tool and its own version/config decisions don't belong folded into a
  security-fix commit series.
- **R-6 — `SECURITY.md` is minimal.** Repo-root file (255 bytes): an email-the-leaders instruction,
  no PGP key, no disclosure SLA. Repo-wide governance, left to project leads rather than changed by
  a tool-scoped review.

## 6. Baseline vs. final build and test results

| Check | Baseline (before any change) | Final (after F-1 and F-2) |
|---|---|---|
| `npm install` | 126 packages, 0 vulnerabilities | 126 packages, 0 vulnerabilities |
| `npm audit` / `--omit=dev` | 0 vulnerabilities | 0 vulnerabilities |
| `npm run check` (svelte-check) | 291 files, 0 errors, 0 warnings | 293 files (+2: new test file, new `.d.ts` shim), 0 errors, 0 warnings |
| `npm test` (vitest) | 6 test files, 101 passed / 3 skipped (104 total) | 7 test files, 102 passed / 3 skipped (105 total) — the 3 skips are the pre-existing, documented skip-if-sibling-tool-absent cases, unrelated to this review |
| `npm run build` | Succeeds; output is **byte-identical** to the committed `spvs-visualizer.html` | Succeeds; confirmed via Playwright that the Sankey view (the only view touched by F-2) renders pixel-identical output before/after the swap |

No baseline regressed at any point; nothing was reverted.

---

## Summary

Reviewed `community-tools/spvs-webapp-visualizer` end to end: threat model, licensing, dependency
currency, and a security-focused code read of its one untrusted-input path (`.xlsx` upload) and its
`localStorage` persistence. The codebase was already well-hardened (zip-bomb defenses, no XXE, no
XSS sinks, prototype-pollution guards, a strict sha256-pinned CSP, no secrets, no network calls).

Two things were fixed and committed on `security-review-spvs-webapp-visualizer`:
1. A ZIP parser bounds-check gap that let a malformed upload throw a raw, uncaught error instead of
   the tool's normal error message (`93ef5d6`).
2. `d3-sankey`, abandoned upstream since 2019, swapped for the actively maintained, API-identical
   `@plotly/d3-sankey` fork — verified pixel-identical rendering before/after (`c98a631`).

Full report, dependency table, and findings are in `SECURITY_REVIEW.md`.

Needs a human decision: whether to add the scoped CI workflow and Dependabot config (left out of
this review since they'd touch repo-root `.github/`, not this tool's directory), and whether OWASP
project leads want to revisit CC BY-SA 4.0 as a license for code. The clickjacking gap (R-3) has no
available fix under the current GitHub-Pages-hosted, `file://`-compatible architecture.
