"""Generate ../SPVS_2.0_Audit_Workbook.xlsx from the live SPVS 2.0 requirements CSV.

Re-run this after the source CSV changes and commit the regenerated .xlsx,
from the tool root (not from inside src/):

    python3 src/generate_workbook.py

Add --demo to write a throwaway copy pre-filled with a plausible audit in
progress. That exists so the Dashboard's charts can be screenshotted with
real numbers in them; the demo file is never committed.

Never hand-edit the Controls sheet's structure. The generated columns
(everything up to Status) come from the requirements CSV; only the audit
columns -- Status, Owner, Evidence / Link, Notes, Last Reviewed -- are
meant for a human, and this script always rebuilds the whole file from
scratch.

Column positions are derived from CONTROL_COLUMNS, never hardcoded.
Adding a field is a one-line change to that table; every width, format,
validation range and Dashboard formula follows from it. Before this, the
Dashboard named columns A, F and H as literals, so inserting a column
silently repointed every rollup at the wrong data.

Built with XlsxWriter rather than openpyxl: this workbook is always
generated from scratch (never read back in and modified), so XlsxWriter's
write-only model is a perfect fit, and unlike openpyxl (no release since
mid-2024) it's actively maintained. See ../../DEVELOPMENT.md for the
dependency policy this follows.

Two things worth knowing before editing:

**Formulas carry a cached 0.** XlsxWriter cannot evaluate the formulas it
writes (it only emits the formula text), so every formula below also gets
an explicit fallback `value=0`. A literal 0 is accurate for a freshly
generated workbook -- nothing has been audited yet -- and real spreadsheet
apps recalculate the moment the file is opened. The practical consequence
is that the Dashboard's charts read as empty until something opens and
recalculates the file, which is why --demo exists.

**Every cell is written with write_string or write_number, never the
generic write().** write() inspects the value and promotes anything
starting with `=`, `+`, `-` or `@` to a live formula. Control text comes
from a CSV, so using write() here would be a spreadsheet-injection vector:
a crafted req_description would execute as a formula in the auditor's
Excel. Keep the explicit typed writes.
"""

from __future__ import annotations

import argparse
import csv
from datetime import date
from pathlib import Path

import xlsxwriter

# This script lives in src/, one directory deeper than the tool root, hence the extra ../.
SOURCE_CSV = Path(__file__).parent / "../../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv"
# The .xlsx is this tool's entry point -- it belongs at the tool root (where
# someone double-clicks it), not inside src/ alongside the script that builds it.
OUTPUT_XLSX = Path(__file__).parent / "../SPVS_2.0_Audit_Workbook.xlsx"
DEMO_XLSX = Path(__file__).parent / "../SPVS_2.0_Audit_Workbook_demo.xlsx"

# Pinned rather than left to default to "now": XlsxWriter writes the creation
# time into docProps/core.xml, which would make two builds of identical
# content differ, and the committed .xlsx is reviewed by rebuilding it and
# comparing. Tracks the source CSV's last revision -- bump it when that
# file changes.
WORKBOOK_CREATED = date(2026, 11, 17)

STAGES_ORDERED = ["Plan", "Develop", "Integrate (CI*)", "Release (CD*)", "Operate"]
STATUS_VALUES = ["Not Started", "In Progress", "Implemented", "Not Applicable", "N/A - Compensating Control"]

# --- palette -------------------------------------------------------------
# One place to change the workbook's look. Deep navy headers with a cyan
# accent: readable when printed in greyscale, and distinct from Excel's own
# default blue so a generated sheet doesn't look like an untouched template.
INK = "#0F1D30"
INK_LIGHT = "#1C3252"
ACCENT = "#1E88A8"
PAPER = "#F4F7FA"
RULE = "#C9D4E0"
MUTED = "#5A6B7F"

# Background/foreground hex pair per status, used for the Controls sheet's
# conditional-formatting rules and as the chart slice colors so a status
# means the same color everywhere in the workbook.
STATUS_COLORS = {
    "Not Started": ("#D9D9D9", "#444444"),
    "In Progress": ("#FFE8B3", "#7A5200"),
    "Implemented": ("#C6EFCE", "#006100"),
    "Not Applicable": ("#D9E1F2", "#1F4E78"),
    "N/A - Compensating Control": ("#E2D9F3", "#4B2E83"),
}

