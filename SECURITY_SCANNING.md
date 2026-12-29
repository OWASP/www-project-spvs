# Security Scanning

How this repository scans its own code, dependencies, secrets and pipeline
definitions, why each tool was chosen over the obvious alternative, and what to
do when a scan finds something.

This is engineering documentation for maintainers, not a page about the
standard. For reporting a vulnerability, see [`SECURITY.md`](SECURITY.md); for
how code in `toolkit/` is written, see
[`toolkit/DEVELOPMENT.md`](toolkit/DEVELOPMENT.md).

The `toolkit/` folder exists to make SPVS concrete — to show how a control gets
checked rather than only describing it. Applying the standard to this
repository is the same exercise one level up, so every scan here is mapped to
the SPVS 2.0 control it satisfies in [SPVS control
coverage](#spvs-control-coverage) below.

## What runs, and when

| Workflow | Scans | Triggers | Output |
|---|---|---|---|
| [`toolkit-security-scan.yaml`](.github/workflows/toolkit-security-scan.yaml) | Each folder under `toolkit/`: OpenGrep (SAST), OSV-Scanner and `pip-audit` (SCA) | PR touching `toolkit/**`, push to `main`, **Mon 06:17 UTC**, manual | Code scanning, per-folder categories; one issue per folder on the weekly run |
| [`pipeline-definition-scan.yaml`](.github/workflows/pipeline-definition-scan.yaml) | zizmor over `.github/workflows`, `.github/actions` and `dependabot.yml`; actionlint over `.github/workflows` only | PR touching them, push to `main`, **Mon 06:43 UTC**, manual | Code scanning (zizmor); job log (actionlint) |
| [`secret-scan.yaml`](.github/workflows/secret-scan.yaml) | Full commit history and working tree: gitleaks | **Mon 06:41 UTC**, manual | Code scanning; one repository-scoped issue |
| [`scorecard.yaml`](.github/workflows/scorecard.yaml) | Repository supply-chain posture: OpenSSF Scorecard | Push to `main`, branch-protection change, **Mon 07:23 UTC**, manual | Code scanning; published to the OpenSSF API |

Dependency updates come from [`.github/dependabot.yml`](.github/dependabot.yml):
grouped weekly pull requests for GitHub Actions pins, and for `pip` under
`toolkit/*/src`. The `npm` entry is written but commented out until a tool
commits a `package.json` — Dependabot flags an update config matching no
manifest as a configuration error, and a permanently red Dependabot page is
where a real parse error goes to be ignored.

Three design decisions hold the rest of this together.

**One scan definition, two consequences.** The same jobs run on a pull request
and on the weekly schedule. Only the reporting differs — issue filing is gated
on `github.event_name`. Splitting "the PR check" from "the weekly sweep" into
separate workflows is how the two drift apart until the thing that gates merges
is no longer the thing that watches `main`.

**Findings never fail a job; a broken scanner always does.** Everything is
report-only today (see [Why nothing blocks a
merge](#why-nothing-blocks-a-merge-yet)), but report-only is not the same as
fail-open. There are four distinct ways a scan can be broken while looking
clean, and each needs its own guard:

- **Non-zero exit means nothing on its own.** OSV-Scanner, `pip-audit` and
  actionlint all exit non-zero both when they find something and when they
  fail. Each step therefore asserts that the output file exists and parses as
  JSON, and fails the job if it does not; actionlint, which writes no report,
  instead distinguishes its findings code (1) from its failure codes (>1).
- **A ruleset can silently stop loading.** One mistyped key in one rule file
  drops rules, reports no findings, and exits 0 with a perfectly valid SARIF.
  The SAST job runs `opengrep scan --validate` as a gating step before the
  scan for exactly this reason.
- **A report can be absent rather than corrupt.**
  [`sarif_to_issue.py`](.github/scripts/sarif_to_issue.py) already raised on an
  unreadable report; `--expect opengrep,osv-scanner` makes it also raise when a
  scope has no report from a tool that should have produced one, and the
  artifact uploads use `if-no-files-found: error`. Without both, a scope whose
  SAST report went missing but whose SCA report was clean rendered as
  "0 findings" and had its issue closed as resolved.
- **Scanning nothing looks like finding nothing.** Both scan loops fail if
  `toolkit/*/` matches no folders, rather than warning and passing.

**Every scanner *binary* is verified before it runs.** SPVS V3.7.20 asks that
scanning tools are themselves checked for integrity "so a compromised scanning
tool can't falsely mark its own output as clean". The four release binaries —
OpenGrep, OSV-Scanner, gitleaks, actionlint — are fetched from a pinned release
and checked against a SHA-256 committed here, by
[`.github/actions/verified-download`](.github/actions/verified-download/action.yml).
The digest is pinned in the workflow rather than read from the project's own
published checksums file: that file ships from the same release as the asset,
so whoever can replace one can replace the other. OpenGrep additionally gets a
`cosign verify-blob` against its Sigstore certificate, which proves the binary
came from OpenGrep's own release workflow rather than being uploaded by hand —
something a digest alone cannot establish.

The two PyPI-distributed scanners, `zizmor` and `pip-audit`, get an exact
version pin and no digest. `pip install` verifies the index's own hashes in
transit but nothing we chose independently, so this is a weaker guarantee than
the binaries get, and the gap is deliberate rather than overlooked: pinning
PyPI artifacts by hash means `--require-hashes`, which means pinning every
transitive dependency of both tools by hash too, and re-deriving all of them on
every bump. Worth revisiting if either tool becomes load-bearing for a gate.

## Why these tools

### SAST: OpenGrep, with GitLab's rules

The engine is in good health: `opengrep/opengrep` is LGPL-2.1, released v2.2.0
on 2026-12-16, and has no telemetry at all — there is no `--metrics` flag to
turn off, unlike Semgrep. The rules are the hard part, and two obvious sources
do not work:

- **`opengrep/opengrep-rules` is archived**, last pushed 2025-11-28. A scanner
  pointed at an abandoned ruleset is worse than no scanner: it reports clean
  against advisories that stopped being written two years ago.
- **`semgrep/semgrep-rules` is not open source.** Since December 2024 it has
  been under the Semgrep Rules License v1.0 — use "for your own internal
  business purposes", no redistribution, no offering as a service. An OWASP
  project that publishes its CI configuration and invites people to fork it
  should not depend on rules they cannot redistribute. It would also add a hard
  runtime dependency on `semgrep.dev`, turning a registry outage into a
  silently skipped scan.

So: GitLab's `sast-rules`, pinned to a commit and consumed as a path
allowlist, because that repository mixes four license regimes. The full map and
the reasoning are in
[`.github/opengrep/README.md`](.github/opengrep/README.md); the short version is
that the MIT and LGPL-3.0 trees are used and the Commons Clause and GitLab
Enterprise Edition trees are deleted from the checkout before scanning. That
yields **231 rules**.

On top of those sit
[`.github/opengrep/spvs-repo-invariants.yaml`](.github/opengrep/spvs-repo-invariants.yaml):
**five** rules that encode this repository's own security checklist, including
the spreadsheet-formula-injection invariant that
`toolkit/spvs-xlsx-audit-workbook/SECURITY_REVIEW.md` currently asks a reviewer
to re-verify by hand on every change to `generate_workbook.py`. **236 rules**
load in total.

### SCA: OSV-Scanner *and* `pip-audit`

OSV-Scanner provides breadth — `requirements*.txt`, `pyproject.toml`,
`package-lock.json` and every other ecosystem a future tool brings — with SARIF
output and the OSV.dev feed, which includes the OpenSSF Malicious Packages data
as well as conventional advisories. It **does** resolve transitive dependencies
from a manifest: a requirements file containing only `requests==2.19.0` reports
urllib3 and idna advisories, and the tool ships `--no-resolve` to switch that
behaviour off.

That last point is worth stating explicitly because an earlier version of this
document, and the comments in three other files, justified keeping `pip-audit`
on the grounds that OSV-Scanner reads a manifest "as written" and cannot see
transitive dependencies. That was simply wrong, and it was wrong in a way that
flattered the design. The real reasons to keep `pip-audit` are narrower:

- **A second advisory source.** `pip-audit` queries PyPI's own advisory
  database; OSV-Scanner queries OSV.dev. The two disagree at the margins, and
  Python is the one ecosystem this repository actually ships code in.
- **`--strict` turns an uncollectable dependency into an error** rather than a
  silently skipped line, which no other scanner here does.
- It is the step that carries forward the V3.7.4 claim from the `pip-audit`
  workflow this replaced.

If either of those stops being true, dropping `pip-audit` is a reasonable call —
the honest justification is thinner than the one it replaced.

Both are installed as verified binaries and run in a loop over `toolkit/*/`
rather than through `google/osv-scanner-action`. That is a deliberate trade
against the usual "prefer first-party actions" advice: an Actions step cannot
loop, so using the official action would force a matrix, and running every
scanner through one uniform verify-then-run path is worth more here than
first-party provenance — which the digest and signature checks supply anyway.

### Pipeline definitions: zizmor and actionlint

SPVS V3.1.9 asks that every change to a workflow file is scanned for "unsafe
triggers, unescaped external input in commands, and permissions broader than
needed". That is a description of zizmor's audit set. Workflow files are the
only pipeline-as-code in this repository, so this is also where V3.7.10–V3.7.12
(IaC scanning) land.

This is not hypothetical here. `toolkit/DEVELOPMENT.md` records, in bold, that
a `${{ }}` expression was once interpolated directly into a `run:` body in a
shipped action — zizmor's `template-injection` audit is the check that would
have caught it. Every `run:` body in these workflows passes values through
`env:` instead.

actionlint covers a different class: broken expressions, invalid `runs-on`
values, shellcheck findings inside `run:` bodies. A workflow that does not
parse cannot enforce anything, which makes correctness a security control by
proxy.

### Secrets: gitleaks, as a second layer

GitHub's native secret scanning and push protection are free on public
repositories, need no configuration, and cover partner token formats on push.
That is the floor. gitleaks adds the two things it cannot: **history** (push
protection only inspects the push in front of it, so anything committed before
a provider was covered is still in the object store) and **patterns GitHub does
not have** (generic high-entropy strings, and anything bespoke).

Two things to know about this choice:

- **The gitleaks Action is not usable here.** From v2.0.0 it left MIT for terms
  requiring a `GITLEAKS_LICENSE` key for organisation-owned repositories, and
  `OWASP/www-project-spvs` is one. The CLI is still MIT and needs no key, so
  the pinned binary is installed directly.
- **gitleaks is in maintenance.** Its README now states the project is
  feature-complete and will receive security patches only, with the maintainer
  moved to [`betterleaks/betterleaks`](https://github.com/betterleaks/betterleaks).
  It still clears `toolkit/DEVELOPMENT.md`'s maintenance bar — a release in the
  last 24 months *or* maintainer activity in the last 12, either one passing —
  and Betterleaks is the documented migration path when that stops being true.

### What was considered and not adopted

- **CodeQL** is free for public repositories and covers Python and
  JavaScript/TypeScript well, but the engine is not open source. For a project
  whose toolkit is deliberately built from open tooling, OpenGrep is the better
  fit. If OpenGrep's rule situation deteriorates, CodeQL is the fallback.
- **StepSecurity Harden-Runner** would add egress monitoring (close to SPVS
  V3.1.12 and V3.7.21), but it routes telemetry through a third-party service.
  Not appropriate for an OWASP project's CI without a deliberate decision.
- **Trivy and Grype** overlap heavily with OSV-Scanner for manifest scanning.
  Their advantages are container and IaC coverage, and neither applies here —
  nothing in this repository builds an image.

## SPVS control coverage

| Control | Level | Satisfied by |
|---|---|---|
| V3.7.1 First-party code scanning in CI | 1 | OpenGrep on every PR touching `toolkit/**` |
| V3.7.2 / V3.7.3 Tool and ruleset currency | 1 | Pinned OpenGrep and `sast-rules` commit, re-resolved each SPVS release |
| V3.7.4 Dependency scanning in CI | 1 | OSV-Scanner and `pip-audit` |
| V3.7.5 / V3.7.6 SCA tool currency, database freshness | 1 | Pinned OSV-Scanner; OSV.dev queried live at scan time |
| V3.7.7 / V3.7.8 / V3.7.9 Secrets detection in CI | 1 | gitleaks, plus GitHub native secret scanning |
| V3.7.10 / V3.7.11 / V3.7.12 IaC scanning in CI | 1 | zizmor and actionlint over the workflow definitions |
| V3.1.9 Automated scanning of pipeline definition changes | 2 | zizmor on every PR touching `.github/workflows`, `.github/actions` or `dependabot.yml` |
| V3.7.20 Integrity verification of security scanning tools | 3 | SHA-256 pin on all four scanner binaries, plus cosign for OpenGrep. **Partial:** `zizmor` and `pip-audit` come from PyPI with a version pin only — see *Every scanner binary is verified* above |
| V2.6.2 Dependency hash verification | 2 | `verified-download` for every fetched tool |
| V2.6.3 / V3.1.7 Pinning and lockfile-exact install | 1 | Existing policy in `toolkit/DEVELOPMENT.md` |
| V2.6.5 Dependency risk signals | 2 | 7-day Dependabot cooldown on version updates |
| V3.13.8 / V3.13.9 Pinned external build steps | 2 / 3 | Full-commit-SHA pins on every action |
| V2.3.14 Third-party library patch currency | 2 | Dependabot, plus the remediation timeframes below |
| V5.3.2 Continuous vulnerability monitoring | 2 | Weekly scheduled scans and Dependabot |
| V5.4.3 Timely security alert triage | 2 | One tracked issue per scope, plus the timeframes below |

Honest caveats on this table. V3.7.10–V3.7.12 are about Infrastructure as Code;
this repository has none, and workflow definitions are the nearest equivalent —
the mapping is a reasonable reading, not a literal one. V3.7.2 and V3.7.5 ask
for updates "within an organization-defined timeframe", which is defined below
and is not yet confirmed by the project leads. V3.7.14 (DAST) does not apply:
nothing here is a running application.

## Remediation policy

Several controls defer to an "organization-defined timeframe". **These values
are a proposal and need the project leads' sign-off** — until then, treat them
as the working default rather than policy.

| Severity | Remediate within | Measured from |
|---|---|---|
| Critical | 7 days | The scan that first reports it |
| High | 30 days | The scan that first reports it |
| Medium | 90 days | The scan that first reports it |
| Low | Best effort, reviewed at each SPVS release | — |

**Two caveats on reading a severity off a scan issue.** `pip-audit` reports no
severity at all, so every `pip-audit` row in an issue body carries a
placeholder band and says so in its own detail column — look the advisory id up
in OSV or GHSA and rate it from there before starting a clock. And the bands for
OpenGrep findings come from each rule's declared `security-severity`, not from
the SARIF `level`, because for the GitLab ruleset the two routinely disagree:
`security-severity: "High"` with `level: warning` is the commonest combination
in the set, and reading `level` reported those as medium — a 90-day clock
instead of 30 — while making `critical` unreachable for all 63 CRITICAL-rated
rules.

A finding that will not be fixed is **accepted, not ignored**: record it under
the "Accepted risks and unfixed items" heading in the owning tool's
`SECURITY_REVIEW.md`, with the reason and who decided. A suppression in a
scanner's own config carries the same obligation — see
[Suppressing a false positive](#suppressing-a-false-positive).

## Known gaps

Stated plainly, because a scan whose limits are undocumented reads as broader
coverage than it has.

- **Svelte is not parsed.** Confirmed with
  `opengrep scan --show-supported-languages`: Python, JavaScript, TypeScript,
  HTML, YAML and even Vue are supported; Svelte is not, and neither is `tsx` as
  a language of its own. A tool whose logic sits in `.ts`/`.js` modules rather
  than in `.svelte` components is scanned; one that puts it in components is
  not. Keep it that way deliberately.
- **Inline `<script>` in HTML is not extracted for JS rules.** A tool whose
  JavaScript is in external files is scanned; one that inlines its script is
  silently unscanned.
- **`pip-audit` only looks at `requirements*.txt`.** A Python tool declaring
  dependencies in `pyproject.toml`, `poetry.lock` or `Pipfile.lock` gets no
  `pip-audit` pass, and says so only in the job log. OSV-Scanner does read
  those formats, so what is lost is the second opinion, not all coverage.
- **npm gets no second opinion at all** — there is no npm equivalent of
  `pip-audit` here, so OSV-Scanner over the committed lockfile is the whole of
  it.
- **actionlint lints only `.github/workflows/`.** The two composite actions
  under `.github/actions/` hold the densest shell in this repository and get
  neither actionlint nor the shellcheck it embeds. zizmor does cover them, but
  for a different class of problem.
- **Some GitLab rule coverage is forgone** by excluding `rules/lgpl-cc` and
  `rules/gitlab` on licensing grounds — 100 and 9 rules respectively.
- **`pull_request` runs from a fork do not publish to code scanning.** GitHub
  downgrades `GITHUB_TOKEN` to read-only for fork pull requests, so
  `security-events: write` is not really granted and `upload-sarif` fails
  rather than skipping. The upload steps are therefore conditional on the pull
  request not coming from a fork: an outside contributor's PR is still scanned,
  and the job still fails on a broken scanner, but its findings surface only in
  the job log until the change reaches `main`. Reviewing a fork PR means
  reading that log.
- **Nothing blocks a merge.** See below.
- **Code-scanning alerts are visible only to users with write access**, even on
  a public repository. This is why the weekly issues carry the finding detail
  rather than only a pointer: a details-free issue would be unactionable for
  exactly the contributors we want fixing it. The code is public, so a scan of
  it reproduces the findings anyway.
- **SARIF upload limits**, none of which this repository is near: 10 MB
  gzipped, 20 runs per file, 25,000 results per run with only the top 5,000
  displayed. The results cap is the dangerous one — it does not fail the
  upload, it silently drops the lowest-severity findings.

### Why nothing blocks a merge yet

Every scanner is report-only. This is a starting position, not a destination:
turning on gating before a baseline exists blocks the next pull request on
findings nobody has triaged yet.

The intended next step, once the first few weekly runs have established a
baseline, is to fail a pull request on *newly introduced* ERROR-severity
findings only, using `opengrep --baseline-commit` against the merge base so
pre-existing findings do not count. That is what makes V3.7.23 and V2.1.2
(remediate lint findings before merge) enforceable rather than advisory.
actionlint is the cheapest one to make blocking first — it has no findings
today and its failures are unambiguous.

One structural caveat the leads should know: these workflows trigger on
`pull_request`, so GitHub runs the copy of the workflow supplied by the pull
request. A pull request can weaken or delete the very check it is meant to
pass, and marking a check "required" does not close that gap. The mitigation is
owner review on `.github/`, already declared in
[`.github/CODEOWNERS`](.github/CODEOWNERS), which GitHub reads from the base
branch. As that file's own comment notes, it is inert until branch protection
on `main` enables "Require review from Code Owners".

## Triage runbook

### Reading a scan issue

Each weekly run opens, updates or closes **one issue per scope** — a folder
under `toolkit/`, or `repository` for the repo-wide secret scan. The issue
carries a hidden marker, `<!-- spvs-scan-id: <scope> -->`, and that marker is
the identity: the run matches on it rather than on the title, so each week
updates the same issue instead of filing a new one. When a scope comes back
clean, its issue is commented and closed automatically.

Deliberately *not* `gh issue list --search`: GitHub's search index is
eventually consistent, so an issue created by one run can be missing from the
next run's search results, which is exactly how duplicates get made. If the
issue lookup fails for any reason, the job exits non-zero without creating
anything, so a transient API error cannot produce a duplicate of every issue.

Full detail — code flows, fix guidance, dismissal — lives under **Security →
Code scanning**, filtered by the scope's category. The categories are derived
from each report's filename by
[`stamp_sarif.py`](.github/scripts/stamp_sarif.py), so they are exactly:

| Category | Written by |
|---|---|
| `opengrep/<folder>/` | the SAST job, one per toolkit folder |
| `osv-scanner/<folder>/` | the SCA job, one per toolkit folder |
| `gitleaks/repository/` | the secret scan's full-history pass |
| `gitleaks-tree/repository/` | the secret scan's working-tree pass |
| `zizmor/repository/` | the pipeline-definition scan |
| `scorecard` | Scorecard, set explicitly rather than derived |

`pip-audit` is the exception with no category: it has no SARIF output and never
reaches code scanning, so for those rows the issue body is the whole record.

### Suppressing a false positive

A suppression is a decision, so it carries a reason and, where the finding
might become real later, a review date.

| Tool | How | Where |
|---|---|---|
| OpenGrep | `# nosem: <rule-id>` on the offending line | Next to the code |
| OSV-Scanner | An `[[IgnoredVulns]]` entry with `reason` and `ignoreUntil` | `.osv-scanner.toml` in the tool folder |
| gitleaks | An `[[allowlists]]` entry matching the detected value | [`.gitleaks.toml`](.gitleaks.toml) |
| zizmor | `# zizmor: ignore[<audit>]` on the same line as the finding | Next to the line |

Match as narrowly as the false positive allows. Allowlisting a whole path or
commit hides every future finding in it, including real ones.

Two suppressions exist today, both documented in place and worth reading as
worked examples:

- `.gitleaks.toml` allowlists the literal string `owaspCicdTop10`. gitleaks'
  `generic-api-key` rule matches `key: "<value>"` assignments, which is the
  shape of the control explorer's compliance-crosswalk field names. Matched on
  the value, not the file, so a real credential in the same file still reports.
- Three workflows carry `# zizmor: ignore[self-repository]` on their
  `uses: ./.github/actions/...` lines. zizmor recommends GitHub's newer `$/`
  self-repository syntax; actionlint 1.7.12 rejects `$/` as a hard error.
  Adopting it to clear a `note` would introduce an `error` in the other linter,
  so `./` stays until actionlint supports it
  ([rhysd/actionlint#711](https://github.com/rhysd/actionlint/issues/711)).

### Bumping a pinned tool

Versions and digests are pinned in each workflow's `env:` block. To bump one:

1. Resolve the new version and compute its digest from the upstream release.
   Do not copy a digest out of a failing CI log — the point of the pin is that
   the value was derived independently.
2. Update the version and digest together, in the same commit.
3. Re-run the verification steps below.
4. Say in the commit message where the digest came from.

Re-resolve all of them at each SPVS release, the cadence
`toolkit/DEVELOPMENT.md` already sets for dependency re-checks. Action pins
stay fresh on their own via Dependabot; the scanner binaries are invisible to
it and are the ones that need doing by hand.

## Adding a new tool to the scan

The scan is zero-config by construction, which is also why it can miss a new
tool silently. The jobs loop over `toolkit/*/`, so a new folder is scanned with
no edit to any workflow — but only while new tools keep the existing layout.

**Automatic, nothing to wire up.** A new `toolkit/<tool>/` gets OpenGrep over
every file in a supported language, OSV-Scanner over every manifest it finds,
coverage by the repo-wide secret scan, its own code-scanning categories, and
its own weekly issue.

**What silently degrades the scan if you deviate.** Each of these is a specific
failure, not a style preference:

- **Manifests go at `<tool>/src/`.** `dependabot.yml` globs
  `directories: ["/toolkit/*/src"]`. A `requirements.txt` or `package.json` at
  the tool's root is still scanned by OSV-Scanner but gets **no Dependabot
  updates at all**, and nothing reports that absence. This is the one deviation
  with no signal.
- **Commit the lockfile.** A lockfile is what pins the resolved tree to
  something reproducible, and for npm it is the only thing either scanner has to
  read. Already required by V2.6.3 and V3.1.7 — this is *why*.
- **Prefer `requirements*.txt` for Python.** `pyproject.toml` and `poetry.lock`
  are read by OSV-Scanner but not by `pip-audit`, so a tool using them gets one
  scanner instead of two, and only the job log says so.
- **A new language needs two edits, in two files.** A Go or Rust tool needs a
  `--config "$RULES_DIR/go"` line added to **both** the validate step and the
  scan loop in the `sast` job — the rules exist upstream under the MIT paths,
  they are simply not passed today — *and* a new `package-ecosystem` entry in
  `dependabot.yml`. Miss the first and SAST silently scans nothing; miss the
  second and its dependencies never update. OSV-Scanner needs neither; it
  detects ecosystems itself.
- **Keep logic out of `.svelte` files and out of inline `<script>` blocks**, per
  [Known gaps](#known-gaps).
- **Don't commit `node_modules`.** `toolkit/.gitignore` excludes it, and that
  exclusion is load-bearing: OSV-Scanner skips what `.gitignore` lists and
  nothing else, so a committed install tree is scanned as if it were the tool's
  own dependencies — one real tree carries 126 `package.json` files, each
  reporting its own advisories against your folder.

**What you owe back.** Triage your folder's weekly issue rather than letting it
accumulate. Record accepted risks and suppressions in the folder's
`SECURITY_REVIEW.md`. Re-check the pinned tool and rule commits at each SPVS
release.

## Verifying a change to this setup

Before merging a change to any scanner, ruleset or workflow here:

```sh
# 1. The workflows must pass the checks they themselves add.
pip install zizmor==1.33.1
zizmor --persona pedantic .          # expected: no findings
actionlint                           # expected: no output

# 2. The rules must load.
opengrep scan --validate --config .github/opengrep

# 3. The reporter and stamper must pass their tests.
python3 -m pytest .github/scripts/

# 4. The scan must reproduce locally.
opengrep scan --config .github/opengrep --taint-intrafile \
  --no-rewrite-rule-ids --no-error toolkit/
osv-scanner scan source --recursive --allow-no-lockfiles toolkit/ \
  --format sarif --output-file /tmp/osv.sarif
pip-audit --strict -r toolkit/spvs-xlsx-audit-workbook/src/requirements.txt
```

Three checks worth doing by hand, because they are the ones that catch a scan
that passes while testing nothing.

**The invariant rules must still fire — and still not fire.** Each rule needs a
fixture on both sides. At minimum: change a `ws.write_string(` to `ws.write(` in
a scratch copy of `generate_workbook.py` and confirm
`spvs-xlsxwriter-untyped-write` reports it; confirm `ws.write("A6", "=1+1")` is
caught too; confirm ``el.innerHTML = `<b>x</b>` `` is *not* reported while
`el.innerHTML = note` is; and confirm a `run: |` block containing `${{ }}` is
reported.

Do not skip this on the grounds that the rules validate and the suite is green.
Four separate defects in these five rules passed `--validate` and were found
only by fixtures: a taint-mode spreadsheet rule that fired on a synthetic case
and reported nothing against the real regression; an A1-notation blind spot; an
`innerHTML` rule that flagged constant template literals while missing
`innerHTML = variable`; and a workflow rule whose regex could not cross a
newline, so it matched no `run: |` body at all. **A rule that loads and finds
nothing is indistinguishable from a clean scan.**

**The ruleset gate must still bite.** Mistype `languages:` as `language:` in the
first rule of `spvs-repo-invariants.yaml` and confirm
`opengrep scan --validate` exits non-zero. Then confirm that `opengrep scan`
with `--skip-invalid-configs` exits **0** on the same input and reports no
findings — that is the failure the gate exists to catch, and seeing it once is
worth more than this paragraph.

**It must still fail closed.** Corrupt a pinned SHA-256 and confirm the job
fails rather than scanning with an unverified binary. Point OSV-Scanner at a
nonexistent path and confirm the "no results file" guard fires. Delete one
report from a scope's set and confirm the reporter refuses rather than rendering
it clean:

```sh
python3 .github/scripts/sarif_to_issue.py --input-dir /tmp/partial \
  --output-dir /tmp/bodies --expect opengrep,osv-scanner   # expected: exit 1
```
