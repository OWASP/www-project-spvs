# spvs-xlsx-audit-workbook

**Shape:** Excel workbook (`.xlsx`, light and dark) + generator script
**Controls covered:** all 291 SPVS 2.0 controls, Levels 1-3, every CSV field
**Part of:** the [SPVS community tools](../) set

An audit-tracking workbook for someone applying or auditing OWASP SPVS 2.0
end-to-end, rather than running automation. Open
`SPVS_2.0_Audit_Workbook_Light.xlsx`, fill in Status/Owner/Evidence/Notes per
control, and every other tab recalculates around you — no setup required.
There is a dark-themed copy too; see [Themes](#themes).

![Start Here](screenshots/start-here.png)

## Quick start

Open `SPVS_2.0_Audit_Workbook_Light.xlsx` in Excel, LibreOffice Calc, or
Google Sheets (upload/import). The **Start Here** tab tells you what to do
next; everything you type goes in the coloured input boxes.

## How you'd actually use this

The workbook is a tracker, not a questionnaire — it's built for an audit
that takes weeks and gets revisited, not one sitting.

**1. Decide your scope before you start.** 291 controls is not a to-do
list. Work Level 1 first; Level 2 and 3 assume Level 1 is in place. The
**Maturity Map** shows how far off each level you are and what to take next.

**2. Work one stage at a time, not top to bottom.** Filtering the
**Controls** tab to a single stage means you're asking one team one coherent
set of questions — `Plan` controls are largely policy owners,
`Integrate (CI*)` is whoever runs the build. Jumping between them wastes
everyone's time.

**3. Set Status from the dropdown.** The cell colours itself. Two of the
five values are worth using deliberately:

- **Not Applicable** — the control genuinely cannot apply (an IaC control
  in a repo with no infrastructure code).
- **N/A - Compensating Control** — you meet the intent a different way.
  Say how in Notes. This is the distinction an assessor will ask about,
  and the one people most often collapse into a vague "N/A".

**4. Fill in Owner and Evidence as you go, not afterwards.** Evidence is
what makes this an audit rather than a checklist. A link, a ticket, a
document path — one line is enough, but "yes we do that" is not evidence
and you will not remember the details in three months. The Dashboard's
"Can you prove it?" panel counts how many of your aligned controls actually
have an owner, evidence and a recent review.

**5. Use Gaps to drive the next round.** It is the Controls tab filtered to
what is still open or still missing proof, which is the list you actually
work from.

**6. Save a dated copy before each review round.** This is a static
spreadsheet with no history. Record each round on **Audit Info** and compare.

### If you also use the other tools here

`spvs-cli-level1-checker` automates 26 of the 85 Level 1 controls against a
live GitHub repo. Running it first means you arrive at this workbook already
knowing a quarter of the Level 1 answers, with evidence strings you can
paste in. `spvs-webapp-control-explorer` covers the same ground as this
workbook in a browser, with search and tagging; pick the one that matches how
your team already works rather than running both. `spvs-webapp-visualizer`
imports a filled-in copy of this workbook and draws your position. All land
in `toolkit/` in their own pull requests.

## Tabs

| Tab | What it is for |
|---|---|
| **Start Here** | What to do, where you stand per stage, and what every other tab is |
| **Maturity Map** | How far off each level you are, and what to take next |
| **Dashboard** | The numbers: by status, by stage, by level, and whether you can prove it |
| **Control Lookup** | Every control as one dot, by stage and level; click one to inspect it |
| **Gaps** | The working list — still open, or missing proof |
| **Controls** | One row per control (291), sortable and filterable. **This is where you type** |
| **Audit Info** | Who audited what, when, and the history across rounds |
| **Legend** | What every value means: levels, stages, statuses, ID format |
| **Resources** | Links to SPVS itself and to each framework mapped here |

### Controls, the tab you fill in

| Columns | | |
|---|---|---|
| A-C | Req ID, Requirement Name, **Requirement** | the control text itself |
| D-F | Stage, Sub-Category, Maturity Level | classification |
| G-J | Tags, NIST 800-53, NIST SSDF, OWASP CI/CD Top 10 | tags and compliance crosswalks |
| K-N | Category ID, Sub-Category ID, Source Version, Source Req ID | provenance, **hidden by default** |
| O-S | Status, Owner, Evidence / Link, Notes, Last Reviewed | **yours to fill in** |

A-N are generated from the requirements CSV. Status is a dropdown that
colour-codes itself; Last Reviewed accepts a date. Columns ship hidden where
fourteen static columns before the first editable one would make the sheet
unusable — unhide them when you need them.

![Controls sheet](screenshots/controls.png)

If you already report against NIST or the OWASP CI/CD Top 10, filter columns
H-J. The crosswalks come straight from the requirements CSV, so you can work
the SPVS controls that map to an obligation you already have. Coverage is
uneven because the published mappings are: NIST 800-53 covers all 291
controls, NIST SSDF 220, OWASP CI/CD Top 10 210.

`Last Reviewed` is not auto-stamped — this is a static spreadsheet, not an
app, so update it by hand when you change a control's Status.

**The generated columns are not protected.** Excel cannot sort a range
containing locked cells on a protected sheet, even with "Sort" allowed, so
protecting them would silently break the sortable table this tab promises.
Treat A-N as generated: hand-edits to them are lost the next time someone
runs `generate_workbook.py`.

### The rest of the workbook

![Maturity Map](screenshots/maturity-map.png)

![Dashboard](screenshots/dashboard.png)

![Control Lookup](screenshots/control-lookup.png)

![Gaps](screenshots/gaps.png)

![Audit Info](screenshots/audit-info.png)

![Legend](screenshots/legend.png)

![Resources](screenshots/resources.png)

## Themes

The same workbook ships twice. `_Light` is the canonical one — open that if
you have no preference. `_Dark` is the same workbook in the SPVS Visualizer's
dark palette, so a status is the same colour here as in the browser tools.
The two are identical in structure, content and behaviour; the only text that
differs is the onboarding prose naming the input boxes by colour.

![Start Here, dark](screenshots/start-here-dark.png)

![Maturity Map, dark](screenshots/maturity-map-dark.png)

![Dashboard, dark](screenshots/dashboard-dark.png)

![Control Lookup, dark](screenshots/control-lookup-dark.png)

![Gaps, dark](screenshots/gaps-dark.png)

![Controls sheet, dark](screenshots/controls-dark.png)

![Audit Info, dark](screenshots/audit-info-dark.png)

![Legend, dark](screenshots/legend-dark.png)

![Resources, dark](screenshots/resources-dark.png)

Two things to know before choosing it:

- **A dark `.xlsx` is dark cells, not a dark application.** Excel has no
  setting for a sheet's background colour, so the workbook colours its own
  cells; everything beyond them — the canvas below the last row, the ribbon,
  the formula bar — is painted by whatever theme Excel itself is running. It
  looks right alongside Excel's Dark Gray or Black theme, and like a dark
  panel on a white page otherwise.
- **Print the light one.** The dark workbook is a solid ink flood across
  every page.

If you only want one of them in your copy of the repo, delete the other —
nothing references them by name except the generator and its tests.

## Files

```
SPVS_2.0_Audit_Workbook_Light.xlsx   # the deliverable -- open this directly
SPVS_2.0_Audit_Workbook_Dark.xlsx    # same workbook, dark theme
src/
  generate_workbook.py
  make_screenshots.sh
  requirements.txt
tests/
  test_generate_workbook.py
screenshots/
README.md
```

## Maintenance

If the SPVS 2.0 requirements CSV changes, regenerate the workbooks rather
than hand-editing them — hand edits to the Controls tab's structure will be
lost on the next regeneration. One command writes both themes, and CI fails
if either committed file does not match what the generator produces:

```bash
cd toolkit/spvs-xlsx-audit-workbook
pip install -r src/requirements.txt
python3 src/generate_workbook.py
```

This reads `2.0/OWASP_SPVS_2.0_-en_Requirements.csv` from the repository root
and rewrites both workbooks from scratch. Anyone's in-progress audit is
unaffected — regenerating produces fresh blank-audit-column files, it does
not touch a filled-in copy.

The same CSV in always produces the same bytes out, which is what lets CI
rebuild the committed workbooks and compare them.

### Tests

The tests guard invariants rather than appearance, because the workbook gets
redesigned: that the Controls tab never carries a live formula (the
spreadsheet-injection mitigation), that it is never protected, that the sheet
name and headers other tools read are unchanged, and that the two themes are
the same workbook in different colours.

```bash
python3 -m unittest discover -s tests
```

### Regenerating the screenshots

The images above are renders of the workbook, so they go stale whenever the
generator changes anything visible. Unlike the workbooks themselves, **CI
cannot check them** — rendering needs LibreOffice, which is not a dependency
of this tool. Re-run this after any visible change and commit the result:

```bash
src/make_screenshots.sh      # needs soffice, pdftoppm, pdftotext and magick
```

It builds `--demo` copies (pre-filled with fabricated audit data so the
charts and counts have real numbers; gitignored, never committed), exports
each to PDF, and takes the first page of each sheet. Pages are matched to
sheets by their text rather than by page number, because Gaps, Controls,
Legend and Resources each run to several pages and those counts move as the
standard grows.

## Disclaimer

Community-maintained, unofficial, and not an OWASP-endorsed certification.
A filled-in workbook is evidence toward a self-assessment, not a guarantee
of compliance. The sample data in the screenshots is invented.