# --- Controls sheet columns ----------------------------------------------
#
# Every field in the requirements CSV is carried through, so the workbook
# is a complete copy of the standard rather than a lossy summary. Each
# entry is (header, csv_column_or_None, width, hidden).
#
# `csv_column=None` marks a column this script computes (Maturity Level)
# or leaves for the auditor (Status through Last Reviewed).
#
# The bookkeeping columns -- the category/sub-category ids and the
# provenance fields -- ship hidden. They are part of the source data and
# occasionally needed, but showing fourteen static columns before the
# first editable one makes the sheet unusable. Unhide them in Excel when
# you want them.
CONTROL_COLUMNS = [
    # header,                 csv column,                            width, hidden
    ("Req ID",                "req_id",                                 11, False),
    ("Requirement Name",      "req_name",                               30, False),
    ("Requirement",           "req_description",                        62, False),
    ("Stage",                 "category_name",                          16, False),
    ("Sub-Category",          "sub-category_name",                      30, False),
    ("Maturity Level",        None,                                     14, False),  # fits the header
    ("Tags",                  "tags",                                   22, False),
    ("NIST 800-53",           "NIST 800-53 (Rev. 5, Release 5.2.0)",    18, False),
    ("NIST SSDF",             "NIST SSDF (SP 800-218 v1.1)",            16, False),
    ("OWASP CI/CD Top 10",    "OWASP_CICD_Top10",                       20, False),
    ("Category ID",           "category_id",                            12, True),
    ("Sub-Category ID",       "sub-category_id",                        15, True),
    ("Source Version",        "source_version",                         14, True),
    ("Source Req ID",         "source_req_id",                          14, True),
]
AUDIT_COLUMNS = [
    ("Status",                20),
    ("Owner",                 16),
    ("Evidence / Link",       24),
    ("Notes",                 34),
    ("Last Reviewed",         14),
]

CONTROLS_HEADERS = [c[0] for c in CONTROL_COLUMNS] + [a[0] for a in AUDIT_COLUMNS]
COLUMN_WIDTHS = [c[2] for c in CONTROL_COLUMNS] + [a[1] for a in AUDIT_COLUMNS]


def col_index(header: str) -> int:
    """0-based column index of a named header."""
    return CONTROLS_HEADERS.index(header)


def col_letter(header: str) -> str:
    """Excel column letter for a named header, e.g. "Status" -> "O".

    Every formula that references the Controls sheet goes through this
    rather than hardcoding a letter. The Dashboard used to name columns
    A, F and H as literals, which meant inserting a column silently
    repointed every rollup at the wrong data -- the numbers still looked
    plausible, just wrong.
    """
    index, letters = col_index(header), ""
    while True:
        index, remainder = divmod(index, 26)
        letters = chr(ord("A") + remainder) + letters
        if index == 0:
            break
        index -= 1
    return letters


def col_range(header: str, total: int) -> str:
    """Absolute Controls-sheet range for a column's data rows, e.g. "Controls!$O$2:$O$292"."""
    letter = col_letter(header)
    return f"Controls!${letter}$2:${letter}${total + 1}"


# The audit (human-editable) range, derived rather than stated.
AUDIT_FIRST_COL = col_index(AUDIT_COLUMNS[0][0])
AUDIT_LAST_COL = col_index(AUDIT_COLUMNS[-1][0])
STATUS_COL = col_index("Status")
LAST_REVIEWED_COL = col_index("Last Reviewed")
NOTES_COL = col_index("Notes")
DESCRIPTION_COL = col_index("Requirement")
LEVEL_COL = col_index("Maturity Level")

# Dashboard chart anchors. Fixed rows, not the rows of the table each
# chart summarises: a chart is ~13 rows tall while its table is 5-7, so
# anchoring to the table stacked each chart on top of the next one.
CHART_COL = 5
CHART_ROWS = {"status": 7, "stage": 21, "level": 35}

# Demo fill pattern. Deliberately uneven so the charts in a screenshot show
# a plausible audit in progress rather than a flat distribution. Cycled over
# the control rows; the repeat length is coprime with nothing in particular,
# it just needs to not line up with the stage boundaries.
DEMO_CYCLE = [
    "Implemented", "Implemented", "In Progress", "Not Started", "Implemented",
    "Not Started", "Implemented", "In Progress", "Not Applicable", "Implemented",
    "Not Started", "Implemented", "In Progress", "Not Started",
    "N/A - Compensating Control", "Implemented", "Not Started",
]
# The rest of the audit columns, so a screenshot shows what a filled-in
# workbook looks like rather than a colored Status column beside four empty
# ones. Owners are team names, not people -- the point of the column.
DEMO_OWNERS = ["Platform Eng", "AppSec", "SRE", "Dev Enablement", "Cloud Infra"]
DEMO_EVIDENCE = [
    "confluence/pipeline-policy", "JIRA SEC-1042", "github.com/acme/ci-config",
    "runbooks/release.md", "vault policy export 2026-02", "SOC2 control matrix row 14",
]
DEMO_NOTES = {
    "In Progress": "Rollout underway; two repos still on the old template.",
    "Not Started": "Scheduled for next quarter's hardening sprint.",
    "N/A - Compensating Control": "Met via the central deployment gateway instead; see evidence link.",
    "Not Applicable": "No infrastructure-as-code in this repository.",
}


