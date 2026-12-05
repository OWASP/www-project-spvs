---
name: spvs-level1-self-assessment
description: Walks a user through a full OWASP SPVS 2.0 Level 1 self-assessment of their own pipeline/repo, optionally ingesting a spvs-level1-checker CLI JSON report to pre-fill automatable controls, then produces a combined compliance report. Use when the user asks to assess, audit, or check compliance against OWASP SPVS, "Secure Pipeline Verification Standard", or SPVS Level 1.
---

# SPVS Level 1 Self-Assessment

Walk the user through a complete self-assessment against all 85 OWASP SPVS
2.0 Level 1 controls, bundled in `references/level1-controls.csv`
(columns: `category_id, category_name, sub-category_id, sub-category_name,
req_id, req_name, req_description, tags`). This is read-only/advisory:
never modify the user's repo or pipeline as part of this skill.

This CSV is a snapshot of the Level 1 rows from the upstream
`2.0/OWASP_SPVS_2.0_-en_Requirements.csv` in the OWASP SPVS repo. If it ever
looks stale compared to a newer SPVS release the user references, say so
rather than silently treating it as current.

## Step 1 — check for an existing CLI report

Ask whether the user has already run the `spvs-check` CLI
(`../cli/`) and has a `report.json`. If yes, read it and use its
`schema_version: "1.0"` structure:

- For each entry in `results`, surface the CLI's `status`/`evidence` to the
  user and ask them to **confirm** it rather than re-deriving it from
  scratch. If `status` is `needs_review`, still ask for the user's own
  evidence — the CLI couldn't fully verify that one.
- The report's own `not_automatable` list tells you exactly which req_ids
  still need a full manual walkthrough (should be the same ~71 either way,
  but trust the report's list over recomputing it).

If the user has no CLI report, skip straight to Step 2 for all 85 controls.

## Step 2 — manual walkthrough

Group the remaining req_ids by `category_name` (stage) then
`sub-category_name`, and for each one:

1. Read out the `req_description` ("Verify that...").
2. Ask the user: implemented / partially implemented / not implemented /
   not applicable.
3. If implemented or partial, ask for a one-line evidence note (a doc link,
   a policy name, "confirmed in team standup," etc.) — this is what makes
   the report useful as an audit trail, not just a checklist.
4. Record the answer as a result entry: `status` is `pass` (implemented),
   `fail` (not implemented), `needs_review` (partial), or `skipped` (not
   applicable), with `confidence: "high"` and `source: "interview"`.

Keep the pace brisk — one control at a time, don't make the user scroll
through all 85 descriptions up front.

## Step 3 — assemble the combined report

Produce one JSON object using the exact same schema as the CLI
(`schema_version`, `generated_at`, `target`, `tool` with
`source: "skill"` or `"combined"` if merging a CLI report, `summary`,
`results[]`). Tag each result's `source` field `"cli"` or `"interview"` so
a future diff can tell which controls were re-verified by hand.

Render the same Markdown table format the CLI uses (summary counts table,
then a results table) so reports from either tool look identical. Offer to
save both files to a path the user names; don't write anywhere without
asking.

## Notes

- Never claim OWASP endorsement or official certification — this is a
  community self-assessment aid.
- If the user's repo isn't on GitHub (the CLI only supports GitHub), the
  manual walkthrough in Step 2 still applies to all 85 controls — just
  skip Step 1.
