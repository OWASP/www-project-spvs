# spvs-audit-workbook

**Author:** [Cameron-w-owasp](https://github.com/Cameron-w-owasp)
**Controls covered:** all 291 SPVS 2.0 controls, Levels 1-3
**Shape:** Excel workbook (`.xlsx`) + generator script

An audit-tracking spreadsheet for someone applying or auditing OWASP SPVS
2.0 end-to-end, rather than running automation. Open
`SPVS_2.0_Audit_Workbook.xlsx` and start filling in Status/Owner/Evidence/
Notes per control — no setup required.

## Quick start

Just open `SPVS_2.0_Audit_Workbook.xlsx` in Excel, LibreOffice Calc, or
Google Sheets (upload/import). Start with the **Instructions** sheet.

## Sheets

- **Instructions** — what the workbook is, what each column means, and
  the disclaimer below.
- **Controls** — one row per control (291 rows). Columns A-G (Stage,
  Sub-Category, Req ID, Requirement Name, Description, Maturity Level,
  Tags) are generated from the official SPVS 2.0 CSV — don't hand-edit
  these. Columns H-L (Status, Owner, Evidence / Link, Notes, Last
  Reviewed) are yours to fill in. `Status` is a dropdown and is
  color-coded automatically. Use Excel's AutoFilter on the header row to
  filter/sort by any column, including Tags, Stage, and Maturity Level.
- **Dashboard** — live `COUNTIF`/`COUNTIFS` formulas rolling up progress
  by Status, by Stage, and by Maturity Level. These recalculate
  automatically as you fill in Status on the Controls sheet.

`Last Reviewed` is not auto-stamped — this is a static spreadsheet, not an
app, so update that column by hand when you change a control's Status.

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

## Possible future enhancements

Not built in this version: charts on the Dashboard sheet, auto-stamping
`Last Reviewed` (would require VBA/macros, which this tool deliberately
avoids to keep the file a plain, macro-free `.xlsx`).

## Disclaimer

Community-maintained, unofficial, and not an OWASP-endorsed certification.
A filled-in workbook is evidence toward a self-assessment, not a guarantee
of compliance.