def _load_controls() -> list[dict]:
    """Read the SPVS 2.0 CSV into one dict per control, keyed by header name.

    Every column CONTROL_COLUMNS names is carried through verbatim, so
    adding a field to the workbook is a one-line change to that table and
    nothing here.

    The one computed field is Maturity Level. The source CSV marks a
    control's level with an "X" in one of three separate columns (level
    1/2/3, never more than one); a single integer is far more useful than
    three mostly-empty columns -- it's what lets the Dashboard's
    "by Maturity Level" rollups and the sheet's own filters work on a
    plain number instead of three booleans.
    """
    with SOURCE_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    missing = [
        column for _, column, _, _ in CONTROL_COLUMNS
        if column is not None and column not in (rows[0] if rows else {})
    ]
    if missing:
        # The CSV's mapping headers are version-stamped ("Rev. 5, Release
        # 5.2.0"), so a future revision can rename one. Fail loudly rather
        # than shipping a workbook with a silently empty column.
        raise ValueError(f"CSV is missing expected column(s): {missing}")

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

        control = {"Maturity Level": level}
        for header, column, _, _ in CONTROL_COLUMNS:
            if column is not None:
                control[header] = (row.get(column) or "").strip()
        controls.append(control)
    return controls


def _build_formats(workbook: xlsxwriter.Workbook) -> dict:
    """Every cell format used in the workbook, named by role rather than by appearance."""
    return {
        "title": workbook.add_format(
            {"bold": True, "font_size": 20, "font_color": "white", "bg_color": INK, "valign": "vcenter"}
        ),
        "subtitle": workbook.add_format(
            {"font_size": 10, "font_color": "#B8C7D9", "bg_color": INK, "valign": "vcenter"}
        ),
        "section": workbook.add_format(
            {"bold": True, "font_size": 12, "font_color": INK, "bottom": 2, "border_color": ACCENT}
        ),
        "kpi_value": workbook.add_format(
            {"bold": True, "font_size": 26, "font_color": INK, "bg_color": PAPER,
             "align": "center", "valign": "vcenter", "border": 1, "border_color": RULE}
        ),
        "kpi_value_pct": workbook.add_format(
            {"bold": True, "font_size": 26, "font_color": ACCENT, "bg_color": PAPER, "num_format": "0%",
             "align": "center", "valign": "vcenter", "border": 1, "border_color": RULE}
        ),
        "kpi_label": workbook.add_format(
            {"font_size": 9, "font_color": MUTED, "bg_color": PAPER, "align": "center",
             "valign": "vcenter", "border": 1, "border_color": RULE}
        ),
        "th": workbook.add_format(
            {"bold": True, "font_color": "white", "bg_color": INK_LIGHT, "border": 1,
             "border_color": INK_LIGHT, "align": "left", "valign": "vcenter"}
        ),
        "cell": workbook.add_format({"border": 1, "border_color": RULE, "valign": "vcenter"}),
        "cell_num": workbook.add_format(
            {"border": 1, "border_color": RULE, "align": "center", "valign": "vcenter"}
        ),
        "cell_pct": workbook.add_format(
            {"border": 1, "border_color": RULE, "num_format": "0.0%", "align": "center", "valign": "vcenter"}
        ),
        "total": workbook.add_format(
            {"bold": True, "border": 1, "border_color": RULE, "bg_color": PAPER, "valign": "vcenter"}
        ),
        "total_num": workbook.add_format(
            {"bold": True, "border": 1, "border_color": RULE, "bg_color": PAPER,
             "align": "center", "valign": "vcenter"}
        ),
        "doc_title": workbook.add_format({"bold": True, "font_size": 16, "font_color": INK}),
        "doc_head": workbook.add_format({"bold": True, "font_size": 11, "font_color": ACCENT}),
        "doc_body": workbook.add_format({"text_wrap": True, "valign": "top"}),
        # Controls sheet formats. The "editable" ones below carry
        # locked=False purely as self-documentation of which columns are
        # meant for a human to fill in -- there's no sheet protection to
        # enforce it (see _build_controls_sheet).
        "wrap": workbook.add_format({"text_wrap": True, "valign": "top"}),
        "centered": workbook.add_format({"align": "center", "valign": "top"}),
        "editable": workbook.add_format({"locked": False, "valign": "top"}),
        "editable_wrap": workbook.add_format({"locked": False, "text_wrap": True, "valign": "top"}),
        "editable_date": workbook.add_format(
            {"locked": False, "valign": "top", "num_format": "dd-mmm-yyyy", "align": "center"}
        ),
    }


