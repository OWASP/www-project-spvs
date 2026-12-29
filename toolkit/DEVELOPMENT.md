# Development Conventions

How code in `toolkit/` is written, documented, and dependency-vetted.
These are researched, widely-used conventions (PEP 8/257, Google-style
docstrings, JSDoc) rather than anything invented for this repo -- the goal
is code that reads the same way regardless of which tool or contributor
you're looking at.

## Dependency policy

Prefer the standard library. Add a third-party dependency only when it
does something that is hard to get right by hand (correct YAML/OOXML
parsing, for example).

These tools show how SPVS controls get checked, so their own dependencies
meet the SPVS 2.0 Level 1 dependency controls:

- Versions are pinned exactly in the manifest or a lockfile (V2.6.3), and
  installs use the lockfile as written (V3.1.7).
- Every change is scanned for known vulnerabilities before merge (V3.7.4),
  via `.github/workflows/toolkit-security-scan.yaml`, which runs
  OSV-Scanner over every manifest and lockfile in a tool folder and
  `pip-audit` over every `requirements*.txt` in one. Both resolve the
  transitive tree; they run together because they query different
  advisory databases (OSV.dev and PyPI's own), and because
  `pip-audit --strict` fails on a dependency it cannot collect. The same
  workflow runs OpenGrep over the folder's source, and Dependabot keeps
  the pins current. See
  [`SECURITY_SCANNING.md`](../SECURITY_SCANNING.md) for the whole
  arrangement, including what it does *not* cover.

Before adding a dependency, check it against the V2.6.5 risk signals
(install scripts, low maintainer count, a recent maintainer or ownership
change, no linked source repository) and confirm that:

- It is maintained: a release in the last 24 months, or maintainer
  activity (commits, issue replies, or a security fix) in the last 12.
  Either one passes. A small, finished library can be quiet.
- The pinned version has no known unpatched vulnerability.
- Its license permits use in this repository.

A single-maintainer package is acceptable when no comparable alternative
with a broader team exists. Say so in the justification comment.

Re-run these checks at each SPVS release, when the tools are regenerated
anyway. A dependency that no longer passes gets an issue, and the
maintainers decide there whether to replace it.

Document every dependency with a one-line comment in its `requirements.txt`
(or `package.json`) explaining *why* it's there:

```
# PyYAML: parses workflow YAML structurally for the interpolation/lockfile
# heuristic checks, instead of fragile raw-text scanning.
PyYAML==6.0.4
```

If a dependency stops meeting this bar later, open an issue. Replacement
is one option -- see `spvs-xlsx-audit-workbook`'s switch from openpyxl (no
release since mid-2024) to XlsxWriter for a worked example, including how
to verify the replacement didn't change behavior.

## Python style

- PEP 8 formatting.
- PEP 257 + Google-style docstrings: a one-line summary (imperative or
  descriptive, whichever reads more naturally), a blank line, then a longer
  description only if the function isn't self-evident from its name and
  that summary. Use `Args:`/`Returns:` sections when the parameters or
  return value need explanation beyond their type hints.
- Every module gets a module-level docstring stating its purpose. Generator
  scripts document the regenerate command right there, not just in the
  owning tool's README.
- Comment the *why*, not the *what* -- a non-obvious API quirk (a 204 vs.
  404 meaning enabled/disabled with no JSON body), a design tradeoff
  (why a check returns `needs_review` instead of a hard pass/fail), or a
  security-relevant invariant (why a user-supplied URL isn't an SSRF risk
  here) are all worth a comment. "increments the counter" is not.

## JavaScript style

- A top-of-file comment stating the module's purpose and a rough map of
  its sections.
- A plain `// ---------- section name ----------` comment above each
  logical group of functions (persistence, rendering, event wiring, etc.)
  -- mirrors the section comments already used in this repo's CSS.
- JSDoc-lite (a `/** ... */` block with a one-line description, `@param`/
  `@returns` only when genuinely non-obvious) for any function whose
  inputs/outputs aren't clear from its name and call site.

## Claude Code skill format

For any `SKILL.md` in this repo:

