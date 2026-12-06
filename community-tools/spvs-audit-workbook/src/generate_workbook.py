"""Generate ../SPVS_2.0_Audit_Workbook.xlsx from the live SPVS 2.0 requirements CSV.

Re-run this after the source CSV changes and commit the regenerated .xlsx,
from the tool root (not from inside src/):

    python3 src/generate_workbook.py

Never hand-edit the Controls sheet's structure (columns A-G, the static
data) -- only the audit columns (H-L) are meant for a human auditor to fill
in, and this script always rebuilds the whole file from scratch.

Built with XlsxWriter rather than openpyxl: this workbook is always
generated from scratch (never read back in and modified), so XlsxWriter's
write-only model is a perfect fit, and unlike openpyxl (no release since
mid-2024) it's actively maintained. See ../../DEVELOPMENT.md for the
dependency policy this follows.

XlsxWriter cannot evaluate the formulas it writes (it only emits the
formula text) -- real spreadsheet apps recalculate them the moment the file
is opened, which is why every formula below also gets an explicit fallback
`value=0`: a literal 0 for every count/percentage is accurate for a freshly
generated workbook (nothing has been audited yet), and keeps the file
sane for any very old or non-recalculating viewer.
"""

from __future__ import annotations

import csv
from pathlib import Path

import xlsxwriter

# This script lives in src/, one directory deeper than the tool root, hence the extra ../.
SOURCE_CSV = Path(__file__).parent / "../../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv"
# The .xlsx is this tool's entry point -- it belongs at the tool root (where
# someone double-clicks it), not inside src/ alongside the script that builds it.
OUTPUT_XLSX = Path(__file__).parent / "../SPVS_2.0_Audit_Workbook.xlsx"

STAGES_ORDERED = ["Plan", "Develop", "Integrate (CI*)", "Release (CD*)", "Operate"]
STATUS_VALUES = ["Not Started", "In Progress", "Implemented", "Not Applicable", "N/A - Compensating Control"]
# Background/foreground hex pair per status, used for the Controls sheet's
# conditional-formatting rules so Status is color-coded at a glance.
STATUS_COLORS = {
    "Not Started": ("D9D9D9", "444444"),
    "In Progress": ("FFE8B3", "7A5200"),
    "Implemented": ("C6EFCE", "006100"),
    "Not Applicable": ("D9E1F2", "1F4E78"),
    "N/A - Compensating Control": ("E2D9F3", "4B2E83"),
}

CONTROLS_HEADERS = [
    "Stage", "Sub-Category", "Req ID", "Requirement Name", "Description",
    "Maturity Level", "Tags", "Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed",
]
COLUMN_WIDTHS = [14, 32, 10, 30, 55, 12, 25, 18, 18, 25, 40, 14]


def _load_controls() -> list[dict]:
    """Read the SPVS 2.0 CSV and collapse its three level columns into one.

    The source CSV marks a control's maturity level with an "X" in one of
    three separate columns (level 1/2/3, never more than one). A single
    derived `level` field (1, 2, or 3) is far more useful here than three
    mostly-empty columns -- it's what lets the Dashboard sheet's
    "by Maturity Level" formulas and the Controls sheet's own AutoFilter
    work on a plain integer instead of three booleans.
    """
    with SOURCE_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    controls = []
    for row in rows:
        if row.get("level 1", "").strip().upper() == "X":
            level = 1
        elif row.get("level 2", "").strip().upper() == "X":
            level = 2
        elif row.get("level 3", "").strip().upper() == "X":
            level = 3
        else:
            raise ValueError(f"Row {row.get('req_id')} has no level marked")

        controls.append(
            {
                "stage": row["category_name"],
                "sub_category": row["sub-category_name"],
                "req_id": row["req_id"],
                "req_name": row["req_name"],
                "req_description": row["req_description"],
                "level": level,
                "tags": row["tags"],
            }
        )
    return controls