def _build_instructions_sheet(workbook: xlsxwriter.Workbook, fmt: dict, total: int) -> None:
    """First sheet: plain-text onboarding, no formulas or external data."""
    ws = workbook.add_worksheet("Instructions")
    ws.set_tab_color(ACCENT)
    ws.set_column(0, 0, 105)
    ws.hide_gridlines(2)

    # (format key, text). A blank text is a spacer row.
    lines = [
        ("doc_title", "SPVS 2.0 Audit Workbook"),
        ("doc_body", ""),
        ("doc_body",
         "A community-maintained, unofficial tool for self-assessing a pipeline against OWASP SPVS 2.0. "
         "It is not an OWASP-endorsed certification -- a filled-in workbook is evidence toward a "
         "self-assessment, not a guarantee of compliance."),
        ("doc_body", ""),
        ("doc_head", "How to use this workbook"),
        ("doc_body",
         "1. Open the Controls sheet. It lists all "
         f"{total} SPVS 2.0 controls, one row per control, across all three maturity levels."),
        ("doc_body",
         f"2. Decide your scope. Most teams start with Maturity Level 1 only -- filter column "
         f"{col_letter('Maturity Level')} to 1 and work through those first. Level 2 and 3 build on them."),
        ("doc_body",
         f"3. Work stage by stage rather than top to bottom. Filter column {col_letter('Stage')} to one "
         "stage (Plan, Develop, Integrate, Release, Operate) so you are asking one team one set of "
         "questions."),
        ("doc_body",
         f"4. For each control, set Status from the dropdown in column {col_letter('Status')}. "
         "The cell colors itself."),
        ("doc_body",
         f"5. Record who owns it (column {col_letter('Owner')}) and what proves it "
         f"(column {col_letter('Evidence / Link')}). Evidence is the part that makes this an audit "
         "rather than a checklist -- a document link, a ticket, a screenshot path."),
        ("doc_body",
         "6. Check the Dashboard sheet as you go. It updates automatically."),
        ("doc_body", ""),
        ("doc_head", "What each audit column means"),
        ("doc_body",
         f"Status ({col_letter('Status')}) -- pick from the dropdown: " + ", ".join(STATUS_VALUES) + "."),
        ("doc_body",
         "    Use 'Not Applicable' when the control genuinely cannot apply (an IaC control in a repo "
         "with no infrastructure code). Use 'N/A - Compensating Control' when you meet the intent a "
         "different way, and say how in Notes -- that distinction is what an assessor will ask about."),
        ("doc_body",
         f"Owner ({col_letter('Owner')}) -- the person or team accountable, not whoever filled the row in."),
        ("doc_body",
         f"Evidence / Link ({col_letter('Evidence / Link')}) -- a link, ticket, or document reference. "
         "One line is enough."),
        ("doc_body",
         f"Notes ({col_letter('Notes')}) -- context, caveats, and the reasoning behind a compensating "
         "control."),
        ("doc_body",
         f"Last Reviewed ({col_letter('Last Reviewed')}) -- a date. Not auto-stamped: this is a static "
         "spreadsheet, not an app, so update it yourself when you change a Status."),
        ("doc_body", ""),
        ("doc_head", "What you can and cannot edit"),
        ("doc_body",
         f"Columns {col_letter(CONTROL_COLUMNS[0][0])}-{col_letter(CONTROL_COLUMNS[-1][0])} are "
         "generated from the official SPVS 2.0 requirements CSV. The sheet isn't locked against "
         "editing them -- that turned out to conflict with sorting -- so this is a convention, not an "
         "enforced rule: if the standard changes, regenerate this file with generate_workbook.py "
         "rather than hand-editing rows, or your edits will be lost on the next regeneration anyway."),
        ("doc_body", ""),
        ("doc_head", "Tips"),
        ("doc_body",
         "The Controls sheet is an Excel table: click any header arrow to sort or filter, including by "
         "Tags, Stage, Maturity Level and Status."),
        ("doc_body",
         "The header row stays visible as you scroll, and both sheets are set up to print in landscape "
         "with the headers repeated on every page."),
        ("doc_body",
         "To track progress over time, save a dated copy before each review round and compare the "
         "Dashboard numbers."),
    ]
    for row, (style, text) in enumerate(lines):
        ws.write_string(row, 0, text, fmt[style])


