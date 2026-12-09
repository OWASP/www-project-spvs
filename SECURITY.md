# Reporting Issues
Contact the project leaders listed on the project webpage to report security issues

### Leaders
* [Farshad Abasi](mailto:farshad.abasi@owasp.org)
* [Cameron W](mailto:cameron.w@owasp.org)
* [Evan Borysko](mailto:evan.borysko@owasp.org)

## Security Review

This section covers community-tools/spvs-webapp-visualizer. Review date 2026-12-09.

### Overview

This is a security review of the spvs-webapp-visualizer tool, completed 2026-12-09. The tool is a browser based visualizer for the OWASP Secure Pipeline Verification Standard (SPVS) 2.0, built with Svelte and D3 and shipped as a single self contained HTML file with no server component. It runs entirely on the local machine, opened directly from disk or loaded as a static page, and makes no outbound network connections at all (its Content Security Policy sets connect-src to none). The main trust boundary is a user uploaded .xlsx workbook, the only path through which external, potentially crafted data enters the tool; a secondary boundary is the browser's localStorage, which the tool treats with the same level of suspicion as an upload. The realistic worst case found in this review was a crafted .xlsx file hanging or crashing the browser tab, or a tampered localStorage entry silently corrupting the user's own stored assessment data; neither path reaches code execution, credential access, or anything outside the user's own browser tab.

### Dependencies

Repo license: CC BY SA 4.0 (Creative Commons Attribution ShareAlike 4.0 International), declared in the repository's LICENSE.md and in this tool's package.json.

Data collected 2026-12-09 from the npm registry and the GitHub REST API. Support criteria: a dependency is current if it has at least one commit and at least one published release within the 3 months before the review date, meaning between 2026-09-09 and 2026-12-09. 149 dependencies were inventoried from community-tools/spvs-webapp-visualizer/src/package-lock.json, direct and transitive. 76 meet both currency requirements. 73 do not meet the release requirement; each is noted individually below and accepted as an exception rather than replaced, for the reasons given in its row. All licenses found are MIT, ISC, BSD-2-Clause, BSD-3-Clause, Apache-2.0, BlueOak-1.0.0, or MPL-2.0 (lightningcss only). All are compatible with the repo license for unmodified use as upstream dependencies; none are GPL, AGPL, LGPL, or SSPL, and none are unlicensed or of unknown license. npm audit reports 0 known vulnerabilities across the full dependency tree, both including and excluding dev dependencies.

