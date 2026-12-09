# Security Review — spvs-webapp-visualizer

Current state as of 2026-12-09. Scope: `community-tools/spvs-webapp-visualizer` only.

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
        entry lengths bounds-checked]
    --> DOMParser XML parse [xlsx.ts: no XXE, <parsererror> checked, cell column index
        bounds-checked against Excel's real ceiling before use]
    --> row -> Req ID lookup against standard.byId [unknown IDs reported, never silently merged]
    --> Status -> STATUS_MAP lookup via hasOwnProperty guard [unrecognised values reported,
        never guessed]
    --> safeLinks() [only http/https URLs survive; javascript:/data: rejected]
    --> Layer object (Object.create(null) entries)
    --> layerStore.set() --> localStorage.setItem() [JSON.stringify]

RUNTIME, reload:
  localStorage.getItem() --> JSON.parse() --> reviveLayer()
    [treated as untrusted: __proto__/constructor/prototype keys stripped,
     every field type-checked with a safe fallback, status validated against
     the known Status set via isStatus()]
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

| Threat | Boundary / file | Current status |
|---|---|---|
| **Spoofing** | n/a — no auth, no identity in this tool | Not applicable |
| **Tampering** — malicious `.xlsx` altering displayed assessment state | `workbook.ts`, `xlsx.ts`, `zip.ts` | Mitigated: size cap, zip-bomb cap, unknown-ID/status reporting instead of silent acceptance |
| **Tampering** — hand-edited/stale `localStorage` | `store.svelte.ts` | Mitigated: `reviveLayer()` type-checks every field, including status against the known set via `isStatus()` |
| **Tampering** — committed build artifact silently diverging from `src/` | `bundle-single-file.mjs` | Mitigated: hash-verifies the inlined script against what it signs; rebuilding from source reproduces the committed artifact byte-for-byte (§6) |
| **Repudiation** | n/a — single-user local tool, nothing to repudiate | Not applicable |
| **Information Disclosure** — assessment data leaving the browser | CSP `connect-src 'none'`, no network code anywhere in `src/app` | Mitigated |
| **Information Disclosure** — `javascript:`/`data:` evidence link turned into a clickable script | `safeLinks()` in `workbook.ts` | Mitigated: protocol allowlist |
| **Information Disclosure** — raw exception/stack trace from a malformed upload | `zip.ts` | Mitigated: central-directory entry lengths are bounds-checked before use, raising the tool's own error type |
| **Denial of Service** — zip bomb via crafted `.xlsx` | `zip.ts` | Mitigated: inflated-size cap enforced *during* streaming inflate |
| **Denial of Service** — out-of-range cell column reference growing an array toward billions of elements | `xlsx.ts` | Mitigated: column index bounds-checked against Excel's real ceiling (16384) before use |
| **Elevation of Privilege** — prototype pollution / type confusion via upload or `localStorage` | `workbook.ts`, `store.svelte.ts` | Mitigated: `Object.create(null)` entries, own-property-guarded status lookups, status validated against the known set on both the upload and reload paths |
| **Elevation of Privilege** — XSS via a crafted control/evidence string rendered unescaped | All Svelte templates | Mitigated: no `{@html}`/`innerHTML`/`outerHTML`/`document.write` anywhere in `src/app` |
| **Elevation of Privilege** — clickjacking of the hosted copy via iframe | CSP delivery mechanism | **Not mitigated** — architectural, see §5 |
| **Supply chain** — compromised/abandoned direct dependency | `package.json` | No abandoned dependencies currently in the tree (§3) |
| **Supply chain** — declared but unused dependencies | `package.json` | `d3-array`, `d3-force`, `d3-scale` are declared runtime dependencies with zero imports anywhere in `src/app` (§5) |
| **Supply chain** — unreviewed/broken code reaching the committed artifact | repo process | No CI anywhere in this repo (§5) |

### Ranked risk profile

1. **No CI/build gate** (Medium likelihood over time, Medium impact): nothing stops a future PR
   from shipping untested or malicious code into the trusted single-file artifact users run.
   Commit messages self-report verification; nothing enforces it.
2. **Clickjacking of the hosted copy**: Medium impact, if realized could be used for UI redressing
   against the "Delete my data" or "Upload workbook" controls. Architecturally blocked under the
   current `file://`-compatible, meta-tag-CSP design (§5).
3. **Malicious `.xlsx` upload**: the one real untrusted-input surface. Heavily hardened — size
   cap, zip-bomb cap, bounded column indices, allowlisted evidence links, status validated against
   a known set on both the upload and `localStorage`-reload paths. Residual risk is low.
4. **Supply chain / dependency currency**: small blast radius (5 packages ship to the browser).
   All current. One hygiene gap: three declared dependencies are unused (§5).
5. **CC BY-SA-for-code ambiguity**: Low technical risk, a legal-clarity question for project leads.

## 2. License summary

- Outbound license is consistent everywhere it's declared: repo-root `LICENSE.md` (CC BY-SA 4.0,
  full text, applies "to the entire project content"), `src/package.json`
  (`"license": "CC-BY-SA-4.0"`), and the tool's own README ("Tool and content are CC BY-SA 4.0,
  same as the rest of this repository"). No inconsistency.
