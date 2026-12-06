---
name: spvs-level1-self-assessment
description: Walk a user through a full OWASP SPVS 2.0 Level 1 self-assessment of their own pipeline/repo, optionally ingesting a spvs-level1-checker CLI JSON report to pre-fill the controls it already checked. Trigger this whenever the user asks to assess, audit, or check compliance against OWASP SPVS, "Secure Pipeline Verification Standard", or "SPVS Level 1", or pastes/mentions a spvs-check report.json and asks what to do with it.
---

# SPVS Level 1 Self-Assessment

## Why this skill exists

Of the 85 OWASP SPVS 2.0 Level 1 controls, only 14 are things a script can
check against a live GitHub repo or org (branch protection, secret
scanning, org MFA, and a handful of others, see the `spvs-level1-checker`
CLI in `../cli/`). The other 71 are policy and process controls, no API
tells you whether a secrets policy exists or developers acknowledged it.
This skill is the conversational half of that split: it covers every
control the CLI can't, and ties both halves together into one report
instead of leaving the auditor with two disconnected artifacts.

This is read-only/advisory: never modify the user's repo or pipeline as
part of this skill. The output is a self-assessment report, not a change.

## When to use this

- The user asks to assess, audit, or self-certify against OWASP SPVS
  Level 1, or asks "what SPVS controls do I need for Level 1."
- The user has a `spvs-check` CLI `report.json` and wants to finish the
  controls it couldn't automate.
- The user asks something like "am I SPVS compliant" or "help me fill out
  an SPVS audit" without yet having run the CLI at all.

## Step 0: Prerequisite check

Confirm `references/level1-controls.csv` is present before doing anything
else, it's this skill's only data source and there's no live fallback (see
[Reference material](#reference-material) for why it's bundled rather than
read from the live SPVS repo). If it's missing, stop and say so rather than
guessing at the control list from memory.

If the user mentions a CLI report, confirm you can actually read that
`report.json` path before relying on it in Step 1. If they haven't run the
CLI and their target repo is on GitHub, mention `../cli/` exists as a
faster path for the 14 automatable controls, but don't block the
walkthrough on it, Step 2 covers all 85 controls on its own if needed.

## Step 1: Check for an existing CLI report

Ask whether the user has already run the `spvs-check` CLI (`../cli/`) and
has a `report.json`. If yes, read it and use its `schema_version: "1.0"`
structure:

- For each entry in `results`, surface the CLI's `status`/`evidence` to the
  user and ask them to **confirm** it rather than re-deriving it from
  scratch. If `status` is `needs_review`, still ask for the user's own
  evidence, the CLI couldn't fully verify that one either.
- The report's own `not_automatable` list tells you exactly which req_ids
  still need a full manual walkthrough (should be the same ~71 either way,
  but trust the report's list over recomputing it).

If the user has no CLI report, or their repo isn't on GitHub (the CLI only
supports GitHub), skip straight to Step 2 for all 85 controls.

## Step 2: Manual walkthrough

Group the remaining req_ids by `category_name` (stage) then
`sub-category_name`, and for each one:

1. Read out the `req_description` ("Verify that...").
2. Ask the user: implemented / partially implemented / not implemented /
   not applicable.
3. If implemented or partial, ask for a one-line evidence note (a doc
   link, a policy name, "confirmed in team standup," etc.), this is what
   makes the report useful as an audit trail, not just a checklist.
4. Record the answer as a result entry: `status` is `pass` (implemented),
   `fail` (not implemented), `needs_review` (partial), or `skipped` (not
   applicable), with `confidence: "high"` and `source: "interview"`.

Keep the pace brisk, one control at a time. Don't dump all 85 descriptions
on the user up front, and don't editorialize on what a control means
beyond reading its `req_description`, that's the standard's wording, not
this skill's to paraphrase or soften.

## Step 3: Assemble and render the report

Produce one JSON object using the exact same schema as the CLI
(`schema_version`, `generated_at`, `target`, `tool`, `summary`,
`results[]`, `not_automatable[]`), with `tool.source` set to `"skill"` if
nothing came from a CLI report, or `"combined"` if one did. Tag each
result's `source` field `"cli"` or `"interview"` so a future diff can tell
which controls were re-verified by hand.

### Voice

- Ask one question at a time. No preamble before a question, no
  restating what the control description already said.
- When recording an answer, don't add commentary, "Got it" or "Makes
  sense" before the next question, just ask it.
- Evidence notes are the user's words, not a rewritten/formalized version
  of them. Don't upgrade "we have a doc" into "A documented policy is
  maintained."
- No hedge words (probably, should be fine) when recording a `pass`, if
  the user says implemented, record it as implemented. Confidence here
  comes from the interview itself, not from this skill second-guessing it.
- Contractions are fine, this is a conversation, not a compliance filing.

### Format

Render the same Markdown table format the CLI's `render_markdown()` uses
(see `../cli/spvs_check/report.py`), so a report from either tool looks
identical:

```markdown
# OWASP SPVS 2.0 Level 1 Self-Assessment Report

- Target: `<org/repo or other identifier the user gave you>`
- Generated: <ISO 8601 timestamp>
- Tool: spvs-level1-checker v<version> (<cli|skill|combined>)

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

Omit the `error` row if its count is 0, same as the CLI does. Every
control ends up in the Results table, `not_automatable` should always be
0 in this skill's own output since Step 2 covers everything the CLI
didn't.

## Offer to save

Ask where to save both the JSON and Markdown files; don't write anywhere
without the user naming a path first. This is a full report worth keeping
and diffing over time (re-running the skill next quarter), not a
throwaway answer, so always offer this rather than only printing the
report inline.

## Reference material

- `references/level1-controls.csv`: bundled snapshot of the 85 Level 1
  rows from the upstream SPVS repo's `2.0/OWASP_SPVS_2.0_-en_Requirements.csv`.
  Bundled rather than read live because this skill runs against the
  user's own repo, which won't have the SPVS repo checked out, see
  [`README.md`](README.md#maintenance) for the regeneration command if
  this ever looks stale.
- `../cli/spvs_check/report.py`: the report schema and Markdown renderer
  this skill mirrors.