def _build_controls_sheet(workbook: xlsxwriter.Workbook, fmt: dict, controls: list[dict], demo: bool) -> None:
    """Main sheet: one row per control -- every CSV field, then the audit columns."""
    ws = workbook.add_worksheet("Controls")
    ws.set_tab_color(INK_LIGHT)

    hidden_by_index = {col_index(h): hidden for h, _, _, hidden in CONTROL_COLUMNS}
    for idx, width in enumerate(COLUMN_WIDTHS):
        options = {"hidden": 1} if hidden_by_index.get(idx) else None
        if idx == NOTES_COL:
            ws.set_column(idx, idx, width, fmt["editable_wrap"], options)
        elif idx == LAST_REVIEWED_COL:
            ws.set_column(idx, idx, width, fmt["editable_date"], options)
        elif AUDIT_FIRST_COL <= idx <= AUDIT_LAST_COL:
            ws.set_column(idx, idx, width, fmt["editable"], options)
        elif idx == DESCRIPTION_COL:
            ws.set_column(idx, idx, width, fmt["wrap"], options)
        elif idx == LEVEL_COL:
            ws.set_column(idx, idx, width, fmt["centered"], options)
        else:
            ws.set_column(idx, idx, width, None, options)

    for r, c in enumerate(controls, start=1):  # row 0 is the table header
        for header, csv_column, _, _ in CONTROL_COLUMNS:
            idx = col_index(header)
            value = c[header]
            if header == "Maturity Level":
                ws.write_number(r, idx, value, fmt["centered"])
            else:
                # write_string, never write(): write() promotes a leading
                # =, +, - or @ to a live formula, and this text comes from
                # a CSV. See the module docstring.
                ws.write_string(r, idx, value, fmt["wrap"] if idx == DESCRIPTION_COL else None)
        if demo:
            status = DEMO_CYCLE[(r - 1) % len(DEMO_CYCLE)]
            ws.write_string(r, STATUS_COL, status, fmt["editable"])
            ws.write_string(r, col_index("Owner"), DEMO_OWNERS[(r - 1) % len(DEMO_OWNERS)], fmt["editable"])
            if status != "Not Started":
                ws.write_string(r, col_index("Evidence / Link"),
                                DEMO_EVIDENCE[(r - 1) % len(DEMO_EVIDENCE)], fmt["editable"])
            if status in DEMO_NOTES:
                ws.write_string(r, NOTES_COL, DEMO_NOTES[status], fmt["editable_wrap"])
                # A plain string, not a date: write_string keeps it out of
                # XlsxWriter's date handling, and the column's number format
                # is what a real auditor's typed date would render through.
                ws.write_string(r, LAST_REVIEWED_COL, "2026-11-18", fmt["editable"])

    last_row = len(controls)  # 0-indexed row of the last data row

    # An Excel table rather than a bare autofilter: banded rows, a styled
    # header, structured references, and filter buttons come as one thing.
    ws.add_table(
        0, 0, last_row, len(CONTROLS_HEADERS) - 1,
        {
            "name": "SPVS_Controls",
            "style": "Table Style Medium 2",
            "banded_rows": True,
            "columns": [{"header": header} for header in CONTROLS_HEADERS],
        },
    )

    # Status gets a dropdown -- Excel's native "ignore blank"
    # behavior (the default) is exactly the allow-blank-until-audited state
    # we want, so nothing extra is needed for that.
    ws.data_validation(
        1, STATUS_COL, last_row, STATUS_COL,
        {
            "validate": "list",
            "source": STATUS_VALUES,
            "error_title": "Invalid Status",
            "error_message": "Choose a value from the dropdown list.",
        },
    )
    ws.data_validation(
        1, LAST_REVIEWED_COL, last_row, LAST_REVIEWED_COL,
        {
            "validate": "date",
            "criteria": "between",
            # XlsxWriter needs an actual date object here, not a formula
            # string: "=DATE(...)" gets written verbatim into formula1/
            # formula2, which Excel does not evaluate for this validation
            # type, so every real date entered was rejected. A date object
            # is converted to the correct serial number instead.
            "minimum": date(1900, 1, 1),
            "maximum": date(2199, 12, 31),
            "error_title": "Invalid date",
            "error_message": "Enter a date, e.g. 2026-03-01.",
            # Free text here would break any attempt to sort or filter by
            # review age, which is the column's only purpose.
            "input_title": "Last reviewed",
            "input_message": "Enter the date you last confirmed this control's status.",
        },
    )

    # One conditional-formatting rule per status value, so the Status cell
    # itself is color-coded -- not the whole row, to keep the long
    # Description/Notes text readable.
    for value, (bg, fg) in STATUS_COLORS.items():
        status_fmt = workbook.add_format({"bg_color": bg, "font_color": fg})
        ws.conditional_format(
            1, STATUS_COL, last_row, STATUS_COL,
            {"type": "cell", "criteria": "equal to", "value": f'"{value}"', "format": status_fmt},
        )

    # Header row plus Req ID / Requirement Name stay visible when scrolling
    # right across fourteen generated columns to reach the audit range.
    ws.freeze_panes(1, 2)
    ws.set_zoom(90)

    # Printing: without this the 291-row sheet spills across dozens of
    # portrait pages with no header after the first.
    ws.set_landscape()
    ws.set_paper(9)  # A4
    # Two pages wide, not one. Squeezing all twelve columns onto a single
    # landscape page scales them down far enough that the Sub-Category and
    # Requirement Name text is clipped mid-word. Two pages keeps every
    # column readable; repeat_columns carries Req ID / Requirement Name
    # onto the second page so the audit columns stay identifiable.
    ws.fit_to_pages(2, 0)
    ws.repeat_rows(0)
    ws.repeat_columns(0, 1)
    ws.set_margins(0.4, 0.4, 0.6, 0.5)
    ws.set_header("&L&\"Calibri,Bold\"SPVS 2.0 Audit Workbook&RControls")
    ws.set_footer("&LGenerated from the OWASP SPVS 2.0 requirements CSV&RPage &P of &N")

    # Deliberately not calling ws.protect() here. It was meant as a guard
    # rail against stray pastes into the generated columns, but Excel
    # cannot sort a range containing locked cells while a sheet is
    # protected -- even with "Sort" explicitly allowed in the protection
    # options -- and columns A-N are locked. That silently broke the
    # sortable table this sheet promises everywhere else, for a
    # protection that was never a security control to begin with.