- The folder is named for the skill's `name` field. A skill is installed
  by copying its folder into `~/.claude/skills/`, so a mismatch means the
  install command has to rename it, and any relative path in `SKILL.md`
  pointing outside the folder is dead once it's there. Write `SKILL.md` so
  it stands alone: refer to sibling tools by name, not by `../path`.
- Frontmatter `description` front-loads trigger phrases, the literal
  words/phrases a user might type, tool names, task shapes, rather than
  just summarizing what the skill does. That field is the only thing
  Claude reads to decide whether to reach for the skill.
- Frontmatter `allowed-tools` only pre-approves the listed tools so they run
  without a prompt. It does not restrict other tools. `disallowed-tools`
  blocks tools, but without `context: fork` only for the rest of that turn.
  A skill's prose must not claim a restriction the frontmatter doesn't
  enforce, and a read-only skill should not pre-approve `Write` or `Edit`.
- Body structure: `## Why this skill exists` (the motivating problem),
  `## When to use this` (bullet triggers, a human-skimmable mirror of the
  frontmatter description), `## Step 0: Prerequisite check` (verify
  whatever the skill depends on before doing real work, and say so plainly
  if something's missing rather than failing confusingly partway through),
  then numbered `## Step N: ...` sections for the actual process.
- If the skill produces a structured report or any fixed-format output,
  give it its own `### Voice` subsection (tone rules specific to this
  skill's task) and a `### Format` subsection with the *exact* output
  template in a code fence, not a prose description of what the output
  should contain.
- A full-report-producing skill (as opposed to a short verdict/answer)
  ends with an explicit step offering to save the output to a path the
  user names, never writing a file without asking first.
- Pair every `SKILL.md` with a `README.md`: `SKILL.md` is what Claude
  reads (plain heading, no art/badges there), `README.md` is what a human
  reads before installing it. The README gets the full presentation
  treatment: an ASCII banner (figlet `big` font) of the skill's title, an
  italic accent line ("Accent: [color]. [why, tied to what the skill
  actually does]"), a title heading with one fitting emoji, a bold
  **Operational Title: ...** one-liner, an italic positioning line naming
  what this skill is part of
  and when to reach for it, then shields.io badges (Claude Code Skill,
  a skill-specific metric, a Focus badge, License). Body sections:
  Overview -> How it flows (an ASCII box-flowchart mirroring the SKILL.md
  steps) -> Prerequisites -> Installation -> Usage (literal trigger-phrase
  examples in fenced blocks) -> Example run -> a coverage/capability table
  -> Limitations -> a cross-reference section to any related tool/skill in
  this repo -> `## Maintenance` (if the skill bundles generated data) ->
  `## License`. Adapt repo-specific conventions (no OWASP marketplace
  plugin exists here, so "Installation" is a manual copy, not a
  `/plugin install` command) rather than copying them literally.

## File layout

- Every tool is one folder directly under `toolkit/`, named
  `spvs-<shape>-<what>` so the shape is the first thing you read:
  `spvs-cli-level1-checker/`, `spvs-skill-level1-self-assessment/`,
  `spvs-xlsx-audit-workbook/`. Someone scanning the directory should be
  able to tell what they are about to open without expanding it.
- A tool folder is **self-contained**: its README, its license,
  its screenshots, and anything it generates live inside it. A tool that
  ships code carries a copy of `toolkit/LICENSE` as `LICENSE`, so someone
  can copy the folder out of this repo and still have working docs and the
  license terms. The only things a tool may reference outside itself are
  the requirements CSV it generates from and the repo `LICENSE.md` for
  control data and docs.
- The entry point (an HTML file, a CLI's main script, etc.) stays at the
  tool's root; supporting CSS/JS/generator scripts that aren't the entry
  point live in `src/`.
- **A tool's dependency manifest goes in `src/` too, and that placement is
  load-bearing rather than cosmetic.** `.github/dependabot.yml` globs
  `/toolkit/*/src`, so a `requirements.txt` or `package.json` left at a
  tool's root still gets scanned for vulnerabilities but receives no
  Dependabot updates at all -- and nothing anywhere reports that absence.
  It is the one layout deviation that fails silently. See
  [`SECURITY_SCANNING.md`](../SECURITY_SCANNING.md), "Adding a new tool to
  the scan", for the rest of the contract, including the two separate
  edits a tool in a new language needs.
- Screenshots live in the tool's own `screenshots/` folder, not a shared
  asset directory -- a shared one breaks every forked copy's README.
- Any generated file (bundled control-data snapshots, built assets) carries
  a `// Generated by <script> -- do not edit by hand.` header comment
  pointing at the regen command, and the owning README documents that
  command under a `## Maintenance` heading.

## Security checklist

Worth a deliberate check whenever you touch code here.

Five of these are now also enforced automatically and are marked **[enforced]**
below. Four are checked by `.github/opengrep/spvs-repo-invariants.yaml` over
the code in this folder: the spreadsheet-formula-injection sink, `innerHTML`
assignment, disabled TLS verification, and a missing request timeout.

The fifth -- `${{ }}` in a `run:` body -- is enforced for *this repository's
workflows* by zizmor's `template-injection` audit in
`.github/workflows/pipeline-definition-scan.yaml`, not by the OpenGrep rule.
There is an OpenGrep rule for it too, but the SAST job scans only `toolkit/*/`,
so that rule applies to a workflow file shipped *inside* a tool and to nothing
else. Worth knowing which tool is actually watching: if the next toolkit entry
is a GitHub Action, both apply; today only zizmor does.

The rest still need a human -- a rule cannot tell whether a comment justifying
an SSRF non-risk is *correct*, only that one exists. Do not read an automated
pass as having checked this list.

- Never log, print, or persist an auth token/secret -- hold it in memory
  only, for exactly as long as it's needed.
- **[enforced]** Don't disable TLS certificate verification (no
  `verify=False`, no unverified SSL contexts) for any outbound request.
- **[enforced]** Never build DOM content by concatenating strings into
  `innerHTML` --
  use `textContent`/DOM APIs for anything that includes user- or
  API-sourced text. This is what keeps free-form audit notes/tags safe to
  render without risking DOM-based XSS.
- Pin new dependencies to an exact version from the official package
  registry (PyPI, npm) -- never a raw URL or VCS reference.
- If a tool accepts a user-supplied URL/hostname (like a GitHub Enterprise
  Server base URL), note in a comment why it isn't an SSRF risk in this
  context (a local CLI the user points at their own target isn't the same
  threat model as a server accepting requests from anyone) -- or fix it if
  it actually is one.
- **[enforced]** Every outbound request sets a timeout. Without one, `requests` waits
  forever, which in CI means a hung connection silently consumes the
  job's whole time budget instead of failing.
- **[enforced] Never interpolate `${{ ... }}` into a GitHub Actions `run:` body.**
  Pass values through `env:` and read them as quoted shell variables.
  A caller can wire any action input to `github.event.*`, which an
  attacker controls, so an inline expression splices attacker text into
  shell source. (This repo shipped that bug; see the fix in the
  GitHub Action tool's `action.yml`.) Pin third-party
  actions to a full commit SHA, not a mutable tag.
- **Validate anything read back from a file, including your own tool's
  export format.** A file the user merely opened is untrusted input. An
  unvalidated status field in an import once propagated `NaN` through
  every metric in the control explorer's dashboard.
- **[enforced] Guard against spreadsheet formula injection** anywhere this code
  writes a `.csv` or `.xlsx` that someone else will open. Excel and Sheets
  execute a cell beginning with `=`, `+`, `-` or `@`. Use XlsxWriter's
  typed `write_string`/`write_number` rather than the generic `write()`,
  and prefix a `'` on CSV cells that start with those characters.
- Prefer a Content-Security-Policy on any HTML tool, even one opened from
  `file://`. `default-src 'none'` plus the few sources actually needed
  turns "this tool sends nothing anywhere" from a claim in the README into
  something the browser enforces. Keeping `'unsafe-inline'` out of
  `style-src` means applying dynamic styles through the CSSOM
  (`node.style.width = ...`) rather than through style attributes.