- No per-file SPDX headers exist anywhere in the repo; none are expected given the single
  repo-wide license declaration.
- CC BY-SA 4.0 is a content license (designed for prose, data, media), not a software license —
  it has no patent grant and its ShareAlike obligations are not written with compiled/bundled code
  in mind. This repo uses it for code as well as the SPVS standard text itself. That's a
  pre-existing, repo-wide decision outside this tool's own directory, noted here for OWASP
  project leads to consider.

## 3. Dependencies

Live-looked-up via `npm view` (npm registry) and the GitHub REST API on 2026-12-09.

### Ships to the browser (production)

| Package | Version | License | Last activity | Status |
|---|---|---|---|---|
| `svelte` | 5.60.2 | MIT | npm publish 2026-12-04 | Current |
| `d3-hierarchy` | 3.1.3 | ISC | npm publish 2026-11-03 | Current, used by the sunburst view |
| `d3-shape` | 3.2.1 | ISC | npm publish 2026-11-03 | Current, used by the sunburst view |
| `d3-array` | 3.2.5 | ISC | npm publish 2026-11-03 | Current, but **zero imports anywhere in `src/app`** |
| `d3-force` | 3.0.1 | ISC | npm publish 2026-11-03 | Current, but **zero imports anywhere in `src/app`** |
| `d3-scale` | 4.0.3 | ISC | npm publish 2026-11-03 | Current, but **zero imports anywhere in `src/app`** |

### Dev / build / test tooling

| Package | Version | License | Last publish | Status |
|---|---|---|---|---|
| `vite` | 8.4.2 | MIT | 2026-12-08 | Current |
| `vitest` | 5.1.2 | MIT | 2026-11-30 | Current |
| `svelte-check` | 4.7.9 | MIT | 2026-11-30 | Current |
| `@sveltejs/vite-plugin-svelte` | 7.3.3 | MIT | 2026-12-03 | Current |
| `jsdom` | 31.0.1 | MIT | 2026-11-13 | Current |
| `@playwright/test` | 1.65.2 | Apache-2.0 | 2026-12-09 | Current |
| `typescript` | 6.0.3 | Apache-2.0 | n/a | Held below latest (7.0.2): `svelte-check@4.7.9` (itself latest) requires `typescript ^5 \|\| ^6`. Correctly justified, not stale. |
| `@types/d3-array`, `@types/d3-force`, `@types/d3-hierarchy`, `@types/d3-scale`, `@types/d3-shape`, `@types/node` | pinned, exact | MIT | — | Current, track their runtime packages |

### Vulnerability scan

`npm audit` and `npm audit --omit=dev` both report 0 vulnerabilities. No vendored third-party
code, no CDN-loaded scripts (CSP `default-src 'none'` would block them regardless, and none are
present in either the dev `index.html` or the built `spvs-visualizer.html`), no Docker usage, no
GitHub Actions in this repo to pin.

### License compatibility

Every direct and transitive runtime dependency is MIT or ISC — all permissive, all compatible as
inputs to a CC-BY-SA-4.0-licensed project. No copyleft, no unlicensed or unknown-license
packages.

## 4. Security controls on the untrusted-input path

The `.xlsx` workbook upload is the tool's only attacker-influenced input. Current protections, by
file:

- `src/app/data/zip.ts` — a 2 MB upload cap; entry-count and total-inflated-size caps checked
  *during* streaming inflate, so a zip bomb is rejected before it is expanded; encrypted and
  ZIP64 archives refused; entry names containing `..` or a leading `/` rejected; central-directory
  entry name/extra/comment lengths bounds-checked against the buffer before being read, so a
  truncated or crafted archive raises the tool's own `ZipError` instead of an unhandled exception.
- `src/app/data/xlsx.ts` — XML parsed with the platform's `DOMParser`, which does not resolve
  external entities (no XXE path); cell column references are bounds-checked against Excel's real
  column ceiling (16384) before being used to size an array, preventing a crafted reference (e.g.
  `r="AAAAAAAAAAAAAAAAAAAA1"`) from growing an array toward billions of elements.
- `src/app/layers/workbook.ts` — unknown Req IDs and unknown Status values are reported to the
  user rather than silently dropped or guessed; the `STATUS_MAP` lookup is guarded with an
  explicit own-property check so a Status cell of `"__proto__"` cannot read back the map's
  prototype in place of `undefined`; evidence links are filtered through `safeLinks()`, which
  keeps only `http:`/`https:` URLs so a `javascript:` URL can never reach a rendered link; layer
  entries are built on `Object.create(null)`.