def _status_formula(status: str, total: int) -> str:
    return f'=COUNTIF({col_range("Status", total)},"{status}")'


def _build_dashboard_sheet(workbook: xlsxwriter.Workbook, fmt: dict, total: int) -> None:
    """Live COUNTIF/COUNTIFS rollups plus charts reading from them.

    These are real formulas, not values computed by this script --
    XlsxWriter can't evaluate them, so they recalculate the moment the
    workbook is opened in Excel/LibreOffice/Google Sheets, and stay live as
    the auditor fills in Status. The charts read the same cells, so they
    follow automatically.
    """
    ws = workbook.add_worksheet("Dashboard")
    ws.set_tab_color(ACCENT)
    ws.hide_gridlines(2)
    ws.set_column(0, 0, 30)
    ws.set_column(1, 3, 15)
    ws.set_column(4, 4, 3)
    ws.set_column(5, 12, 11)

    # --- title band ---
    ws.merge_range(0, 0, 1, 12, "SPVS 2.0 Audit Dashboard", fmt["title"])
    ws.merge_range(2, 0, 2, 12,
                   "Live counts from the Controls sheet. Updates as you fill in Status.", fmt["subtitle"])
    ws.set_row(0, 26)
    ws.set_row(1, 14)
    ws.set_row(2, 18)

    # --- KPI band ---
    # Four cards, each a merged value cell over a merged label cell.
    assessed = (
        f'=COUNTA({col_range("Status", total)})'
        f'-COUNTIF({col_range("Status", total)},"Not Started")'
    )
    implemented = _status_formula("Implemented", total)
    kpis = [
        (0, 2, implemented, "CONTROLS IMPLEMENTED", "kpi_value"),
        (3, 5, f"=IFERROR({implemented[1:]}/{total},0)", "% OF ALL CONTROLS", "kpi_value_pct"),
        (6, 8, assessed, "CONTROLS ASSESSED", "kpi_value"),
        (9, 12, f'=COUNTIFS({col_range("Maturity Level", total)},1,'
                f'{col_range("Status", total)},"Implemented")',
         "LEVEL 1 IMPLEMENTED (of 85)", "kpi_value"),
    ]
    ws.set_row(4, 40)
    ws.set_row(5, 16)
    for first_col, last_col, formula, label, style in kpis:
        ws.merge_range(4, first_col, 4, last_col, "", fmt[style])
        ws.write_formula(4, first_col, formula, fmt[style], 0)
        ws.merge_range(5, first_col, 5, last_col, label, fmt["kpi_label"])

    # --- By Status ---
    row = 7
    ws.write_string(row, 0, "By Status", fmt["section"])
    row += 1
    for col, header in enumerate(["Status", "Count", "% of Total"]):
        ws.write_string(row, col, header, fmt["th"])
    status_start = row + 1
    for i, status in enumerate(STATUS_VALUES):
        r = status_start + i
        ws.write_string(r, 0, status, fmt["cell"])
        ws.write_formula(r, 1, _status_formula(status, total), fmt["cell_num"], 0)
        ws.write_formula(r, 2, f"=IFERROR(B{r + 1}/{total},0)", fmt["cell_pct"], 0)
    status_end = status_start + len(STATUS_VALUES) - 1
    total_row = status_end + 1
    ws.write_string(total_row, 0, "Total assessed", fmt["total"])
    ws.write_formula(total_row, 1, f"=SUM(B{status_start + 1}:B{status_end + 1})", fmt["total_num"], 0)

    donut = workbook.add_chart({"type": "doughnut"})
    donut.add_series(
        {
            "name": "Status",
            "categories": ["Dashboard", status_start, 0, status_end, 0],
            "values": ["Dashboard", status_start, 1, status_end, 1],
            # Explicit per-point colors so a status reads the same here as
            # it does in the Controls sheet's conditional formatting.
            "points": [{"fill": {"color": STATUS_COLORS[s][0]}} for s in STATUS_VALUES],
        }
    )
    donut.set_title({"name": "Status mix", "name_font": {"size": 11, "color": INK}})
    donut.set_hole_size(55)
    donut.set_legend({"position": "right", "font": {"size": 9}})
    donut.set_size({"width": 400, "height": 240})
    donut.set_chartarea({"border": {"none": True}})
    ws.insert_chart(CHART_ROWS["status"], CHART_COL, donut)

    # --- By Stage ---
    row = total_row + 3
    ws.write_string(row, 0, "By Stage", fmt["section"])
    row += 1
    for col, header in enumerate(["Stage", "Total", "Implemented", "% Implemented"]):
        ws.write_string(row, col, header, fmt["th"])
    stage_start = row + 1
    for i, stage in enumerate(STAGES_ORDERED):
        r = stage_start + i
        ws.write_string(r, 0, stage, fmt["cell"])
        ws.write_formula(r, 1, f'=COUNTIFS({col_range("Stage", total)},"{stage}")', fmt["cell_num"], 0)
        ws.write_formula(
            r, 2,
            f'=COUNTIFS({col_range("Stage", total)},"{stage}",'
            f'{col_range("Status", total)},"Implemented")',
            fmt["cell_num"], 0,
        )
        ws.write_formula(r, 3, f"=IFERROR(C{r + 1}/B{r + 1},0)", fmt["cell_pct"], 0)
    stage_end = stage_start + len(STAGES_ORDERED) - 1

    # Horizontal bars, not columns: the stage names ("Integrate (CI*)") are
    # long enough that a column chart's category axis gets dropped by some
    # renderers rather than overlapped, leaving an unlabelled chart.
    stage_chart = workbook.add_chart({"type": "bar"})
    stage_chart.add_series(
        {
            "name": "Total",
            "categories": ["Dashboard", stage_start, 0, stage_end, 0],
            "values": ["Dashboard", stage_start, 1, stage_end, 1],
            "fill": {"color": RULE},
        }
    )
    stage_chart.add_series(
        {
            "name": "Implemented",
            "categories": ["Dashboard", stage_start, 0, stage_end, 0],
            "values": ["Dashboard", stage_start, 2, stage_end, 2],
            "fill": {"color": ACCENT},
        }
    )
    stage_chart.set_title({"name": "Coverage by pipeline stage", "name_font": {"size": 11, "color": INK}})
    stage_chart.set_legend({"position": "bottom", "font": {"size": 9}})
    stage_chart.set_y_axis({"major_gridlines": {"visible": True, "line": {"color": RULE}}})
    stage_chart.set_x_axis({"num_font": {"size": 8}})
    stage_chart.set_y_axis({"num_font": {"size": 9}})
    stage_chart.set_size({"width": 400, "height": 250})
    stage_chart.set_chartarea({"border": {"none": True}})
    ws.insert_chart(CHART_ROWS["stage"], CHART_COL, stage_chart)

    # --- By Maturity Level ---
    row = stage_end + 3
    ws.write_string(row, 0, "By Maturity Level", fmt["section"])
    row += 1
    for col, header in enumerate(["Level", "Total", "Implemented", "% Implemented"]):
        ws.write_string(row, col, header, fmt["th"])
    level_start = row + 1
    for i, level in enumerate([1, 2, 3]):
        r = level_start + i
        ws.write_string(r, 0, f"Level {level}", fmt["cell"])
        ws.write_formula(r, 1, f'=COUNTIFS({col_range("Maturity Level", total)},{level})', fmt["cell_num"], 0)
        ws.write_formula(
            r, 2,
            f'=COUNTIFS({col_range("Maturity Level", total)},{level},'
            f'{col_range("Status", total)},"Implemented")',
            fmt["cell_num"], 0,
        )
        ws.write_formula(r, 3, f"=IFERROR(C{r + 1}/B{r + 1},0)", fmt["cell_pct"], 0)
    level_end = level_start + 2

    # Data bars give the percentage column a visual read even on a printed
    # page, where the charts may land on a different sheet of paper.
    ws.conditional_format(
        level_start, 3, level_end, 3,
        {"type": "data_bar", "bar_color": ACCENT, "min_type": "num", "min_value": 0,
         "max_type": "num", "max_value": 1},
    )
    ws.conditional_format(
        stage_start, 3, stage_end, 3,
        {"type": "data_bar", "bar_color": ACCENT, "min_type": "num", "min_value": 0,
         "max_type": "num", "max_value": 1},
    )

    level_chart = workbook.add_chart({"type": "bar"})
    level_chart.add_series(
        {
            "name": "Implemented",
            "categories": ["Dashboard", level_start, 0, level_end, 0],
            "values": ["Dashboard", level_start, 2, level_end, 2],
            "fill": {"color": ACCENT},
        }
    )
    level_chart.add_series(
        {
            "name": "Total",
            "categories": ["Dashboard", level_start, 0, level_end, 0],
            "values": ["Dashboard", level_start, 1, level_end, 1],
            "fill": {"color": RULE},
        }
    )
    level_chart.set_title({"name": "Coverage by maturity level", "name_font": {"size": 11, "color": INK}})
    level_chart.set_legend({"position": "bottom", "font": {"size": 9}})
    level_chart.set_x_axis({"num_font": {"size": 8}})
    level_chart.set_y_axis({"num_font": {"size": 9}})
    level_chart.set_size({"width": 400, "height": 210})
    level_chart.set_chartarea({"border": {"none": True}})
    ws.insert_chart(CHART_ROWS["level"], CHART_COL, level_chart)

    ws.set_landscape()
    ws.set_paper(9)
    ws.fit_to_pages(1, 1)
    ws.set_margins(0.4, 0.4, 0.5, 0.5)