| Name | Version | Release date | License | Compatible | Notes |
|---|---|---|---|---|---|
| @exodus/bytes | 1.16.0 | 2026-09-22 | MIT | yes |  |
| @jridgewell/gen-mapping | 0.3.13 | 2025-08-12 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @jridgewell/remapping | 2.3.5 | 2025-08-12 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @jridgewell/resolve-uri | 3.1.3 | 2026-11-13 | MIT | yes |  |
| @jridgewell/sourcemap-codec | 1.6.0 | 2026-08-28 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @jridgewell/trace-mapping | 0.3.31 | 2025-09-10 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @oxc-project/types | 0.161.0 | 2026-11-30 | MIT | yes |  |
| @playwright/test | 1.65.2 | 2026-12-01 | Apache-2.0 | yes |  |
| @plotly/d3-sankey | 0.12.3 | 2026-06-08 | BSD-3-Clause | yes | direct dependency, replaced abandoned d3-sankey (last commit 2019); no commit or release in 3 months but is the actively maintained fork with an identical API; compared against visx/sankey and d3-sankey-diagram, neither is both current and API-compatible without a rewrite; accepted as an exception, see Security Notes |
| @rolldown/binding-android-arm-eabi | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-android-arm64 | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-darwin-arm64 | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-darwin-x64 | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-freebsd-x64 | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-arm-gnueabihf | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-arm64-gnu | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-arm64-musl | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-ppc64-gnu | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-s390x-gnu | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-x64-gnu | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-linux-x64-musl | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-openharmony-arm64 | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-wasm32-wasi | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-win32-arm64-msvc | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/binding-win32-x64-msvc | 1.4.0 | 2026-12-02 | MIT | yes |  |
| @rolldown/pluginutils | 1.1.1 | 2026-11-13 | MIT | yes |  |
| @sveltejs/acorn-typescript | 1.0.13 | 2026-08-13 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @sveltejs/load-config | 0.2.3 | 2026-08-11 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @sveltejs/vite-plugin-svelte | 7.3.3 | 2026-12-03 | MIT | yes |  |
| @types/chai | 5.2.3 | 2025-10-20 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-array | 3.2.2 | 2025-09-12 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-force | 3.0.10 | 2024-06-17 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-hierarchy | 3.1.7 | 2024-03-18 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-path | 3.1.1 | 2025-02-04 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-path | 1.0.11 | 2023-11-07 | MIT | yes | type-only, bundled by @types/d3-sankey; no runtime presence |
| @types/d3-sankey | 0.12.5 | 2025-11-16 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-scale | 4.0.9 | 2025-02-05 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-shape | 1.3.12 | 2023-11-21 | MIT | yes | type-only, bundled by @types/d3-sankey; no runtime presence |
| @types/d3-shape | 3.2.0 | 2026-08-21 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/d3-time | 3.0.4 | 2024-11-25 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/deep-eql | 4.0.2 | 2023-11-07 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| @types/estree | 1.0.11 | 2026-11-25 | MIT | yes |  |
| @types/node | 26.6.11 | 2026-11-26 | MIT | yes |  |
| @vitest/mocker | 5.1.2 | 2026-11-25 | MIT | yes |  |
| @vitest/spy | 5.1.2 | 2026-11-25 | MIT | yes |  |
| acorn | 8.19.0 | 2026-10-05 | MIT | yes |  |
| aria-query | 5.3.1 | 2024-09-12 | Apache-2.0 | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| assertion-error | 2.0.1 | 2023-10-18 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| axobject-query | 4.1.0 | 2024-07-15 | Apache-2.0 | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| bcp-47 | 2.1.2 | 2026-10-21 | MIT | yes |  |
| bcp-47-match | 2.0.3 | 2022-11-15 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| chai | 6.3.0 | 2026-09-30 | MIT | yes |  |
| chokidar | 4.0.3 | 2024-12-18 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| clsx | 2.1.1 | 2024-04-23 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| d3-array | 2.12.1 | 2021-03-24 | BSD-3-Clause | yes | bundled by @plotly/d3-sankey; no release in 3 months; tiny stable geometry utility, no untrusted-input parsing; accepted as part of the d3-sankey exception |
| d3-array | 3.2.5 | 2026-11-03 | ISC | yes |  |
| d3-color | 3.1.1 | 2026-11-03 | ISC | yes |  |
| d3-dispatch | 3.0.2 | 2026-11-03 | ISC | yes |  |
| d3-force | 3.0.1 | 2026-11-03 | ISC | yes |  |
| d3-format | 3.1.3 | 2026-11-03 | ISC | yes |  |
| d3-hierarchy | 3.1.3 | 2026-11-03 | ISC | yes |  |
| d3-interpolate | 3.0.2 | 2026-11-03 | ISC | yes |  |
| d3-path | 1.0.9 | 2019-11-16 | BSD-3-Clause | yes | bundled by @plotly/d3-sankey; no release in 3 months; accepted as part of the d3-sankey exception |
| d3-path | 3.1.1 | 2026-11-03 | ISC | yes |  |
| d3-quadtree | 3.0.2 | 2026-11-03 | ISC | yes |  |
| d3-scale | 4.0.3 | 2026-11-03 | ISC | yes |  |
| d3-shape | 1.3.7 | 2019-11-16 | BSD-3-Clause | yes | bundled by @plotly/d3-sankey; no release in 3 months; accepted as part of the d3-sankey exception |
| d3-shape | 3.2.1 | 2026-11-03 | ISC | yes |  |
| d3-time | 3.1.1 | 2026-11-03 | ISC | yes |  |
| d3-time-format | 4.1.1 | 2026-11-03 | ISC | yes |  |
| d3-timer | 3.0.2 | 2026-11-03 | ISC | yes |  |
| data-urls | 8.0.0 | 2026-10-04 | MIT | yes |  |
| decimal.js | 10.6.0 | 2025-07-06 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| detect-libc | 2.1.2 | 2025-10-05 | Apache-2.0 | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| devalue | 6.0.4 | 2026-11-24 | MIT | yes |  |
| entities | 9.0.0 | 2026-10-29 | BSD-2-Clause | yes |  |
| es-module-lexer | 2.3.2 | 2026-08-17 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| esm-env | 1.2.2 | 2025-01-08 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| esrap | 2.4.2 | 2026-11-17 | MIT | yes |  |
| estree-walker | 3.0.3 | 2023-01-20 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| expect-type | 1.4.0 | 2026-06-25 | Apache-2.0 | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| fdir | 6.5.0 | 2025-08-14 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| fsevents | 2.3.3 | 2023-08-21 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| html-encoding-sniffer | 7.0.0 | 2026-09-21 | MIT | yes |  |
| internmap | 1.0.1 | 2021-03-10 | ISC | yes | bundled by @plotly/d3-sankey; no release in 3 months; accepted as part of the d3-sankey exception |
| internmap | 2.0.3 | 2021-09-20 | ISC | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| is-alphabetical | 2.0.1 | 2021-11-04 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| is-alphanumerical | 2.0.1 | 2021-11-04 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| is-decimal | 2.0.1 | 2021-11-04 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| is-potential-custom-element-name | 1.0.1 | 2021-04-07 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| is-reference | 3.0.3 | 2024-11-12 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| jsdom | 31.0.1 | 2026-11-13 | MIT | yes |  |
| lightningcss | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | weak file-level copyleft; used unmodified as vite build tooling, never redistributed, so no reciprocal obligation; no release in 3 months, no direct control |
| lightningcss-android-arm64 | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-darwin-arm64 | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-darwin-x64 | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-freebsd-x64 | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-linux-arm-gnueabihf | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-linux-arm64-gnu | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-linux-arm64-musl | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-linux-x64-gnu | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-linux-x64-musl | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-win32-arm64-msvc | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| lightningcss-win32-x64-msvc | 1.33.0 | 2026-07-20 | MPL-2.0 | yes | platform-specific native binary for lightningcss above, same reasoning |
| locate-character | 3.0.0 | 2023-06-15 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| lru-cache | 11.5.4 | 2026-11-29 | BlueOak-1.0.0 | yes |  |
| magic-string | 1.4.5 | 2026-10-27 | MIT | yes |  |
| magic-string | 0.30.21 | 2025-10-24 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| mri | 1.2.0 | 2021-09-12 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| nanoid | 3.3.20 | 2026-10-05 | MIT | yes |  |
| napi-windows-process-start-time | 0.1.0 | 2026-11-13 | MIT | yes |  |
| obug | 3.0.0 | 2026-09-09 | MIT | yes |  |
| parse5 | 8.1.1 | 2026-11-07 | MIT | yes |  |
| parse5-parser-stream | 8.1.1 | 2026-11-07 | MIT | yes |  |
| picocolors | 1.1.1 | 2024-10-16 | ISC | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| picomatch | 4.0.7 | 2026-08-24 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| playwright | 1.65.2 | 2026-12-01 | Apache-2.0 | yes |  |
| playwright-core | 1.65.2 | 2026-12-01 | Apache-2.0 | yes |  |
| postcss | 8.5.34 | 2026-11-27 | MIT | yes |  |
| punycode | 2.3.1 | 2023-10-30 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| readdirp | 4.1.2 | 2025-02-14 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| rolldown | 1.4.0 | 2026-12-02 | MIT | yes |  |
| sade | 1.8.1 | 2022-01-06 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| saxes | 6.0.0 | 2021-11-07 | ISC | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| source-map-js | 1.3.0 | 2026-11-29 | BSD-3-Clause | yes |  |
| std-env | 4.3.0 | 2026-09-29 | MIT | yes |  |
| svelte | 5.60.2 | 2026-12-04 | MIT | yes |  |
| svelte-check | 4.7.9 | 2026-11-30 | MIT | yes |  |
| tinybench | 6.2.5 | 2026-11-23 | MIT | yes |  |
| tinyexec | 1.5.1 | 2026-12-06 | MIT | yes |  |
| tinyglobby | 0.2.17 | 2026-05-30 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| tldts | 7.6.6 | 2026-12-06 | MIT | yes |  |
| tldts-core | 7.6.6 | 2026-12-06 | MIT | yes |  |
| tough-cookie | 6.1.0 | 2026-11-06 | BSD-3-Clause | yes |  |
| tr46 | 7.0.0 | 2026-10-04 | MIT | yes |  |
| typescript | 6.0.3 | 2026-04-16 | Apache-2.0 | yes | direct dependency, intentionally held below the latest 7.0.2; svelte-check 4.7.9 (itself the latest version) requires typescript ^5 or ^6; accepted as an exception until svelte-check adds 7.x support |
| undici | 8.14.1 | 2026-12-04 | MIT | yes |  |
| undici-types | 8.9.0 | 2026-07-24 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| vite | 8.4.2 | 2026-12-08 | MIT | yes |  |
| vitefu | 1.1.4 | 2026-11-17 | MIT | yes |  |
| vitest | 5.1.2 | 2026-11-25 | MIT | yes |  |
| w3c-xmlserializer | 6.0.0 | 2026-09-21 | MIT | yes |  |
| webidl-conversions | 8.0.1 | 2026-01-02 | BSD-2-Clause | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| whatwg-mimetype | 5.0.0 | 2026-01-20 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| whatwg-url | 17.3.0 | 2026-10-14 | MIT | yes |  |
| why-is-node-running | 3.2.1 | 2024-10-29 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| xml-name-validator | 5.0.0 | 2023-11-12 | Apache-2.0 | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| xmlchars | 2.2.0 | 2019-09-06 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |
| zimmerframe | 1.1.5 | 2026-09-01 | MIT | yes | no release in the last 3 months; stable small utility pulled in transitively, no direct control, no known advisories |

