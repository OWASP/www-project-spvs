# spvs-control-explorer

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp)
**Controls covered:** all 291 SPVS 2.0 controls, Levels 1-3
**Shape:** static HTML/CSS/JS, no build step, no server, no dependencies

A dark-mode, browser-based tool for searching, filtering, sorting, and
personally auditing OWASP SPVS 2.0 controls — the full standard, not just
Level 1. Everything stays in your browser; nothing is sent anywhere.

## Quick start

Open `spvs-control-explorer.html` directly in a browser. That's it — no
install, no build, no server.

> **A note on saving your work:** this page saves your audit data (status,
> notes, owner, evidence links, tags) to your browser's `localStorage`, keyed
> to the page's origin. Opening the file via `file://` works, but browsers
> can be inconsistent about `localStorage` under `file://` — Chrome scopes
> storage to the exact file path (so moving/renaming the folder can "lose"
> your data), and other browsers can behave differently still. **Export your
> audit to JSON regularly** as the reliable way to back it up or move it
> between machines. If you'd rather have a stable origin, serve the folder
> instead of opening it directly:
> ```bash
> cd community-tools/spvs-control-explorer
> python3 -m http.server 8000
> # then open http://localhost:8000/spvs-control-explorer.html
> ```

## Features

- **Search** — live keyword search across req ID, name, description, SPVS
  tags, your own tags, and your notes.
- **Filters, two ways** — every filterable column (Stage, Sub-Category,
  Maturity Level, Tags, Status) has a dropdown right in its column header,
  *and* the same filters live in the left sidebar — both control the same
  underlying state, so checking a box in either place updates both.
  Selecting multiple values in one group is OR'd (e.g. Stage = Plan or
  Develop); selecting across groups is AND'd (e.g. Stage = Plan AND
  Level = 1).
- **Sort** — click Req ID, Stage, Requirement, Level, Status, or Last
  Reviewed to sort (toggle ascending/descending). Req ID sorts numerically
  segment-by-segment (V1.2 before V1.10), Stage sorts in pipeline order
  (Plan → Develop → Integrate → Release → Operate), Status sorts in logical
  progress order.
- **Requirement name and description as separate columns** — the full,
  untruncated `req_description` (the actual control you're being asked to
  verify) gets its own dedicated column, not squeezed under the title.
- **Dashboard tab** — six metrics on how well you're covering the standard:
  1. **Overall Progress** — status distribution across all 291 controls.
  2. **Progress by Pipeline Stage** — % implemented within each SPVS stage.
  3. **Progress by Maturity Level** — % implemented within each of Level
     1/2/3, so you can see whether you've actually covered the
     foundational tier before counting progress on Level 2/3.
  4. **Weakest Coverage Areas** — the 5 CSV tags (3+ controls each) with
     the lowest % implemented, to surface risk areas like "secrets" or
     "access-control" falling behind.
  5. **Documentation Coverage** — % of controls with an owner, evidence
     link, or notes recorded, independent of status — a measure of audit
     trail quality, not just completion.
  6. **Review Freshness** — how many controls were reviewed in the last 30
     days, 31-90 days, 90+ days ago, or never, to flag a stale audit.
- **Per-control audit tracking** — click any row to open a slide-over
  panel (not a blocking modal — the table stays visible and usable behind
  it): Status (Not Started / In Progress / Implemented / Not Applicable),
  Owner, Evidence/Link, your own free-form Tags, and Notes. Status changes
  reflect in the table immediately, without closing the panel, and
  `Last Reviewed` is stamped automatically whenever you change Status.
- **Two kinds of tags** — the SPVS CSV's own tags (a fixed vocabulary, for
  browsing) and your own free-form tags you add while auditing (for
  tracking your own process, e.g. `needs-vendor-follow-up`), both filterable.
- **Export / Import JSON** — back up your audit, move it to another
  machine, or hand it off to a teammate.
- **Dark mode by default**, with a light-mode toggle (persisted).

## Export format

```json
{
  "schema_version": "1.0",
  "generated_at": "...",
  "tool": {"name": "spvs-control-explorer", "source": "html"},
  "summary": {"total": 291, "not_started": 0, "in_progress": 0, "implemented": 0, "not_applicable": 0},
  "audits": {
    "V1.1.1": {"status": "implemented", "notes": "...", "owner": "...",
               "evidence_link": "...", "user_tags": [...], "last_reviewed": "..."}
  }
}
```
Import accepts exactly this shape and merges it into your current audit
data (importing doesn't erase controls not mentioned in the file).

## Files

```
spvs-control-explorer.html   # entry point -- open this directly
src/
  styles.css
  app.js
  data.js                    # generated, see Maintenance below
  generate_data_js.py
README.md
```

## Maintenance

If the SPVS 2.0 requirements CSV changes, regenerate `src/data.js` (this
never touches your saved `localStorage` data or any exported JSON — those
live entirely separately from this file):

```bash
cd community-tools/spvs-control-explorer
python3 src/generate_data_js.py
```

This reads `../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv` (relative to
`src/`) and rewrites `src/data.js` from scratch.

## Disclaimer

Community-maintained, unofficial, and not an OWASP-endorsed certification.
A completed audit here is evidence toward a self-assessment, not a
guarantee of compliance.
