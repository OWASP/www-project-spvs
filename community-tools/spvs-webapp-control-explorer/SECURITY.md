# Security Review

## Overview

This document is a security review of spvs-webapp-control-explorer, completed 2026-12-09. The tool is a static HTML/CSS/JS single-page app that a person opens directly in a browser, or serves locally with `python3 -m http.server`, to search, filter, sort, and self-audit the 291 OWASP SPVS 2.0 controls. All audit state lives in the browser's `localStorage`, keyed to the page's origin; nothing is sent over the network. It runs entirely on the user's own desktop and is never internet facing.

The main trust boundaries are: the DOM rendering free-form text the user typed (notes, owner, tags, evidence links), the browser's `localStorage` (which can be hand-edited or carry data from an older version of the tool), and imported JSON files (this tool's own export, or a `spvs-check` CLI `report.json`). The overall risk profile is low: there is no server, no subprocess execution, and the page's Content-Security-Policy blocks all outbound network destinations at the browser level. The realistic worst case is a crafted import file or a tampered `localStorage` value corrupting the app's in-memory audit state or escaping its input validation; no path to code execution or data exfiltration was found.

## Dependencies

Repo license: CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/), per the root `LICENSE.md`, which covers the entire project's content (code and docs). No file in this tool carries a separate or conflicting license.

This tool ships with zero third-party dependencies, direct or transitive. There is no `package.json`, no lockfile, no CDN-loaded script or stylesheet, and no vendored third-party code. The page's own Content-Security-Policy (`script-src 'self'; style-src 'self'`) enforces this at the browser level, so a future edit that adds a CDN dependency by mistake fails visibly instead of silently working.

Data collected 2026-12-09. Support criteria used: at least one commit in the last 3 months, at least one published release in the last 3 months, and a license compatible with CC BY-SA 4.0.

| Name | Version in use | Release date | License (SPDX) | Compatible with repo license | Notes |
|---|---|---|---|---|---|
| (none) | - | - | - | - | No third-party runtime dependency exists in this tool. |

One adjacent, non-shipped item: `src/e2e_test.py` is a developer-only test harness that imports `playwright` to drive a real headless Chromium against the tool's `file://` URL. It is not part of the distributed tool a user runs, and no manifest or lockfile for it exists anywhere in this repo, so it falls outside the SCA requirement above. If the project wants this tracked under the same discipline as shipped dependencies, add a pinned `requirements.txt` (for example `playwright==1.65.3`, the version used to run this review's baseline) alongside `src/e2e_test.py`.

## Security Notes

Threat model summary

- Assets: the user's in-progress SPVS audit (status, owner, evidence, notes per control), stored only in `localStorage` and in files the user exports.
- Trust boundaries: free-form text reaching the DOM, imported JSON files, and `localStorage` content, all treated as untrusted by the code.
- Top ranked risk going into this review: a crafted import file or tampered `localStorage` value corrupting application state or being rendered unsafely. The tool already defended against DOM-based XSS, `javascript:` evidence links, and CSV formula injection before this review (see below); this review found one additional gap in how untrusted JSON keys are merged into the audit store.

Findings and fixes

- Prototype pollution via an untrusted `__proto__` key (CWE-1321, severity low-medium). `loadAudits()` in `src/app.js` built the in-memory audit store as a plain `{}` and wrote into it using reqId keys taken directly from imported JSON or stored `localStorage` JSON. A reqId literally named `__proto__` triggered the inherited `Object.prototype.__proto__` setter on that bracket assignment, reassigning the store's own prototype instead of being saved as a normal entry; the key silently vanished from `Object.keys`/`JSON.stringify` rather than round-tripping, which is the same class of silent corruption the tool's own code comments already call out as worth preventing for unvalidated import data. Fixed by building the store with `Object.create(null)` instead of `{}`, so a `__proto__` key becomes an ordinary, inert own property, unrecognized by every real control lookup, exactly like any other key that doesn't match a real control id. No change in behavior for any real control id. References: https://cwe.mitre.org/data/definitions/1321.html and https://cheatsheetseries.owasp.org/cheatsheets/Prototype_Pollution_Prevention_Cheat_Sheet.html (which names `Object.create(null)` as the standard mitigation when a plain object can't be avoided). A regression test was added to `src/e2e_test.py`'s import-validation section.

