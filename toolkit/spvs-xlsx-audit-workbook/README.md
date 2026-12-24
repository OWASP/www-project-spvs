# spvs-xlsx-audit-workbook

**Shape:** Excel workbook (`.xlsx`) + generator script
**Controls covered:** all 291 SPVS 2.0 controls, Levels 1-3, every CSV field
**Part of:** the [SPVS community tools](../) set

An audit-tracking spreadsheet for someone applying or auditing OWASP SPVS
2.0 end-to-end, rather than running automation. Open
`SPVS_2.0_Audit_Workbook.xlsx` and start filling in Status/Owner/Evidence/
Notes per control — no setup required.

![Dashboard](screenshots/dashboard.png)

## Quick start

Open `SPVS_2.0_Audit_Workbook.xlsx` in Excel, LibreOffice Calc, or Google
Sheets (upload/import). Start with the **Instructions** sheet.

## How you'd actually use this

The workbook is a tracker, not a questionnaire — it's built for an audit
that takes weeks and gets revisited, not one sitting.

**1. Decide your scope before you start.** 291 controls is not a to-do
list. Filter column F (Maturity Level) to `1` and work those 85 first;
Level 2 and 3 assume Level 1 is in place. If you only care about one part
of the pipeline, filter column D (Stage) too.

**2. Work one stage at a time, not top to bottom.** Filtering to a single
stage means you're asking one team one coherent set of questions —
`Plan` controls are largely policy owners, `Integrate (CI*)` is whoever
runs the build. Jumping between them wastes everyone's time.

**3. Set Status from the dropdown in column O.** The cell colors itself.
Two of the five values are worth using deliberately:

- **Not Applicable** — the control genuinely cannot apply (an IaC control
  in a repo with no infrastructure code).
- **N/A - Compensating Control** — you meet the intent a different way.
  Say how in Notes. This is the distinction an assessor will ask about,
  and the one people most often collapse into a vague "N/A".

**4. Fill in Owner and Evidence as you go, not afterwards.** Evidence is
what makes this an audit rather than a checklist. A link, a ticket, a
document path — one line is enough, but "yes we do that" is not evidence
and you will not remember the details in three months.

**4b. If you already report against NIST or the OWASP CI/CD Top 10,**
filter columns H-J. The crosswalks come straight from the requirements
CSV, so you can work the SPVS controls that map to a framework obligation
you already have, instead of treating this as a separate exercise.
Coverage is uneven because the published mappings are: NIST 800-53 covers
all 291 controls, NIST SSDF 220, OWASP CI/CD Top 10 210.

**5. Watch the Dashboard.** It recalculates from the Controls sheet every
time you open the file. The KPI band answers "how far along are we", the
three tables answer "where are the gaps", and the charts make the shape of
the gap obvious at a glance.

**6. Save a dated copy before each review round.** This is a static
spreadsheet with no history. Comparing two Dashboards is how you show
progress over a quarter.

### If you also use the other tools here

The [`spvs-cli-level1-checker`](../spvs-cli-level1-checker/) automates 26 of
the 85 Level 1 controls against a live GitHub repo. Running it first means
you arrive at this workbook already knowing a quarter of the Level 1
answers, with evidence strings you can paste into column Q. The
[`spvs-webapp-control-explorer`](../spvs-webapp-control-explorer/) covers the same
ground as this workbook in a browser, with search and tagging; pick the
one that matches how your team already works rather than running both.

## Sheets

- **Instructions** — what the workbook is, what each column means, and the
  disclaimer below.
- **Controls** — one row per control (291 rows), as a sortable, filterable
  Excel table carrying **every field in the official requirements CSV**:

  | Columns | | |
  |---|---|---|
  | A-C | Req ID, Requirement Name, **Requirement** | the control text itself |
  | D-G | Stage, Sub-Category, Maturity Level, Tags | classification |
  | H-J | NIST 800-53, NIST SSDF, OWASP CI/CD Top 10 | compliance crosswalks |
  | K-N | Category ID, Sub-Category ID, Source Version, Source Req ID | provenance, **hidden by default** |
  | O-S | Status, Owner, Evidence / Link, Notes, Last Reviewed | **yours to fill in** |

  A-N are generated from the CSV. Status is a dropdown that color-codes
  itself; Last Reviewed accepts a date. K-N ship hidden because fourteen
  static columns before the first editable one makes the sheet unusable
  — unhide them in Excel when you need them.
- **Dashboard** — a KPI band plus live `COUNTIF`/`COUNTIFS` rollups by
  Status, Stage and Maturity Level, with a doughnut and two bar charts
  reading from the same cells. All of it recalculates as you fill in
  Status.

![Controls sheet](screenshots/controls.png)

The same rows, scrolled right to the crosswalks and the audit columns:

![Audit columns](screenshots/audit.png)

`Last Reviewed` is not auto-stamped — this is a static spreadsheet, not an
app, so update that column by hand when you change a control's Status.

### A note on the generated columns

A-N aren't sheet-protected. An earlier version locked them as a guard rail
against stray pastes, but Excel cannot sort a range containing locked
cells while a sheet is protected — even with "Sort" explicitly allowed —
which silently broke the sortable table this README promises. Treat A-N
as generated rather than enforced: hand-edits to them are lost the next
time someone runs `generate_workbook.py`.

## Files

```
SPVS_2.0_Audit_Workbook.xlsx   # the deliverable -- open this directly
src/
  generate_workbook.py
  requirements.txt
tests/
  test_generate_workbook.py
README.md
```

## Maintenance

If the SPVS 2.0 requirements CSV changes, regenerate this workbook rather
than hand-editing it — hand edits to the Controls sheet structure will be
lost on the next regeneration:

```bash
cd toolkit/spvs-xlsx-audit-workbook
pip install -r src/requirements.txt
python3 src/generate_workbook.py
```

### Tests

Smoke tests cover the generator's output shape and, specifically, that
the Controls sheet never carries a live formula -- the invariant the
spreadsheet-formula-injection mitigation depends on. Run them after any
change to `generate_workbook.py`:

```bash
python3 -m unittest discover -s tests
```

This reads `../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv` (relative to
`src/`) and overwrites `SPVS_2.0_Audit_Workbook.xlsx` from scratch — any
in-progress audit data in an already-distributed copy of the workbook is
unaffected (regenerating produces a fresh blank-audit-columns file; it
doesn't touch anyone's filled-in copy).

### Regenerating the screenshots

`--demo` writes a throwaway copy pre-filled with a plausible audit so the
Dashboard's charts have real numbers in them. It is gitignored and must
not be committed — the distributed workbook ships with blank audit
columns.

```bash
python3 src/generate_workbook.py --demo
# XlsxWriter writes formulas without evaluating them, so the charts read as
# empty until something recalculates the file. Forcing that in LibreOffice
# needs a profile with OOXMLRecalcMode=0; see the generator's docstring.
```

## Disclaimer

Community-maintained, unofficial, and not an OWASP-endorsed certification.
A filled-in workbook is evidence toward a self-assessment, not a guarantee
of compliance.