### Security Notes

Threat model summary

- Assets: the user's own self assessment data (status, notes, evidence links), held only in the browser's localStorage; the integrity of the SPVS control text and framework mappings shown to the user; availability of the tool itself.
- Trust boundaries: an uploaded .xlsx file's bytes entering the app; localStorage content read back into the app on load; the npm dependency tree entering the build.
- Top risks: a crafted .xlsx file causing a hang, crash, or data corruption (addressed, see Findings and fixes below); a compromised or abandoned direct dependency (one case, see Dependencies table, accepted as an exception); no automated build or test gate in this repository, so a future change could regress a fix silently (accepted, see Assumptions and constraints; CI configuration was out of scope for this review).
- Realistic worst case: the tool hangs or crashes the browser tab on a small, crafted .xlsx file, or a tampered localStorage entry silently corrupts displayed assessment data. Neither reaches code execution or data outside the browser tab.

Findings and fixes

- High. Uncontrolled resource consumption in .xlsx cell reference parsing, src/app/data/xlsx.ts. A crafted cell reference such as r="AAAAAAAAAAAAAAAAAAAA1" produced a column index far beyond Excel's own column limit, causing an attempt to grow a row array toward billions of elements, which hung the tab and then threw an uncaught error. Fixed by rejecting any column index beyond Excel's real ceiling of 16384 before it is used. OWASP reference: https://cheatsheetseries.owasp.org/cheatsheets/Denial_of_Service_Cheat_Sheet.html
- Medium. Plain object lookup let a Status cell of "__proto__" bypass unknown status detection, src/app/layers/workbook.ts. The lookup read the mapping object's own prototype instead of undefined, so an object was stored as a control's status instead of the value being reported as unrecognised. Fixed with an explicit own property check. Same class of issue as CWE-1321. OWASP reference: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- Medium. localStorage status values were not validated against the known Status set, src/app/layers/store.svelte.ts. A tampered or hand edited localStorage entry could set an arbitrary string as a control's status, including "__proto__". A type guard for exactly this check, isStatus(), already existed in the codebase but was never used here. Wired it in. OWASP reference: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- Low. Malformed ZIP central directory entries could throw an unhandled, generic error instead of the tool's own error type, src/app/data/zip.ts. A truncated or crafted archive with an out of range name length threw a raw error that skipped the importer's normal "not a readable .xlsx" handling. Fixed by validating entry name, extra, and comment lengths against the buffer before reading. OWASP reference: https://cheatsheetseries.owasp.org/cheatsheets/Input_Validation_Cheat_Sheet.html
- Medium, dependency. d3-sankey, the original Sankey layout library, had no commit since 2019. Replaced with the actively maintained @plotly/d3-sankey fork, same API, confirmed with a pixel identical rendering before and after the swap. OWASP reference: https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/