Pre-existing hardening confirmed during this review (no changes needed, documented here for completeness)

- Content-Security-Policy `default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; form-action 'none'; base-uri 'none'` in `spvs-control-explorer.html`, so no external network destination is reachable even if a future edit tried to add one.
- Every DOM text write goes through `.textContent` (the `el()` helper in `src/app.js`), never `innerHTML` with interpolated strings; verified by grepping the full source for `innerHTML`, `eval(`, `Function(`, and `document.write`, with zero hits.
- Dynamic styling is applied through the CSSOM (`node.style.width = ...`), not style attributes, which is required because the CSP has no `'unsafe-inline'` in `style-src`.
- `safeHref()` allowlists only `http`/`https` for evidence links, so a stored `javascript:` URL is never turned into a clickable link.
- `normalizeAuditRecord()` validates every field coming back from `localStorage` or an import (status against a fixed vocabulary, tags as an array of strings, dates that round-trip through `Date`), so malformed data falls back to safe defaults instead of propagating `NaN` or `undefined` into the UI.
- `csvCell()` neutralizes a leading `=`, `+`, `-`, `@`, tab, or carriage return in CSV export cells, preventing spreadsheet formula injection in Excel/Sheets.

Secrets

- Ran `detect-secrets scan` against the tool's working tree: zero results.
- Ran `trufflehog` (filesystem/git-history scanner) against the full repository git history: zero findings referencing this tool's path. The tool's own git history is two commits, both reviewed directly.
- No secrets were found. No action required.

Assumptions and constraints

- The tool is designed to be opened from `file://` or served locally; it is not hardened for, and must never be run in, an internet-facing configuration.
- `localStorage` under `file://` is inconsistent across browsers (Chrome scopes it to the exact file path); the README's guidance to export audits regularly as JSON is the documented mitigation and was left unchanged.
- No public behavior, CLI flag, export format, or schema was changed by this review's fix.

Accepted risks and unfixed items

- `src/e2e_test.py`'s `playwright` dependency is unpinned and unmanifested (see Dependencies). Not fixed here since it is dev-only tooling, not part of the shipped tool; recommend adding a pinned `requirements.txt` if the project wants it tracked.
- `semgrep` (v1.188.0) is installed in this review's environment but segfaults (`semgrep-core exited with -11`) on every ruleset tried, including a minimal single-file scan, which appears to be an environment problem rather than a repo problem. SAST for this review was therefore a full manual line-by-line read of `src/app.js`, `src/generate_data_js.py`, and `src/e2e_test.py` against OWASP Top 10 / ASVS / Cheat Sheet Series categories, rather than an automated tool run. Recommend re-running semgrep (or an equivalent JS-aware SAST tool) in a working environment on the next review as a cross-check.

Maintenance

- Re-run the test baseline from the tool root: `pip install playwright && playwright install chromium`, then `python3 src/e2e_test.py`. It must print `ALL PASSED`.
- Secrets: `detect-secrets scan community-tools/spvs-webapp-control-explorer` and, for history, a git-history secrets scanner such as `trufflehog filesystem <path>` or `gitleaks detect`.
- SAST: re-read `src/app.js` against the three invariants documented at the top of that file (textContent only, CSSOM-only styling, untrusted-until-validated import/storage data) whenever those code paths change, and re-run an automated SAST tool (semgrep, eslint-plugin-security, or similar) if one is available in the execution environment.
- Dependencies: this tool has none to re-check. If a CDN script, stylesheet, or `package.json` dependency is ever added, re-run the full Phase 2 SCA process from the task's review checklist against it before merging.
