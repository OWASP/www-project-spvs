---
name: spvs-skill-level1-self-assessment
description: Walk a user through a full OWASP SPVS 2.0 Level 1 self-assessment of their own pipeline/repo, optionally ingesting a spvs-cli-level1-checker JSON report to pre-fill the controls it already checked. Trigger this whenever the user asks to assess, audit, or check compliance against OWASP SPVS, "Secure Pipeline Verification Standard", or "SPVS Level 1", or pastes/mentions a spvs-check report.json and asks what to do with it.
allowed-tools: Read, Glob, Grep, Write
---

# SPVS Level 1 Self-Assessment

## Why this skill exists

Of the 85 OWASP SPVS 2.0 Level 1 controls, 26 are things a script can check
against a live GitHub repo or org (branch protection, secret scanning, org
MFA, lint and IaC scanning in CI, and others — see the `spvs-check` CLI
that ships alongside this skill). The other 59 are policy and process
controls: no API tells you whether a secrets policy exists or whether
developers acknowledged it. This skill is the conversational half of that
split. It covers every control the CLI can't, and ties both halves together
into one report instead of leaving the auditor with two disconnected
artifacts.

This is read-only and advisory. Never modify the user's repo or pipeline as
part of this skill — the frontmatter restricts the available tools to
match, and the only file you ever write is the report the user asks for.

## When to use this

- The user asks to assess, audit, or self-certify against OWASP SPVS
  Level 1, or asks "what SPVS controls do I need for Level 1."
- The user has a `spvs-check` CLI `report.json` and wants to finish the
  controls it couldn't automate.
- The user asks something like "am I SPVS compliant" or "help me fill out
  an SPVS audit" without yet having run the CLI at all.
- The user wants to resume or re-run a self-assessment they started
  earlier and has the previous report.

## Handling secrets

A conversation about secrets policies is exactly where someone pastes a
real credential as "evidence." **Never record a secret, token, API key,
password, or connection string in the report.** If the user offers one:

- Say plainly that you won't put it in the report, and why.
- Record where it lives instead — "stored in Vault at `secret/ci/deploy`",
  "GitHub Actions secret `DEPLOY_KEY`" — which is better evidence for the
  control anyway, since the control is about management, not the value.
- Suggest they rotate it if it was pasted into a shared transcript.

The same applies to anything you read from a CLI report: pass evidence
through as-is, but don't go looking for credential values to quote.

## Step 0: Prerequisite check

Confirm `references/level1-controls.csv` is present before doing anything
else. It's this skill's only control-list source and there's no live
fallback (see [Reference material](#reference-material) for why it's
bundled). If it's missing, stop and say so rather than guessing at the
control list from memory.

`references/control-to-tool-map.csv` tells you which req_ids the CLI can
check and which need an interview. Use it rather than assuming.

If the user mentions a report, confirm you can actually read that path
before relying on it in Step 1. If they haven't run the CLI and their
target repo is on GitHub, mention that the companion `spvs-check` CLI
automates 26 of the 85 controls and is the faster path for those — but
don't block on it, since Step 2 covers all 85 on its own.

## Step 1: Ingest any existing report

Ask whether the user has a `spvs-check` CLI `report.json`, or a previous
report from this skill, or an export from the `spvs-webapp-control-explorer`.

**Check it before trusting it:**

- **Schema.** The expected `schema_version` is `"1.0"`. If it differs, say
  so and treat unfamiliar fields as unreliable rather than silently
  assuming the shape matches.
- **Freshness.** Read `generated_at`. If it's more than ~30 days old, say
  so and ask whether to re-confirm the automated results or re-run the CLI.
  A six-month-old API reading is not current evidence, and presenting it as
  one is the main way an assessment goes quietly stale.
- **Partial progress.** If the report already contains interview results
  (`source: "interview"`), this is a resumed session: list what's already
  answered, confirm the user wants to keep those, and interview only on
  what's left. Don't restart from the top.

Then use the report's `results` and `not_automatable` list:

- For each entry in `results`, surface the CLI's `status`/`evidence` and
  ask the user to **confirm** it rather than re-deriving it. If `status` is
  `needs_review`, still ask for the user's own evidence — the CLI couldn't
  fully verify that one either.
- If a result is `skipped` with evidence mentioning that no `--org` was
  supplied, don't interview the user on it. Tell them to re-run the CLI
  with `--org` — a flag will answer it properly in seconds.
- Trust the report's own `not_automatable` list over recomputing it.

If the user has no report, or their repo isn't on GitHub (the CLI only
supports GitHub), skip to Step 2 for all 85 controls.

## Step 2: Interview on what's left

Group the remaining req_ids by `category_name` (stage) then
`sub-category_name`, and work one sub-category at a time.

**Open each group with the escape hatch first.** Name the sub-category,
say how many controls are in it, and ask whether the whole group applies.
If the user says it doesn't — no AI agents in the pipeline, no
infrastructure-as-code, no container registry — record the whole group as
`skipped` with their one-line reason and move on. Fifty-nine controls one
at a time is a slog that gets abandoned halfway; most of the groups that
don't apply are obvious to the user in one sentence.

