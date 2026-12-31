# spvs-webapp-control-explorer

**Shape:** static HTML/CSS/JS, no build step, no server, no dependencies
**Controls covered:** all 291 SPVS 2.0 controls, Levels 1-3
**Part of:** the [SPVS community tools](../) set

A dark-mode, browser-based tool for searching, filtering, sorting, and
personally auditing OWASP SPVS 2.0 controls — the full standard, not just
Level 1. Everything stays in your browser; nothing is sent anywhere.

![Controls](screenshots/controls.png)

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
> cd community-tools/spvs-webapp-control-explorer
> python3 -m http.server 8000
> # then open http://localhost:8000/spvs-control-explorer.html
> ```

## How you'd actually use this

**1. Narrow the scope first.** Hit **Level 1 only** under Quick views. 85
controls is a real audit; 291 is a research project. The Stage filters cut
it further — one stage is one conversation with one team.

**2. Work the list with the keyboard.** `j`/`k` move down and up, `1`-`4`
set the focused control's status, `Enter` opens the detail panel for the
ones that need an owner or evidence. Press `?` for the full list. This is
the difference between an afternoon and a week: most controls are a single
keystroke, and only the interesting ones need the panel.

**3. Use the status dropdown in the row** for one-off changes, and
**Set all shown to** for a whole filtered group — filter to a sub-category
you know doesn't apply, set it to Not Applicable in one action. It applies
immediately, with a few seconds to **Undo** in a toast at the bottom of
the screen; after that it's final, same as any other status change.

**4. Record evidence as you go.** The Evidence/Link field turns into a
clickable link for `http(s)` URLs, and a bare `http(s)` URL typed into
Notes does the same in a small preview underneath it. Notes are where the
reasoning lives — particularly for anything marked Not Applicable, which
is the first thing anyone reviewing your audit will question.

**5. Check the Dashboard tab** for where you stand and which areas are
lagging. **Weakest Coverage Areas** is the one that tends to change plans.

**6. Export before you close the tab.** See the storage note above — this
matters more than it sounds.

### Starting from a CLI run

If your pipeline is on GitHub, run the
[`spvs-cli-level1-checker`](../spvs-cli-level1-checker/) first and import its
`report.json` here. Its verdicts become statuses and its evidence strings
become notes, so you arrive with 26 Level 1 controls already answered and
sourced. The import recognizes a CLI report by its shape, so it's the same
**Import** button:

| CLI verdict | becomes |
|---|---|
| `pass` | Implemented |
| `fail` | Not Started |
| `needs_review` | In Progress |
| `skipped` | no change (the CLI couldn't check it; an untouched control stays Not Started) |

Re-importing after a later CLI run updates the status of every control the CLI
checked, including ones you set by hand. `skipped` and `error` results leave
status alone, and CLI evidence is added to your notes without replacing them.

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
- **Compliance crosswalks** — each control's NIST 800-53, NIST SSDF and
  OWASP CI/CD Top 10 mappings, straight from the requirements CSV. They
  appear in the detail panel, they're filterable in the sidebar, they're
  searchable (typing `CICD-SEC-6` or `SA-15` finds the controls that map
  to it), and they're included in the CSV and Markdown exports. If you
  already report against one of those frameworks, this is how you get
  from it to the SPVS controls that correspond.

  Coverage is uneven because the published mappings are: NIST 800-53
  covers all 291 controls, NIST SSDF covers 220, OWASP CI/CD Top 10
  covers 210. A control with no mapping says "no published mapping"
  rather than showing a blank, since a blank reads as missing data.
- **Inline status + bulk edit** — set a control's status straight from its
  row, or apply one status to every row currently shown. Either way shows
  a toast confirming what changed; a bulk edit's toast includes an Undo
  for a few seconds.
- **Keyboard-first** — `/` search, `j`/`k` navigate, `1`-`4` set status,
  `Enter` open, `Esc` close, `?` for the list, `Ctrl`/`Cmd`+`K` for the
  command palette. Rows are focusable and the detail panel traps and
  restores focus, so the whole tool is usable without a mouse.
- **Command palette** — `Ctrl`/`Cmd`+`K` opens a jump-to-control-or-command
  box: type a req ID or name to open it directly, or run an action
  (export, toggle theme/density/grouping, a Quick view) without leaving
  the keyboard.
- **Density toggle** — compact roughly triples the rows on screen by
  clamping the long text columns to two lines.
- **Deep links** — the URL carries the current filters, search and sort,
  and `#V3.7.1` opens that control directly. Both are shareable.
- **Export JSON, CSV, or Markdown** — JSON is the re-importable backup;
  CSV and Markdown export whatever is currently filtered, for a
  spreadsheet or a written report.
- **Import** — this tool's own export, or a `spvs-check` CLI
  `report.json` (see above).
- **Dark mode by default**, with a light-mode toggle (persisted).

## Security notes

This tool renders free-form text you typed and files you chose to open, so
a few invariants are deliberate rather than incidental:

- **Nothing leaves your browser.** The page ships a Content-Security-Policy
  of `default-src 'none'` with only same-origin scripts and styles
  permitted — no network destination of any kind is allowed, so a future
  edit that adds an analytics snippet or a CDN font fails visibly instead
  of quietly shipping audit data somewhere.
- **All text reaches the DOM via `textContent`**, never `innerHTML` with
  interpolated strings. Notes and tags cannot become markup.
- **Imported files are validated, including this tool's own exports.** An
  unrecognized status, a tag list that isn't a list, or an unparseable
  date is discarded rather than stored. (Before this was enforced, a
  malformed import made the whole Dashboard read `NaN`.)
- **Evidence links are restricted to `http`/`https`.** A stored
  `javascript:` URL is never turned into a clickable link.
- **CSV export neutralizes leading `=`, `+`, `-` and `@`**, so a note
  can't execute as a formula when the export is opened in Excel or Sheets.

## Export format

```json
{
  "schema_version": "1.0",
  "generated_at": "...",
  "tool": {"name": "spvs-webapp-control-explorer", "source": "html"},
  "summary": {"total": 291, "not_started": 0, "in_progress": 0, "implemented": 0, "not_applicable": 0},
  "audits": {
    "V1.1.1": {"status": "implemented", "notes": "...", "owner": "...",
               "evidence_link": "...", "user_tags": [...], "last_reviewed": "..."}
  }
}
```
Import accepts this shape, or a `spvs-check` CLI `report.json`, and merges
it into your current audit data — controls not mentioned in the file are
left alone. Every field is validated on the way in; anything unrecognized
falls back to a safe default rather than being stored. If you already have
audit data saved, importing an explorer export first shows a preview of
which controls would actually change status before anything is applied.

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
cd community-tools/spvs-webapp-control-explorer
python3 src/generate_data_js.py
```

This reads `../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv` (relative to
`src/`) and rewrites `src/data.js` from scratch.

## Disclaimer

Community-maintained, unofficial, and not an OWASP-endorsed certification.
A completed audit here is evidence toward a self-assessment, not a
guarantee of compliance.
