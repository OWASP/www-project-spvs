# OpenGrep rules

Static analysis for `toolkit/` runs on [OpenGrep](https://github.com/opengrep/opengrep),
the LGPL-2.1 fork of the Semgrep engine. Rules come from two places: a pinned
checkout of GitLab's `sast-rules` for generic CWE coverage, and
[`spvs-repo-invariants.yaml`](spvs-repo-invariants.yaml) in this folder for the
invariants specific to this repository.

Full rationale, triggers and triage process live in
[`SECURITY_SCANNING.md`](../../SECURITY_SCANNING.md). This file covers only the
rules themselves.

## Why not the obvious rule sources

The engine is healthy; its rules are the hard part. Three sources were
considered and two rejected:

- **`opengrep/opengrep-rules` is archived.** It was forked from `semgrep-rules`
  on 2024-12-13 and has had no commit since 2025-11-28. Pointing a scanner at
  an abandoned ruleset is worse than having none: it reports clean against
  advisories that stopped being written two years ago.
- **`semgrep/semgrep-rules` is not open source.** Since December 2024 it has
  been under the Semgrep Rules License v1.0, which grants use "for your own
  internal business purposes" and forbids distributing the rules or making them
  available as a service. An OWASP project that publishes its own CI
  configuration should not depend on rules it cannot redistribute. It also adds
  a hard runtime dependency on `semgrep.dev`, so a registry outage becomes a
  silently skipped scan.
- **GitLab `sast-rules` is MIT, and actively maintained** — which is what we
  use, with one complication handled below.

## The license map

`sast-rules` mixes four license regimes in one repository, so it is consumed as
a **path allowlist**, not wholesale:

| Path | License | Used |
|---|---|---|
| `python/` `javascript/` `go/` `c/` `csharp/` `java/` `scala/` | MIT (Expat), © GitLab Inc. | ✅ |
| `rules/lgpl/` | LGPL-3.0 | ✅ |
| `rules/lgpl-cc/` | LGPL-2.1 + Commons Clause | ❌ |
| `rules/gitlab/` | GitLab Enterprise Edition license | ❌ |

The root `LICENSE` places everything "outside of the above mentioned
directories" under MIT Expat, and each rule file carries its own
`# License: MIT (c) GitLab Inc.` header. The two excluded trees carry their own
`LICENSE` files naming the Commons Clause and the EE license respectively.

Commons Clause is not an OSI license and forbids selling a product whose value
derives substantially from the software; the EE license is proprietary. Neither
is a problem for merely *running* a scan, but both would constrain anyone
forking this repository's CI, which is a thing we actively invite. The same
analysis is independently reached by
[`qodana/opengrep-sast-rules`](https://github.com/qodana/opengrep-sast-rules);
we depend on the upstream at a pinned commit rather than on that fork, which
has no tags and no documented sync process.

The workflow **deletes** `rules/lgpl-cc/` and `rules/gitlab/` from the checkout
before scanning rather than relying on `--config` selection alone. If an
excluded path is ever added back to a `--config` line by mistake, the scan
fails on a missing directory instead of quietly applying a rule we have no
license for.

As of the pinned commit this yields **236 rules** from 232 files. One upstream
rule (`python_exec_rule-linux-command-wildcard-injection`) uses a
`metavariable-regex` field OpenGrep does not recognise; the engine logs a
warning and loads the rule without it. `--skip-invalid-configs` keeps that from
aborting the run while still letting a genuine scan failure fail the job.

## `spvs-repo-invariants.yaml`

`toolkit/DEVELOPMENT.md` carries a security checklist, and
`toolkit/spvs-xlsx-audit-workbook/SECURITY_REVIEW.md` asks a reviewer to
re-verify one of its items by hand on every change to `generate_workbook.py`.
These rules make the checkable subset executable:

| Rule | Severity | Enforces |
|---|---|---|
| `spvs-xlsxwriter-untyped-write` | ERROR | Cells are written with typed `write_string`/`write_number`, never the generic `write()` |
| `spvs-innerhtml-string-concatenation` | ERROR | No DOM content built by concatenating into `innerHTML`/`outerHTML` |
| `spvs-tls-verification-disabled` | ERROR | No `verify=False`, no unverified SSL context |
| `spvs-outbound-request-without-timeout` | WARNING | Every outbound request sets a timeout |
| `spvs-actions-expression-in-run-body` | ERROR | No `${{ ... }}` interpolated into a workflow `run:` body |

### Two rules that were measured and changed

Both are worth knowing about, because each is a way a rule can look right and
check nothing.

**The spreadsheet rule was a taint rule, and it did not work.** Sources
`csv.DictReader`/`csv.reader`, sinks the untyped writers. It passed on a
synthetic fixture, then failed the real check: with a deliberate
`write_string` → `write` regression introduced into `generate_workbook.py`, it
reported nothing, even with `--taint-intrafile`. The taint has to survive a
dict being rebuilt from the CSV rows, a return out of `_load_controls()`, and
a pass as an argument into `_build_controls_sheet()`, and the engine loses it
in that chain.

The replacement bans the generic call outright, discriminating a worksheet
`write(row, col, value)` from a file handle's `write(text)` by argument count.
That is also a more faithful reading of the invariant: `DEVELOPMENT.md` does
not say "do not let CSV data reach `write()`", it says use the typed call
rather than the generic one. It cost nothing in precision — the generator
contains no untyped writes, so the baseline is clean — and it now catches the
regression it exists for.

**A `write_formula()`-with-a-non-literal-argument rule was dropped.** It found
10 results in `generate_workbook.py` and all 10 were false positives: the
dashboard legitimately builds `COUNTIFS` and `IFERROR` formulas from f-strings
over the script's own stage names and row numbers, which `SECURITY_REVIEW.md`
records as fine.

Also note that `spvs-actions-expression-in-run-body` overlaps zizmor's
`template-injection` audit. It is kept so the finding carries the
repo-specific explanation, including that this repository has shipped that bug
once already.

## Maintenance

**Keep `--taint-intrafile` on.** It is no longer needed by any rule in this
folder, but 27 of the GitLab rules in use are taint-mode — Python SQL
injection and JavaScript XSS among them. Without the flag, OpenGrep tracks
taint only within a single function, so those rules keep reporting success
while checking considerably less.

After editing any rule:

```sh
opengrep scan --validate --config .github/opengrep
```

Both the OpenGrep version and the `sast-rules` commit are pinned in
`.github/workflows/toolkit-security-scan.yaml`. Re-resolve them at each SPVS
release, the cadence `toolkit/DEVELOPMENT.md` already sets for dependency
re-checks, and re-run the fixture checks described in `SECURITY_SCANNING.md`
before committing a bump.