def _build_instructions_sheet(workbook: xlsxwriter.Workbook, total: int) -> None:
    """First sheet: plain-text onboarding, no formulas or external data."""
    ws = workbook.add_worksheet("Instructions")
    ws.set_column(0, 0, 100)

    title_fmt = workbook.add_format({"bold": True, "font_size": 14})
    wrap_fmt = workbook.add_format({"text_wrap": True, "valign": "top"})

    lines = [
        "SPVS 2.0 Audit Workbook",
        "",
        "This is a community-maintained, unofficial tool for self-assessing a pipeline "
        "against OWASP SPVS 2.0. It is not an OWASP-endorsed certification -- a filled-in "
        "workbook is evidence toward a self-assessment, not a guarantee of compliance.",
        "",
        f"The Controls sheet lists all {total} SPVS 2.0 controls, one row per control, "
        "across all three maturity levels.",
        "",
        "Static columns (A-G) are generated from the official SPVS 2.0 requirements CSV. "
        "Do not hand-edit these -- if the standard changes, regenerate this file with "
        "generate_workbook.py rather than editing rows here.",
        "",
        "Audit columns (H-L) are yours to fill in:",
        "  Status   - pick from the dropdown: " + ", ".join(STATUS_VALUES),
        "  Owner    - who is responsible for this control",
        "  Evidence / Link - a doc link, ticket, or other evidence reference",
        "  Notes    - anything else worth recording",
        "  Last Reviewed - update this yourself whenever you change Status; it is not "
        "auto-stamped (this is a static spreadsheet, not an app).",
        "",
        "The Status cell is color-coded automatically based on its value.",
        "",
        "Use Excel's AutoFilter on the Controls sheet header row to filter by any column "
        "-- Stage, Maturity Level, Tags, and Status are all filterable this way.",
        "",
        "The Dashboard sheet shows live counts by Status, Stage, and Maturity Level using "
        "formulas, so it updates automatically as you fill in Status on the Controls sheet.",
    ]
    for i, line in enumerate(lines):
        ws.write_string(i, 0, line, title_fmt if i == 0 else wrap_fmt)


def _build_controls_sheet(workbook: xlsxwriter.Workbook, controls: list[dict]) -> None:
    """Main sheet: one row per control, static columns A-G + audit columns H-L."""
    ws = workbook.add_worksheet("Controls")

    header_fmt = workbook.add_format({"bold": True})
    wrap_fmt = workbook.add_format({"text_wrap": True, "valign": "top"})

    ws.write_row(0, 0, CONTROLS_HEADERS, header_fmt)

    for r, c in enumerate(controls, start=1):  # row 0 is the header
        ws.write_string(r, 0, c["stage"])
        ws.write_string(r, 1, c["sub_category"])
        ws.write_string(r, 2, c["req_id"])
        ws.write_string(r, 3, c["req_name"])
        ws.write_string(r, 4, c["req_description"], wrap_fmt)
        ws.write_number(r, 5, c["level"])
        ws.write_string(r, 6, c["tags"])
        # Columns H-L (indices 7-11) are the audit columns: left blank for
        # the auditor to fill in. Column K (Notes, index 10) gets the same
        # wrap format as Description since it's also free-form long text.
        ws.write_blank(r, 10, None, wrap_fmt)

    last_row = len(controls)  # 0-indexed row of the last data row

    for idx, width in enumerate(COLUMN_WIDTHS):
        ws.set_column(idx, idx, width)

    # Status (column H, index 7) gets a dropdown -- Excel's native "ignore
    # blank" behavior (the default) is exactly the allow-blank-until-audited
    # state we want, so nothing extra is needed for that.
    ws.data_validation(
        1, 7, last_row, 7,
        {
            "validate": "list",
            "source": STATUS_VALUES,
            "error_title": "Invalid Status",
            "error_message": "Choose a value from the dropdown list.",
        },
    )

    # One conditional-formatting rule per status value, so the Status cell
    # itself is color-coded -- not the whole row, to keep the long
    # Description/Notes text readable.
    for value, (bg, fg) in STATUS_COLORS.items():
        status_fmt = workbook.add_format({"bg_color": f"#{bg}", "font_color": f"#{fg}"})
        ws.conditional_format(
            1, 7, last_row, 7,
            {"type": "cell", "criteria": "equal to", "value": f'"{value}"', "format": status_fmt},
        )

    ws.freeze_panes(1, 0)  # keep the header row visible while scrolling
    ws.autofilter(0, 0, last_row, len(CONTROLS_HEADERS) - 1)  # every column gets Excel's filter dropdown


