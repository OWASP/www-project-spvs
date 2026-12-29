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

- **`opengrep/opengrep-rules` is archived.** The GitHub API reports it created
  and last pushed on the same day, 2025-11-28, and `archived: true`. Pointing a
  scanner at an abandoned ruleset is worse than having none: it reports clean
  against advisories nobody is writing.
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

As of the pinned commit the three allowed trees yield **231 rules from 231
files**; the five local rules below bring the total the scan loads to **236
from 232**. One upstream rule
(`python_exec_rule-linux-command-wildcard-injection`) uses a
`metavariable-regex` field OpenGrep does not recognise; the engine logs a
**warning**, skips the field, and loads the rule.

That warning is also why `--skip-invalid-configs` is *not* what keeps the run
alive — the ruleset validates clean without it. What the flag actually does is
let `scan` continue past a rule that will not load **at all**, which is a
liability rather than a safeguard: measured, a single mistyped `languages:` key
drops three of the five local rules, misses the regression they exist to catch,
and still exits 0 with a valid SARIF. The scan job therefore runs
`opengrep scan --validate` as a separate, preceding step, without that flag, and
fails on a non-zero exit. Keep both: validate is the gate, the flag is only
belt-and-braces behind it.

## `spvs-repo-invariants.yaml`

`toolkit/DEVELOPMENT.md` carries a security checklist, and
`toolkit/spvs-xlsx-audit-workbook/SECURITY_REVIEW.md` asks a reviewer to
re-verify one of its items by hand on every change to `generate_workbook.py`.
These rules make the checkable subset executable:

| Rule | Severity | Enforces | Scanned where |
|---|---|---|---|
| `spvs-xlsxwriter-untyped-write` | ERROR | Cells are written with typed `write_string`/`write_number`, never the generic `write()`, in either row/column or A1 addressing | `toolkit/*/` |
| `spvs-innerhtml-string-concatenation` | ERROR | Nothing but a string literal is assigned to `innerHTML`/`outerHTML` or passed to `insertAdjacentHTML` | `toolkit/*/` |
| `spvs-tls-verification-disabled` | ERROR | No `verify=False`, no unverified SSL context | `toolkit/*/` |
| `spvs-outbound-request-without-timeout` | WARNING | Every outbound request sets a timeout | `toolkit/*/` |
| `spvs-actions-expression-in-run-body` | ERROR | No `${{ ... }}` interpolated into a workflow `run:` body | `toolkit/*/` only — see below |

**The last row carries a caveat that matters.** The SAST job scans `toolkit/*/`
and nothing else, and there is currently no YAML under `toolkit/` at all, so
this rule fires on nothing today. It is there for the tool folders that will
ship workflow files — a GitHub Action is on the toolkit roadmap. For *this*
repository's own workflows, the control is zizmor's `template-injection` audit
in `pipeline-definition-scan.yaml`, not this rule. `toolkit/DEVELOPMENT.md`
says which is which on the checklist item itself.

### Four rules that were measured and changed

Each is a way a rule can look right and check nothing. All four were found by
writing fixtures and checking what actually fired, not by reading the patterns.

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

**The spreadsheet rule missed A1 notation.** Discriminating a worksheet write
from a file handle's by "three or more positional arguments" is what made the
rule work at all — and it is also what made `ws.write("A6", "=1+1")` invisible.
That is a documented XlsxWriter call that promotes a leading `=` to a live
formula exactly as the row/column form does, and it has two arguments. A second
pattern requiring a string-literal first argument now covers it, which keeps a
plain `handle.write(text)` out.

**The `innerHTML` rule flagged one thing it shouldn't and missed three it
should.** Measured against a fixture:

| Line | Before | After |
|---|---|---|
| `` el.innerHTML = `<b>static</b>` `` | flagged (false positive) | clean |
| `el.innerHTML = note` | **clean (false negative)** | flagged |
| `el.innerHTML = rows.map(r => ...).join("")` | **clean (false negative)** | flagged |
| `el.insertAdjacentHTML('beforeend', note)` | **clean (false negative)** | flagged |
| `el.innerHTML = a + b` | flagged | flagged |

The concatenation-only patterns missed `innerHTML = someVariable`, which is the
commonest shape of DOM-based XSS by a distance, and the `pattern-not` meant to
allow non-interpolated template literals simply did not work. The rule now
matches any assignment and excludes string literals, which is what that
`pattern-not` was reaching for.

**The workflow-expression rule missed every `run:` body in this repository.**
`metavariable-regex` does not treat `.` as matching a newline, so
`.*\$\{\{.*` matched only a single-line `run: echo "${{ ... }}"`. Every `run:`
in this repo is a `run: |` block scalar, and all of them went unflagged — the
rule reported clean on precisely the code it exists to check. `(?s)` fixes it;
block and folded scalars are both covered now.

The same rule overlaps zizmor's `template-injection` audit. It is kept so a
finding inside a toolkit tool carries the repo-specific explanation, including
that this repository has shipped that bug once already.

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

The scan workflow runs that same command as a gating step, so a rule that will
not load fails CI rather than silently reducing coverage. **Do not treat
`--validate` as sufficient on its own.** It proves a rule parses, not that it
matches anything: every one of the four defects above passed validation. A rule
change needs a fixture — one file that must be flagged, one that must not —
checked by running the scanner.

Both the OpenGrep version and the `sast-rules` commit are pinned in
`.github/workflows/toolkit-security-scan.yaml`. Re-resolve them at each SPVS
release, the cadence `toolkit/DEVELOPMENT.md` already sets for dependency
re-checks, and re-run the fixture checks described in `SECURITY_SCANNING.md`
before committing a bump.
