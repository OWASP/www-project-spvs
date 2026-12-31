# Security Review

## Overview

This is a security review of `toolkit/spvs-xlsx-audit-workbook`,
completed 2026-12-09. The tool is a Python script,
`src/generate_workbook.py`, that reads the OWASP SPVS 2.0 requirements
CSV bundled in this repository and writes `SPVS_2.0_Audit_Workbook_Light.xlsx`
and `SPVS_2.0_Audit_Workbook_Dark.xlsx` — the same Excel workbook in two
colour themes — which someone uses to track a manual SPVS audit. The theme
affects only cell formatting, so this review applies equally to both. It runs from
the command line on a person's own machine; the output is opened later in
Excel, LibreOffice Calc, or Google Sheets. It is never internet facing:
no network calls, no local server, no subprocess use, and no CLI input
beyond an optional `--demo` flag. The main trust boundary is the
requirements CSV flowing into the cells of the generated workbook. Overall
risk is low. The realistic worst case is a maliciously crafted
requirements CSV (for example, through a compromised or malicious pull
request) attempting spreadsheet-formula or DDE injection against whoever
opens the generated workbook; the code already defends against this, and
this review added a regression test for it rather than finding a gap.

## Dependencies

Repo license for this tool: Apache-2.0 (`toolkit/LICENSE`, a copy of which
ships as this tool's own `LICENSE`). Root `LICENSE.md` covers docs and
control data under CC BY-SA 4.0, with source code under `toolkit/`
carved out to Apache-2.0 -- the licensing-mismatch risk this review
originally flagged was resolved by that split landing in #46.
XlsxWriter's BSD-2-Clause license is permissive and compatible with
Apache-2.0.

Data collected 2026-12-09. Support criteria, per `toolkit/DEVELOPMENT.md`:
a release in the last 24 months or maintainer activity in the last 12, no
known unpatched vulnerability in the pinned version, and a license
compatible with the repo's outbound license.

| Name | Version in use | Release date | License (SPDX) | Compatible | Notes |
|---|---|---|---|---|---|
| XlsxWriter | 3.3.5 | 2026-11-29 | BSD-2-Clause | Yes | Only direct dependency; no transitive dependencies. Last commit 2026-12-06 (github.com/jmcnamara/XlsxWriter). `pip-audit -r src/requirements.txt`: no known vulnerabilities. Previously an open range (`>=3.3,<4`); pinned to this exact version. |

## Security Notes

Threat model summary
- Assets: the generated workbook (SPVS audit data), the auditor's machine/Excel session while the workbook is open, and the integrity of the SPVS requirements CSV this script trusts.
- Actors: the person running the tool, and a hypothetical malicious or compromised contributor to the requirements CSV.
- Trust boundary: CSV content crossing into generated spreadsheet cells.
- Top risk: spreadsheet/CSV formula injection via a crafted requirement field -- already mitigated (see Findings below).

Findings and fixes
- No exploitable vulnerability found in `generate_workbook.py`. Manual taint analysis traced every CSV-derived field through `_load_controls()` to its write call and confirmed each one reaches `ws.write_string`/`ws.write_number`, never the generic `ws.write()` (which promotes a leading `=`, `+`, `-`, or `@` to a live formula). Every `write_formula` call uses the script's own fixed strings (status values, stage names, maturity levels), never CSV content. This is the control that prevents spreadsheet/CSV injection (OWASP CSV Injection: https://owasp.org/www-community/attacks/CSV_Injection). Since no gap existed, the fix taken was a regression test (`tests/test_generate_workbook.py::test_controls_sheet_has_no_formulas`) that fails if the Controls sheet ever contains a formula element, rather than a code change. Severity if this control were ever removed: Critical.
- Pinned `XlsxWriter` from an open range to its verified current release (3.3.5). This is a supply-chain hygiene fix, not a vulnerability fix -- no CVE applied to either the old or new resolution. OWASP reference: A06:2021 Vulnerable and Outdated Components, https://owasp.org/Top10/A06_2021-Vulnerable_and_Outdated_Components/. Severity: Low.

Secrets
- `detect-secrets scan --all-files` against the working tree returned one hit: the standard `Signature:` line in `.pytest_cache/CACHEDIR.TAG`, a fixed, non-secret cache-directory-tag marker (https://bford.info/cachedir/spec.html). That file is not tracked by git. Confirmed false positive.
- `trufflehog --regex --entropy=True` against the current branch's full commit history returned zero findings.
- No real secrets were found. No rotation or history rewrite is required.

Assumptions and constraints
- The tool has no server component, so bind-address, Origin/Host validation, CSRF, and DNS-rebinding controls do not apply.
- No public behavior was changed: the CLI (`--demo` flag only), output file format, sheet layout, and data schema are unchanged from before this review.
- The Controls sheet has no sheet protection. An earlier version protected it as a guard rail against stray pastes, but that silently broke sorting (Excel cannot sort a range containing locked cells on a protected sheet, even with Sort explicitly allowed), so it was removed. This has no effect on the threat model: the protection was never a security control.

Accepted risks and unfixed items
- The generated `.xlsx` is written with the OS's default file permissions; no explicit permission tightening was added. Acceptable because the file holds no credentials and is meant to be opened and shared by the auditor.

Maintenance
- Re-run `pip-audit -r src/requirements.txt` and recheck XlsxWriter's commit/release cadence and license on PyPI/GitHub whenever updating the pin.
- Re-run `detect-secrets scan --all-files` and `trufflehog --regex --entropy=True --branch=<branch> .` before merging future changes.
- Whenever `generate_workbook.py` changes, recheck that every CSV-derived value still reaches `write_string`/`write_number` rather than `write()` or `write_formula` -- that is the single invariant the spreadsheet-injection mitigation depends on. The untrusted source to track is the requirements CSV's fields; the dangerous sinks to recheck are any `ws.write(` or `write_formula` call.
