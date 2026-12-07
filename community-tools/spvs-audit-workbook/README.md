# spvs-audit-workbook

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp)
**Controls covered:** all 291 SPVS 2.0 controls, Levels 1-3
**Shape:** Excel workbook (`.xlsx`) + generator script

An audit-tracking spreadsheet for someone applying or auditing OWASP SPVS
2.0 end-to-end, rather than running automation. Open
`SPVS_2.0_Audit_Workbook.xlsx` and start filling in Status/Owner/Evidence/
Notes per control — no setup required.

![Dashboard](../assets/screenshots/audit-workbook-dashboard.png)

## Quick start

Open `SPVS_2.0_Audit_Workbook.xlsx` in Excel, LibreOffice Calc, or Google
Sheets (upload/import). Start with the **Instructions** sheet.

## How you'd actually use this

The workbook is a tracker, not a questionnaire — it's built for an audit
that takes weeks and gets revisited, not one sitting.

**1. Decide your scope before you start.** 291 controls is not a to-do
list. Filter column F (Maturity Level) to `1` and work those 85 first;
Level 2 and 3 assume Level 1 is in place. If you only care about one part
of the pipeline, filter column A (Stage) too.

**2. Work one stage at a time, not top to bottom.** Filtering to a single
stage means you're asking one team one coherent set of questions —
`Plan` controls are largely policy owners, `Integrate (CI*)` is whoever
runs the build. Jumping between them wastes everyone's time.

**3. Set Status from the dropdown in column H.** The cell colors itself.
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

**5. Watch the Dashboard.** It recalculates from the Controls sheet every
time you open the file. The KPI band answers "how far along are we", the
three tables answer "where are the gaps", and the charts make the shape of
the gap obvious at a glance.

**6. Save a dated copy before each review round.** This is a static
spreadsheet with no history. Comparing two Dashboards is how you show
progress over a quarter.

### If you also use the other tools here

The [`spvs-level1-checker`](../spvs-level1-checker/) CLI automates 26 of
the 85 Level 1 controls against a live GitHub repo. Running it first means
you arrive at this workbook already knowing a quarter of the Level 1
answers, with evidence strings you can paste into column J. The
[`spvs-control-explorer`](../spvs-control-explorer/) covers the same
ground as this workbook in a browser, with search and tagging; pick the
one that matches how your team already works rather than running both.

## Sheets

- **Instructions** — what the workbook is, what each column means, and the
  disclaimer below.
- **Controls** — one row per control (291 rows), as a sortable, filterable
  Excel table. Columns A-G (Stage, Sub-Category, Req ID, Requirement Name,
  Description, Maturity Level, Tags) are generated from the official SPVS
  2.0 CSV and are locked. Columns H-L (Status, Owner, Evidence / Link,
  Notes, Last Reviewed) are yours to fill in. Status is a dropdown and
  color-codes itself; Last Reviewed accepts a date.
- **Dashboard** — a KPI band plus live `COUNTIF`/`COUNTIFS` rollups by
  Status, Stage and Maturity Level, with a doughnut and two bar charts
  reading from the same cells. All of it recalculates as you fill in
  Status.

![Controls sheet](../assets/screenshots/audit-workbook-controls.png)

`Last Reviewed` is not auto-stamped — this is a static spreadsheet, not an
app, so update that column by hand when you change a control's Status.

### A note on the locked columns

The Controls sheet is protected without a password so a stray paste can't
overwrite the generated columns. That is a guard rail against accidents,
**not a security control** — Excel removes sheet protection in two clicks,
and it is not meant to stop anyone who wants to edit the file.

## Files

```
SPVS_2.0_Audit_Workbook.xlsx   # the deliverable -- open this directly
src/
  generate_workbook.py
  requirements.txt
README.md
```

## Maintenance

If the SPVS 2.0 requirements CSV changes, regenerate this workbook rather
than hand-editing it — hand edits to the Controls sheet structure will be
lost on the next regeneration:

```bash
cd community-tools/spvs-audit-workbook
pip install -r src/requirements.txt
python3 src/generate_workbook.py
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