- `src/app/layers/store.svelte.ts` — `localStorage` content is treated with the same suspicion as
  an upload: `__proto__`/`constructor`/`prototype` keys are stripped from entry IDs, every field
  is type-checked with a safe fallback, and status is validated against the known `Status` set via
  `isStatus()` rather than merely checked for being a string.

Also reviewed and confirmed clean across the whole `src/app` and `src/build` trees:

- No secrets in the working tree or git history (checked with `detect-secrets`, `trufflehog`
  regex and entropy modes, and targeted pattern search). The one automated hit is the page's own
  CSP sha256 script hash in the built HTML — a public integrity value by design, not a secret.
- No `console.*` logging of application data; the only usage is in the Node build script, logging
  file sizes and a hash prefix at build time.
- No `innerHTML`, `outerHTML`, `document.write`, `{@html}`, `eval(`, or `new Function(` anywhere
  in app code — all dynamic text goes through Svelte's auto-escaped interpolation.
- No subprocess or shell usage (`child_process`, `exec`, `spawn`) anywhere; the build script only
  uses `node:fs`, `node:crypto`, `node:path`.
- The one `JSON.parse` call in the app (on `localStorage` content) is immediately followed by
  full field-by-field validation; this is the correct pattern for untrusted deserialization.
- `xlsx.ts`'s relationship-`Target`-to-part-name resolution cannot zip-slip: it is only ever used
  as a lookup key into `ZipArchive`'s entries map, which already rejects `..`/leading-`/` names at
  parse time.

References: [OWASP ASVS](https://github.com/OWASP/ASVS) (input validation),
[Denial of Service Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html),
[Input Validation Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html),
[XSS Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html),
[Deserialization Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html).

## 5. Accepted risks and recommendations

- **No CI/CD.** There is no `.github/workflows` directory in this repo; `npm run check`/
  `npm test`/`npm run build` are run manually. Recommendation: a workflow scoped to this tool via
  a `paths:` filter, running `npm ci && npm run check && npm test && npm run build` on push/PR,
  with `permissions: contents: read` and any marketplace actions pinned to a full commit SHA.
  Out of scope for a tool-directory-scoped review since it lives under repo-root `.github/`.
- **No Dependabot/Renovate.** Nothing currently watches for new releases or advisories on this
  tool's exact-pinned dependencies. Recommendation: a `.github/dependabot.yml` entry scoped to
  `/community-tools/spvs-webapp-visualizer/src` (npm ecosystem, weekly). Same out-of-scope
  reasoning.
- **Clickjacking / `frame-ancestors`.** The CSP is delivered via a `<meta>` tag (required, since
  `file://` has no HTTP response to carry headers), and browsers ignore `frame-ancestors` when set
  via `<meta>` — it is HTTP-header-only by spec. The built HTML is also served from the OWASP
  Jekyll static site on GitHub Pages, which has no mechanism to set custom response headers, so
  there is currently no way to block iframe-embedding of the hosted copy. Recommendation: if the
  OWASP site ever moves off GitHub Pages to a host that supports custom headers, add
  `X-Frame-Options: DENY` and/or a header-delivered `frame-ancestors 'none'` there. Not fixable
  from within this tool's own files today.
- **CC BY-SA 4.0 applied to code.** See §2. A licensing-policy question for OWASP project leads.
- **No linter.** Only TypeScript strict mode and `svelte-check` are enforced; there is no
  committed ESLint/Prettier config. Recommendation: `eslint` + `typescript-eslint` +
  `eslint-plugin-svelte` + `eslint-plugin-security`, as its own follow-up change with its own
  version and config decisions.
- **Three unused dependencies.** `d3-array`, `d3-force`, and `d3-scale` are declared runtime
  dependencies in `package.json` with zero imports anywhere in `src/app`. Recommendation: remove
  them from `dependencies` and regenerate the lockfile, consistent with the project's own stated
  policy of keeping this list exact.
- **`SECURITY.md` (repo root)** has only an email-the-leaders contact instruction beyond the
  Security Review section: no PGP key, no disclosure SLA. Repo-wide governance, left to project
  leads rather than changed by a tool-scoped review.

## 6. Baseline

Current results, from `community-tools/spvs-webapp-visualizer/src`:

| Check | Result |
|---|---|
| `npm install` | 118 packages, 0 vulnerabilities |
| `npm audit` / `--omit=dev` | 0 vulnerabilities |
| `npm run check` (svelte-check) | 280 files, 0 errors, 0 warnings |
| `npm test` (vitest) | 8 test files, 102 passed, 3 skipped (the 3 skips are the documented skip-if-sibling-tool-absent cases) |
| `npm run build` | Succeeds; output is byte-identical to the committed `spvs-visualizer.html` |

To re-run: `cd community-tools/spvs-webapp-visualizer/src && npm install && npm run check && npm test && npm run build`, then diff the produced `spvs-visualizer.html` against the committed copy.
