# Development Conventions

How code in `community-tools/` is written, documented, and dependency-vetted.
These are researched, widely-used conventions (PEP 8/257, Google-style
docstrings, JSDoc) rather than anything invented for this repo -- the goal
is code that reads the same way regardless of which tool or contributor
you're looking at.

## Dependency policy

Prefer the standard library. Add a third-party dependency only when it
provides a real, hard-to-replicate win over writing it yourself (correct
YAML/OOXML parsing, for example), and only if it's **well-supported**:

- Multiple contributors, not a single-maintainer project if an equally
  capable alternative with a broader team exists.
- Commits within the last month -- not just a recent release. Check the
  actual commit history, not just an automated score from a site like
  Snyk (these can lag badly; verify release dates on PyPI/npm directly).

Document every dependency with a one-line comment in its `requirements.txt`
(or `package.json`) explaining *why* it's there:

```
# PyYAML: parses workflow YAML structurally for the interpolation/lockfile
# heuristic checks, instead of fragile raw-text scanning. Actively
# maintained -- 6.0.4 released days before this was written.
PyYAML>=6.0
```

If a dependency stops meeting this bar later, that's a legitimate reason to
replace it -- see `spvs-audit-workbook`'s switch from openpyxl (no release
since mid-2024) to XlsxWriter for a worked example, including how to verify
the replacement didn't change behavior.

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

For any `SKILL.md` in this repo (not just `spvs-level1-checker/skill/`):

- Frontmatter `description` front-loads trigger phrases, the literal
  words/phrases a user might type, tool names, task shapes, rather than
  just summarizing what the skill does. That field is the only thing
  Claude reads to decide whether to reach for the skill.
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

- A tool's folder is named `<tool-name>/`, no username prefix -- see the
  root [`README.md`](README.md#adding-a-new-tool) for the full convention.
  Attribution goes in the README/catalog Author line instead.
- The entry point (an HTML file, a CLI's main script, etc.) stays at the
  tool's root; supporting CSS/JS/generator scripts that aren't the entry
  point live in `src/`.
- Any generated file (bundled control-data snapshots, built assets) carries
  a `// Generated by <script> -- do not edit by hand.` header comment
  pointing at the regen command, and the owning README documents that
  command under a `## Maintenance` heading.

## Security checklist

Worth a deliberate check whenever you touch code here:

- Never log, print, or persist an auth token/secret -- hold it in memory
  only, for exactly as long as it's needed.
- Don't disable TLS certificate verification (no `verify=False`, no
  unverified SSL contexts) for any outbound request.
- Never build DOM content by concatenating strings into `innerHTML` --
  use `textContent`/DOM APIs for anything that includes user- or
  API-sourced text. This is what keeps free-form audit notes/tags safe to
  render without risking DOM-based XSS.
- Pin new dependencies to a version range from the official package
  registry (PyPI, npm) -- never a raw URL or VCS reference.
- If a tool accepts a user-supplied URL/hostname (like a GitHub Enterprise
  Server base URL), note in a comment why it isn't an SSRF risk in this
  context (a local CLI the user points at their own target isn't the same
  threat model as a server accepting requests from anyone) -- or fix it if
  it actually is one.