def build(output_path: Path, demo: bool = False) -> int:
    """Write the workbook. Returns the control count."""
    controls = _load_controls()
    total = len(controls)

    workbook = xlsxwriter.Workbook(str(output_path))
    # Set explicitly so the file doesn't carry whatever the generating
    # machine's local user name or clock happens to say -- see
    # WORKBOOK_CREATED for why the date is pinned.
    workbook.set_properties(
        {
            "title": "OWASP SPVS 2.0 Audit Workbook",
            "subject": "Secure Pipeline Verification Standard self-assessment",
            "author": "OWASP SPVS community tools",
            "company": "OWASP",
            "comments": "Generated by toolkit/spvs-xlsx-audit-workbook/src/generate_workbook.py",
            "created": WORKBOOK_CREATED,
        }
    )

    fmt = _build_formats(workbook)
    _build_instructions_sheet(workbook, fmt, total)
    _build_controls_sheet(workbook, fmt, controls, demo)
    _build_dashboard_sheet(workbook, fmt, total)
    workbook.close()  # XlsxWriter only writes the file on close()
    return total


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Write a throwaway copy pre-filled with a sample audit, for screenshots. Not committed.",
    )
    args = parser.parse_args()

    output = DEMO_XLSX if args.demo else OUTPUT_XLSX
    total = build(output, demo=args.demo)
    print(f"Wrote {output} with {total} controls{' (demo data)' if args.demo else ''}")


if __name__ == "__main__":
    main()
