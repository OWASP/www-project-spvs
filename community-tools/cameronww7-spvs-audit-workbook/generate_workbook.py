"""Generate SPVS_2.0_Audit_Workbook.xlsx from the live SPVS 2.0 requirements CSV.

Re-run this after the source CSV changes and commit the regenerated .xlsx.
Never hand-edit the Controls sheet's structure (columns A-G, the static
data) -- only the audit columns (H-L) are meant for a human auditor to fill
in, and this script always rebuilds the whole file from scratch.
"""

from __future__ import annotations

import csv
from pathlib import Path

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

SOURCE_CSV = Path(__file__).parent / "../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv"
OUTPUT_XLSX = Path(__file__).parent / "SPVS_2.0_Audit_Workbook.xlsx"

STAGES_ORDERED = ["Plan", "Develop", "Integrate (CI*)", "Release (CD*)", "Operate"]
STATUS_VALUES = ["Not Started", "In Progress", "Implemented", "Not Applicable", "N/A - Compensating Control"]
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


def _build_instructions_sheet(wb: Workbook, total: int) -> None:
    ws = wb.active
    ws.title = "Instructions"
    ws.column_dimensions["A"].width = 100

    lines = [
        "SPVS 2.0 Audit Workbook",
        "",
        "This is a community-maintained, unofficial tool for self-assessing a pipeline "
        "against OWASP SPVS 2.0. It is not an OWASP-endorsed certification -- a filled-in "
        f"workbook is evidence toward a self-assessment, not a guarantee of compliance.",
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
    for i, line in enumerate(lines, start=1):
        cell = ws.cell(row=i, column=1, value=line)
        if i == 1:
            cell.font = Font(bold=True, size=14)
        cell.alignment = Alignment(wrap_text=True, vertical="top")


def _build_controls_sheet(wb: Workbook, controls: list[dict]) -> None:
    ws = wb.create_sheet("Controls")
    ws.append(CONTROLS_HEADERS)
    for cell in ws[1]:
        cell.font = Font(bold=True)

    for c in controls:
        ws.append(
            [
                c["stage"], c["sub_category"], c["req_id"], c["req_name"], c["req_description"],
                c["level"], c["tags"], "", "", "", "", "",
            ]
        )

    last_row = ws.max_row
    for idx, width in enumerate(COLUMN_WIDTHS, start=1):
        ws.column_dimensions[chr(64 + idx)].width = width

    wrap = Alignment(wrap_text=True, vertical="top")
    for row in ws.iter_rows(min_row=2, max_row=last_row, min_col=5, max_col=5):
        for cell in row:
            cell.alignment = wrap
    for row in ws.iter_rows(min_row=2, max_row=last_row, min_col=11, max_col=11):
        for cell in row:
            cell.alignment = wrap

    status_range = f"H2:H{last_row}"
    dv = DataValidation(
        type="list",
        formula1=f'"{",".join(STATUS_VALUES)}"',
        allow_blank=True,
        showDropDown=False,
    )
    dv.error = "Choose a value from the dropdown list."
    dv.errorTitle = "Invalid Status"
    ws.add_data_validation(dv)
    dv.add(status_range)

    for value, (bg, fg) in STATUS_COLORS.items():
        rule = CellIsRule(
            operator="equal",
            formula=[f'"{value}"'],
            fill=PatternFill(start_color=bg, end_color=bg, fill_type="solid"),
            font=Font(color=fg),
        )
        ws.conditional_formatting.add(status_range, rule)

    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:L{last_row}"


def _build_dashboard_sheet(wb: Workbook, total: int) -> None:
    ws = wb.create_sheet("Dashboard")
    ws.column_dimensions["A"].width = 28
    for col in "BCD":
        ws.column_dimensions[col].width = 16

    ws["A1"] = "SPVS 2.0 Audit Dashboard"
    ws["A1"].font = Font(bold=True, size=14)

    row = 3
    ws.cell(row=row, column=1, value="By Status").font = Font(bold=True)
    row += 1
    ws.cell(row=row, column=1, value="Status")
    ws.cell(row=row, column=2, value="Count")
    ws.cell(row=row, column=3, value="% of Total")
    for cell in ws[row]:
        cell.font = Font(bold=True)
    status_start_row = row + 1
    for i, status in enumerate(STATUS_VALUES):
        r = status_start_row + i
        ws.cell(row=r, column=1, value=status)
        ws.cell(row=r, column=2, value=f'=COUNTIF(Controls!$H$2:$H${total + 1},"{status}")')
        pct_cell = ws.cell(row=r, column=3, value=f"=B{r}/{total}")
        pct_cell.number_format = "0.0%"
    total_row = status_start_row + len(STATUS_VALUES)
    ws.cell(row=total_row, column=1, value="Total").font = Font(bold=True)
    ws.cell(row=total_row, column=2, value=f"=SUM(B{status_start_row}:B{total_row - 1})")

    row = total_row + 3
    ws.cell(row=row, column=1, value="By Stage").font = Font(bold=True)
    row += 1
    ws.cell(row=row, column=1, value="Stage")
    ws.cell(row=row, column=2, value="Total")
    ws.cell(row=row, column=3, value="Implemented")
    ws.cell(row=row, column=4, value="% Implemented")
    for cell in ws[row]:
        cell.font = Font(bold=True)
    stage_start_row = row + 1
    for i, stage in enumerate(STAGES_ORDERED):
        r = stage_start_row + i
        ws.cell(row=r, column=1, value=stage)
        ws.cell(row=r, column=2, value=f'=COUNTIFS(Controls!$A$2:$A${total + 1},"{stage}")')
        ws.cell(
            row=r, column=3,
            value=f'=COUNTIFS(Controls!$A$2:$A${total + 1},"{stage}",Controls!$H$2:$H${total + 1},"Implemented")',
        )
        pct_cell = ws.cell(row=r, column=4, value=f"=C{r}/B{r}")
        pct_cell.number_format = "0.0%"

    row = stage_start_row + len(STAGES_ORDERED) + 2
    ws.cell(row=row, column=1, value="By Maturity Level").font = Font(bold=True)
    row += 1
    ws.cell(row=row, column=1, value="Level")
    ws.cell(row=row, column=2, value="Total")
    ws.cell(row=row, column=3, value="Implemented")
    ws.cell(row=row, column=4, value="% Implemented")
    for cell in ws[row]:
        cell.font = Font(bold=True)
    level_start_row = row + 1
    for i, level in enumerate([1, 2, 3]):
        r = level_start_row + i
        ws.cell(row=r, column=1, value=level)
        ws.cell(row=r, column=2, value=f"=COUNTIFS(Controls!$F$2:$F${total + 1},{level})")
        ws.cell(
            row=r, column=3,
            value=f'=COUNTIFS(Controls!$F$2:$F${total + 1},{level},Controls!$H$2:$H${total + 1},"Implemented")',
        )
        pct_cell = ws.cell(row=r, column=4, value=f"=C{r}/B{r}")
        pct_cell.number_format = "0.0%"


def main() -> None:
    controls = _load_controls()
    total = len(controls)

    wb = Workbook()
    _build_instructions_sheet(wb, total)
    _build_controls_sheet(wb, controls)
    _build_dashboard_sheet(wb, total)

    wb.save(OUTPUT_XLSX)
    print(f"Wrote {OUTPUT_XLSX} with {total} controls")


if __name__ == "__main__":
    main()