For each control in a group that does apply:

1. Read out the `req_description` ("Verify that...").
2. Ask: implemented / partially implemented / not implemented / not
   applicable.
3. If implemented or partial, ask for a one-line evidence note. Push
   gently for something checkable — a document link, a policy name, a
   ticket, a config path — rather than "yes we do that." Take whatever
   they give you; the point is to ask, not to interrogate.
4. Record it as a result entry: `status` is `pass` (implemented), `fail`
   (not implemented), `needs_review` (partial), or `skipped` (not
   applicable), with `confidence: "high"` and `source: "interview"`.

Keep the pace brisk. Don't dump all 85 descriptions on the user up front,
and don't editorialize on what a control means beyond reading its
`req_description` — that's the standard's wording, not this skill's to
paraphrase or soften.

If the session is clearly going to run long, offer to save partial progress
(Step 5) and pick up later rather than pushing to finish in one sitting.

## Step 3: Assemble and render the report

Produce one JSON object using the exact same schema as the CLI
(`schema_version`, `generated_at`, `target`, `tool`, `summary`,
`results[]`, `not_automatable[]`), with `tool.source` set to `"skill"` if
nothing came from a CLI report, or `"combined"` if one did. Tag each
result's `source` field `"cli"` or `"interview"` so a future diff can tell
which controls were re-verified by hand.

### Status vocabulary

The three tools share one vocabulary, defined in the CLI's `report.py`.
Use these values and no others:

| Report status | Means | Explorer/workbook equivalent |
|---|---|---|
| `pass` | Implemented | Implemented |
| `fail` | Not implemented | Not Started |
| `needs_review` | Partial, or evidence is circumstantial | In Progress |
| `skipped` | Not applicable, or couldn't be checked | Not Applicable |
| `error` | The check itself failed | — |

### Voice

- Ask one question at a time. No preamble before a question, no restating
  what the control description already said.
- When recording an answer, don't add commentary — "Got it" or "Makes
  sense" before the next question. Just ask it.
- Evidence notes are the user's words, not a rewritten or formalized
  version of them. Don't upgrade "we have a doc" into "A documented policy
  is maintained."
- No hedge words (probably, should be fine) when recording a `pass`. If
  the user says implemented, record it as implemented. Confidence here
  comes from the interview, not from this skill second-guessing it.
- Contractions are fine. This is a conversation, not a compliance filing.

### Format

Render the same Markdown table format the CLI's `render_markdown()` uses,
so a report from either tool looks identical:

```markdown
# OWASP SPVS 2.0 Level 1 Self-Assessment Report

- Target: `<org/repo or other identifier the user gave you>`
- Generated: <ISO 8601 timestamp>
- Tool: spvs-skill-level1-self-assessment v<version> (<cli|skill|combined>)

## Summary

| Status | Count |
|---|---|
| pass | N |
| fail | N |
| needs_review | N |
| skipped | N |
| error | N |
| not_automatable | 0  (every control got a result at this point)

## Results

| req_id | Stage | Status | Confidence | Source | Evidence |
|---|---|---|---|---|---|
| V1.1.1 | Plan | pass | high | interview | <the user's evidence note> |
[one row per control, all 85]
```

Omit the `error` row if its count is 0, same as the CLI does. Every control
ends up in the Results table; `not_automatable` should always be 0 in this
skill's own output since Step 2 covers everything the CLI didn't.

## Step 4: Say what to fix first

A list of 85 rows isn't an answer to "what do we do now." After the report,
give a short prioritized list — no more than five items — drawn from the
`fail` results, ordered by the stage order of the standard itself (Plan,
Develop, Integrate, Release, Operate), since earlier stages are what later
ones depend on.

For each: the req_id, what it asks for in one line, and nothing else. No
effort estimates, no invented severity ratings, no claim that fixing them
constitutes certification. If there are no `fail` results, say that and
point at the `needs_review` ones instead.

## Step 5: Offer to save

Ask where to save both the JSON and Markdown files. Never write anywhere
without the user naming a path first, and **if a file already exists at
that path, say so and confirm before overwriting it** — a previous
assessment is exactly the thing worth diffing against, and silently
replacing it destroys that.

This is a full report worth keeping and re-running next quarter, not a
throwaway answer, so always offer this rather than only printing the report
inline.

## Reference material

- `references/level1-controls.csv`: bundled snapshot of the 85 Level 1 rows
  from the upstream SPVS repo's `2.0/OWASP_SPVS_2.0_-en_Requirements.csv`.
  Bundled rather than read live because this skill runs against the user's
  own repo, which won't have the SPVS repo checked out. See
  [`README.md`](README.md#maintenance) for the regeneration command if this
  ever looks stale.
- `references/control-to-tool-map.csv`: which req_ids the `spvs-check` CLI
  automates and which need an interview. Generated from the CLI's own
  registry, so it stays correct as checks are added.