def _build_dashboard_sheet(workbook: xlsxwriter.Workbook, total: int) -> None:
    """Live COUNTIF/COUNTIFS rollups. These are real formulas, not values
    computed by this script -- XlsxWriter can't evaluate them, so they
    recalculate the moment the workbook is opened in Excel/LibreOffice/
    Google Sheets, and stay live as the auditor fills in Status.
    """
    ws = workbook.add_worksheet("Dashboard")
    ws.set_column(0, 0, 28)
    ws.set_column(1, 3, 16)

    title_fmt = workbook.add_format({"bold": True, "font_size": 14})
    bold_fmt = workbook.add_format({"bold": True})
    pct_fmt = workbook.add_format({"num_format": "0.0%"})

    ws.write_string(0, 0, "SPVS 2.0 Audit Dashboard", title_fmt)

    # --- By Status ---
    row = 2  # 0-indexed; this is Excel row 3
    ws.write_string(row, 0, "By Status", bold_fmt)
    row += 1
    ws.write_row(row, 0, ["Status", "Count", "% of Total"], bold_fmt)
    status_start_row = row + 1
    for i, status in enumerate(STATUS_VALUES):
        r = status_start_row + i
        excel_row = r + 1  # 1-indexed row number, for A1-style formula refs
        ws.write_string(r, 0, status)
        ws.write_formula(r, 1, f'=COUNTIF(Controls!$H$2:$H${total + 1},"{status}")', None, 0)
        ws.write_formula(r, 2, f"=B{excel_row}/{total}", pct_fmt, 0)
    total_row = status_start_row + len(STATUS_VALUES)
    total_excel_row = total_row + 1
    status_start_excel_row = status_start_row + 1
    ws.write_string(total_row, 0, "Total", bold_fmt)
    ws.write_formula(
        total_row, 1,
        f"=SUM(B{status_start_excel_row}:B{total_excel_row - 1})",
        None, 0,
    )

    # --- By Stage ---
    row = total_row + 3
    ws.write_string(row, 0, "By Stage", bold_fmt)
    row += 1
    ws.write_row(row, 0, ["Stage", "Total", "Implemented", "% Implemented"], bold_fmt)
    stage_start_row = row + 1
    for i, stage in enumerate(STAGES_ORDERED):
        r = stage_start_row + i
        excel_row = r + 1
        ws.write_string(r, 0, stage)
        ws.write_formula(r, 1, f'=COUNTIFS(Controls!$A$2:$A${total + 1},"{stage}")', None, 0)
        ws.write_formula(
            r, 2,
            f'=COUNTIFS(Controls!$A$2:$A${total + 1},"{stage}",Controls!$H$2:$H${total + 1},"Implemented")',
            None, 0,
        )
        ws.write_formula(r, 3, f"=C{excel_row}/B{excel_row}", pct_fmt, 0)

    # --- By Maturity Level ---
    row = stage_start_row + len(STAGES_ORDERED) + 2
    ws.write_string(row, 0, "By Maturity Level", bold_fmt)
    row += 1
    ws.write_row(row, 0, ["Level", "Total", "Implemented", "% Implemented"], bold_fmt)
    level_start_row = row + 1
    for i, level in enumerate([1, 2, 3]):
        r = level_start_row + i
        excel_row = r + 1
        ws.write_number(r, 0, level)
        ws.write_formula(r, 1, f"=COUNTIFS(Controls!$F$2:$F${total + 1},{level})", None, 0)
        ws.write_formula(
            r, 2,
            f'=COUNTIFS(Controls!$F$2:$F${total + 1},{level},Controls!$H$2:$H${total + 1},"Implemented")',
            None, 0,
        )
        ws.write_formula(r, 3, f"=C{excel_row}/B{excel_row}", pct_fmt, 0)


def main() -> None:
    controls = _load_controls()
    total = len(controls)

    workbook = xlsxwriter.Workbook(str(OUTPUT_XLSX))
    _build_instructions_sheet(workbook, total)
    _build_controls_sheet(workbook, controls)
    _build_dashboard_sheet(workbook, total)
    workbook.close()  # XlsxWriter only writes the file on close()

    print(f"Wrote {OUTPUT_XLSX} with {total} controls")


if __name__ == "__main__":
    main()