Each fix above has a unit test and its own commit on the review branch; none change the tool's public behavior for any input that was previously well formed.

Secrets

- Scanned the working tree and the tool's full git history with detect-secrets, trufflehog (regex and entropy modes), and a targeted manual pattern search for API keys, tokens, passwords, private keys, and connection strings.
- No real secrets were found. The only automated hit was the page's own Content Security Policy script hash in the built HTML file, a public integrity value by design, not a secret.
- No manual action is required. Nothing needs rotation and no history rewrite is needed.

Assumptions and constraints

- This tool is a static, local only HTML file with no server process; it is not designed or hardened for internet facing exposure, consistent with this review's scope.
- The existing Content Security Policy already blocks all outbound network activity (connect-src set to none); this review did not change that behavior, only verified it.
- CI configuration, GitHub Actions, release process, container or infrastructure config, and repo settings were out of scope and were not reviewed or modified.
- Every fix in this review preserves exact existing output for any input that was already well formed; only previously unreachable, malformed, or crafted input is now rejected with an error instead of hanging, crashing, or silently corrupting data.

Accepted risks and unfixed items

- @plotly/d3-sankey and the old d3-array, d3-path, d3-shape, and internmap versions it bundles have had no commit or release in the last 3 months. It remains the best available replacement for the abandoned original d3-sankey; no current, API compatible alternative exists (visx/sankey and d3-sankey-diagram were both considered and rejected, see the Dependencies table). Risk is low: a narrow layout math library that never parses untrusted input directly.
- 72 further transitive dependencies have had no release in the last 3 months (see the Dependencies table for each). All are small, stable utility libraries pulled in by direct dependencies such as vite, vitest, svelte-check, playwright, and jsdom, not controllable without replacing those tools outright, and none carry a known vulnerability per npm audit. Risk is low.
- typescript is held at 6.0.3 rather than the latest 7.0.2, because svelte-check 4.7.9, itself the latest version, requires typescript ^5 or ^6. Revisit when svelte-check adds 7.x support.
- No automated SAST tool ran cleanly in the environment used for this review. semgrep's engine crashed on every input tried, including a trivial one line file, independent of file size or content, which points to an environment limitation rather than a code issue. eslint-plugin-security was used in its place, and every warning it produced was reviewed by hand; two led to the findings above, the rest were confirmed as false positives (array index access, or object key access gated by a fixed allow list or already null prototype).
- No lint configuration (ESLint or Prettier) exists for this project beyond TypeScript's own strict mode and svelte-check. Adding one is a larger, separate change with its own version and configuration decisions, left for a future change.

Maintenance

- Baseline: cd community-tools/spvs-webapp-visualizer/src, then npm install, npm run check, npm test, npm run build. Diff the produced spvs-visualizer.html against the committed copy to confirm the build still reproduces it exactly.
- Dependency currency and vulnerabilities: from the same directory, npm audit and npm outdated. Cross check anything flagged against the OSV database and the GitHub Advisory Database.
- Secrets: detect-secrets scan community-tools/spvs-webapp-visualizer --all-files --exclude-files node_modules, and trufflehog --regex --entropy=False --repo_path . file://<path to repo>, scoped to this tool's commits with --since_commit.
- SAST: prefer semgrep (pip install semgrep) with the p/owasp-top-ten and language specific rulesets if it runs cleanly in the environment used. If it does not, eslint-plugin-security is a working fallback: install eslint, eslint-plugin-security, and @typescript-eslint/parser, then run eslint against src/app and src/build with the recommended security rules enabled.
- When any dependency is updated, rerun the full baseline above, rerun npm audit, and recheck whether @plotly/d3-sankey or any transitive dependency flagged in the Dependencies table now has a current, API compatible replacement.
