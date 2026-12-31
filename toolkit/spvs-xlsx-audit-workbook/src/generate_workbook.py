"""Generate the SPVS 2.0 audit workbooks from the live SPVS 2.0 requirements CSV.

Writes ../SPVS_2.0_Audit_Workbook_Light.xlsx and ..._Dark.xlsx: the same
workbook in two color themes. Re-run this after the source CSV changes and
commit both regenerated files, from the tool root (not from inside src/):

    python3 src/generate_workbook.py

Add --theme light|dark to build just one. The default builds both, because
they are one workbook in two palettes and building one alone is how they
drift apart. CI rebuilds them and fails if either differs from what is
committed.

Add --demo to write a throwaway copy pre-filled with a plausible audit in
progress. That exists so the Dashboard's charts can be screenshotted with
real numbers in them; the demo files are never committed.

Colors live in THEMES and nowhere else -- there are no hex literals past
that table. The dark palette is the SPVS Visualizer's, taken from that
tool's src/app/tokens.css, so the toolkit reads as one product.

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
# The .xlsx files are this tool's entry points -- they belong at the tool
# root (where someone double-clicks one), not inside src/ alongside the
# script that builds them. See output_path() for the naming.
TOOL_ROOT = Path(__file__).parent / ".."

# Pinned rather than left to default to "now": XlsxWriter writes the creation
# time into docProps/core.xml, which would make two builds of identical
# content differ, and the committed .xlsx is reviewed by rebuilding it and
# comparing. Tracks the source CSV's last revision -- bump it when that
# file changes.
WORKBOOK_CREATED = date(2026, 11, 17)

STAGES_ORDERED = ["Plan", "Develop", "Integrate (CI*)", "Release (CD*)", "Operate"]
STATUS_VALUES = ["Not Started", "In Progress", "Implemented", "Not Applicable", "N/A - Compensating Control"]

# --- palettes ------------------------------------------------------------
#
# One table defines the workbook's whole look, so a theme is a data change
# rather than a code change. Every color the generator writes is read from
# here; there are no hex literals past this block.
#
# "light" is the original scheme and must stay byte-for-byte what it was:
# deep navy headers with a cyan accent, readable printed in greyscale and
# distinct from Excel's default blue so a generated sheet doesn't look like
# an untouched template.
#
# "dark" is not invented here. It is the SPVS Visualizer's dark theme, from
# that tool's src/app/tokens.css under :root[data-theme="dark"], so the
# workbook and the browser tools read as one product. The `token` comments
# name the custom property each value comes from -- keep them, they are how
# a reviewer checks this against the source.
#
# Roles, in both themes:
#   ink        title band background
#   on_ink     text on the title band
#   on_ink_dim secondary text on the title band
#   ink_light  table header background
#   accent     links, KPI percentages, chart series, tab colors
#   paper      KPI card and total-row background
#   rule       cell borders and chart gridlines
#   muted      labels and secondary text
#   body_bg    sheet fill; None leaves Excel's own canvas showing
#   body_text  default text color; None leaves Excel's default
#   band       alternating row fill; None means use the table style's own
#   chart_bg   chart area fill; None leaves it white
#   data_bar   % column data bars -- painted behind the cell's own text, so
#              it has to stay dark enough for body_text to read over it
THEMES = {
    "light": {
        "ink": "#0F1D30",
        "on_ink": "white",
        "on_ink_dim": "#B8C7D9",
        "ink_light": "#1C3252",
        "accent": "#1E88A8",
        "paper": "#F4F7FA",
        "rule": "#C9D4E0",
        "muted": "#5A6B7F",
        # The light workbook sits on Excel's own white canvas and gets its
        # banding from the built-in table style, which is what makes it
        # look like a normal spreadsheet rather than a themed one.
        "body_bg": None,
        "body_text": None,
        "band": None,
        "chart_bg": None,
        "data_bar": "#1E88A8",
        "data_bar_solid": False,
        "table_style": "Table Style Medium 2",
        "banded_rows": True,
        # Background/foreground hex pair per status, used for the Controls
        # sheet's conditional-formatting rules and as the chart slice colors
        # so a status means the same color everywhere in the workbook.
        "status": {
            "Not Started": ("#D9D9D9", "#444444"),
            "In Progress": ("#FFE8B3", "#7A5200"),
            "Implemented": ("#C6EFCE", "#006100"),
            "Not Applicable": ("#D9E1F2", "#1F4E78"),
            "N/A - Compensating Control": ("#E2D9F3", "#4B2E83"),
        },
    },
    "dark": {
        "ink": "#0a0b0f",        # token --bg
        "on_ink": "#edeff2",     # token --text
        "on_ink_dim": "#8d94a3",  # token --text-muted
        "ink_light": "#1a1d25",  # token --surface-2
        "accent": "#6d9bff",     # token --accent
        "paper": "#1a1d25",      # token --surface-2
        "rule": "#272b36",       # token --border
        "muted": "#8d94a3",      # token --text-muted
        "body_bg": "#13151b",    # token --surface
        "body_text": "#edeff2",  # token --text
        "band": "#1a1d25",       # token --surface-2
        "chart_bg": "#13151b",   # token --surface
        # Not --accent: a data bar is painted *behind* the cell's own text,
        # and #edeff2 body text is unreadable over a bright blue. This is
        # the darkest step of the same hue, token --level-3.
        "data_bar": "#24406e",
        # Solid, not the default gradient: a gradient data bar fades to
        # white at its far end, which is precisely where the cell's light
        # text sits, so the percentage disappears into it.
        "data_bar_solid": True,
        # Excel's built-in table styles are all light, and their banding
        # paints over our fills. Dark 11 is the least opinionated of the
        # dark set; banding is switched off and redone as a conditional
        # format so it uses the token palette rather than Excel's theme.
        "table_style": "Table Style Dark 11",
        "banded_rows": False,
        # Text in the status token, on a 15% tint of that token over
        # --surface #13151b -- tokens.css sizes these colors for text on a
        # tint of themselves. Recompute as 0.15*token + 0.85*surface.
        # --status-not-met has no workbook equivalent: there is no
        # "failed" status, only "Not Started".
        "status": {
            "Not Started": ("#26282f", "#8f949e"),               # --status-not-assessed
            "In Progress": ("#322b20", "#e0a93d"),               # --status-partial
            "Implemented": ("#193028", "#3ec971"),               # --status-met
            "Not Applicable": ("#282a33", "#a0a4ba"),            # --status-not-applicable
            "N/A - Compensating Control": ("#182f32", "#35c4b4"),  # --status-compensating
        },
    },
}

DEFAULT_THEME = "light"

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


def _build_formats(workbook: xlsxwriter.Workbook, theme: dict) -> dict:
    """Every cell format used in the workbook, named by role rather than by appearance."""
    # On a light theme these are absent, so Excel's defaults apply and the
    # emitted XML is identical to what this script produced before themes
    # existed. On a dark theme they carry the surface fill and text color
    # every format needs, since an unstyled cell would render black on
    # white in the middle of a dark sheet.
    base: dict = {}
    if theme["body_bg"] is not None:
        base["bg_color"] = theme["body_bg"]
    if theme["body_text"] is not None:
        base["font_color"] = theme["body_text"]

    def fmt(**props) -> object:
        """A format carrying the theme's body fill unless it sets its own."""
        return workbook.add_format({**base, **props})

    return {
        "title": fmt(
            bold=True, font_size=20, font_color=theme["on_ink"],
            bg_color=theme["ink"], valign="vcenter",
        ),
        "subtitle": fmt(
            font_size=10, font_color=theme["on_ink_dim"],
            bg_color=theme["ink"], valign="vcenter",
        ),
        "section": fmt(
            bold=True, font_size=12, font_color=theme["body_text"] or theme["ink"],
            bottom=2, border_color=theme["accent"],
        ),
        "kpi_value": fmt(
            bold=True, font_size=26, font_color=theme["body_text"] or theme["ink"],
            bg_color=theme["paper"], align="center", valign="vcenter",
            border=1, border_color=theme["rule"],
        ),
        "kpi_value_pct": fmt(
            bold=True, font_size=26, font_color=theme["accent"], bg_color=theme["paper"],
            num_format="0%", align="center", valign="vcenter",
            border=1, border_color=theme["rule"],
        ),
        "kpi_label": fmt(
            font_size=9, font_color=theme["muted"], bg_color=theme["paper"],
            align="center", valign="vcenter", border=1, border_color=theme["rule"],
        ),
        "th": fmt(
            bold=True, font_color=theme["on_ink"], bg_color=theme["ink_light"],
            border=1, border_color=theme["ink_light"], align="left", valign="vcenter",
        ),
        "cell": fmt(border=1, border_color=theme["rule"], valign="vcenter"),
        "cell_num": fmt(
            border=1, border_color=theme["rule"], align="center", valign="vcenter",
        ),
        "cell_pct": fmt(
            border=1, border_color=theme["rule"], num_format="0.0%",
            align="center", valign="vcenter",
        ),
        "total": fmt(
            bold=True, border=1, border_color=theme["rule"],
            bg_color=theme["paper"], valign="vcenter",
        ),
        "total_num": fmt(
            bold=True, border=1, border_color=theme["rule"], bg_color=theme["paper"],
            align="center", valign="vcenter",
        ),
        "doc_title": fmt(
            bold=True, font_size=16, font_color=theme["body_text"] or theme["ink"],
        ),
        "doc_head": fmt(bold=True, font_size=11, font_color=theme["accent"]),
        "doc_body": fmt(text_wrap=True, valign="top"),
        # Controls sheet formats. The "editable" ones below carry
        # locked=False purely as self-documentation of which columns are
        # meant for a human to fill in -- there's no sheet protection to
        # enforce it (see _build_controls_sheet).
        "wrap": fmt(text_wrap=True, valign="top"),
        "centered": fmt(align="center", valign="top"),
        "editable": fmt(locked=False, valign="top"),
        "editable_wrap": fmt(locked=False, text_wrap=True, valign="top"),
        "editable_date": fmt(
            locked=False, valign="top", num_format="dd-mmm-yyyy", align="center",
        ),
        # Fills the sheet past the last data column so a dark workbook
        # doesn't stop in a hard edge mid-screen. None on a light theme:
        # creating an empty format there would add an entry to styles.xml
        # and change the light workbook for no visible reason.
        "filler": fmt() if base else None,
        # The Controls table's header row. Only needed when the theme fills
        # the sheet: that fill is explicit cell formatting, which outranks
        # the table style, so without this the header loses the style's own
        # background and stops reading as a header at all. On light the
        # table style still supplies it, so this stays None.
        "table_header": (
            fmt(bold=True, font_color=theme["on_ink"], bg_color=theme["ink_light"],
                valign="vcenter")
            if base else None
        ),
    }


# How far past the last data column to carry a dark theme's sheet fill.
# Excel has no "sheet background color": cells outside the filled range are
# painted by whatever theme Excel itself is running. Filling a margin stops
# the sheet ending in a hard vertical edge on a typical screen. There is no
# equivalent trick for the rows below the data -- see the README.
MARGIN_LAST_COL = 40


def _fill_margin(ws, fmt: dict, first_col: int) -> None:
    """Carry the theme's body fill across the empty columns to the right."""
    if fmt["filler"] is None:  # light theme: leave Excel's own canvas alone
        return
    ws.set_column(first_col, MARGIN_LAST_COL, None, fmt["filler"])


def _build_instructions_sheet(
    workbook: xlsxwriter.Workbook, fmt: dict, theme: dict, total: int
) -> None:
    """First sheet: plain-text onboarding, no formulas or external data."""
    ws = workbook.add_worksheet("Instructions")
    ws.set_tab_color(theme["accent"])
    ws.set_column(0, 0, 105, fmt["filler"])
    _fill_margin(ws, fmt, 1)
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


def _build_controls_sheet(
    workbook: xlsxwriter.Workbook, fmt: dict, theme: dict, controls: list[dict], demo: bool
) -> None:
    """Main sheet: one row per control -- every CSV field, then the audit columns."""
    ws = workbook.add_worksheet("Controls")
    ws.set_tab_color(theme["ink_light"])
    if theme["body_bg"] is not None:
        # Excel draws gridlines over a cell fill, so on a dark sheet they
        # read as scratches across the table. The table's own borders
        # provide the structure instead.
        ws.hide_gridlines(2)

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
            ws.set_column(idx, idx, width, fmt["filler"], options)
    _fill_margin(ws, fmt, len(COLUMN_WIDTHS))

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
    # The key is omitted rather than passed as None when the theme doesn't
    # need it, so the light table definition is exactly what it was.
    header_fmt = {"header_format": fmt["table_header"]} if fmt["table_header"] else {}
    ws.add_table(
        0, 0, last_row, len(CONTROLS_HEADERS) - 1,
        {
            "name": "SPVS_Controls",
            "style": theme["table_style"],
            "banded_rows": theme["banded_rows"],
            "columns": [{"header": header, **header_fmt} for header in CONTROLS_HEADERS],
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
    for value, (bg, fg) in theme["status"].items():
        status_fmt = workbook.add_format({"bg_color": bg, "font_color": fg})
        ws.conditional_format(
            1, STATUS_COL, last_row, STATUS_COL,
            {"type": "cell", "criteria": "equal to", "value": f'"{value}"', "format": status_fmt},
        )

    # Row banding, when the theme supplies its own. Excel's built-in table
    # styles are all light and their banding paints over the sheet fill, so
    # a dark theme switches banded_rows off above and redoes it here in the
    # token palette. Added *after* the status rules on purpose: XlsxWriter
    # assigns conditional-format priority in call order and the lowest
    # number wins, so the Status column keeps its status color rather than
    # the band.
    if theme["band"] is not None:
        band_fmt = workbook.add_format({"bg_color": theme["band"]})
        ws.conditional_format(
            1, 0, last_row, len(CONTROLS_HEADERS) - 1,
            {"type": "formula", "criteria": "=MOD(ROW(),2)=0", "format": band_fmt},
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


def _chart_font(size: int, theme: dict) -> dict:
    """Chart text sizing, plus a color only when the theme needs one.

    Omitting "color" on a light theme matters: adding it would change the
    emitted XML for a workbook whose appearance is meant to be untouched.
    """
    font = {"size": size}
    if theme["body_text"] is not None:
        font["color"] = theme["body_text"]
    return font


def _chart_title(text: str, theme: dict) -> dict:
    return {"name": text, "name_font": {"size": 11, "color": theme["body_text"] or theme["ink"]}}


def _theme_chart(chart, theme: dict) -> None:
    """Fill and font a chart so it doesn't render as a white box on a dark sheet.

    A chart is its own drawing, not cells, so the sheet fill does not
    reach it: without this a dark workbook shows three white rectangles.
    On a light theme chart_bg is None and only the existing borderless
    chart area is applied, so the output is unchanged.
    """
    if theme["chart_bg"] is None:
        chart.set_chartarea({"border": {"none": True}})
        return
    chart.set_chartarea({"border": {"none": True}, "fill": {"color": theme["chart_bg"]}})
    chart.set_plotarea({"fill": {"color": theme["chart_bg"]}})


def _build_dashboard_sheet(
    workbook: xlsxwriter.Workbook, fmt: dict, theme: dict, total: int
) -> None:
    """Live COUNTIF/COUNTIFS rollups plus charts reading from them.

    These are real formulas, not values computed by this script --
    XlsxWriter can't evaluate them, so they recalculate the moment the
    workbook is opened in Excel/LibreOffice/Google Sheets, and stay live as
    the auditor fills in Status. The charts read the same cells, so they
    follow automatically.
    """
    ws = workbook.add_worksheet("Dashboard")
    ws.set_tab_color(theme["accent"])
    ws.hide_gridlines(2)
    ws.set_column(0, 0, 30, fmt["filler"])
    ws.set_column(1, 3, 15, fmt["filler"])
    ws.set_column(4, 4, 3, fmt["filler"])
    ws.set_column(5, 12, 11, fmt["filler"])
    _fill_margin(ws, fmt, 13)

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
            "points": [{"fill": {"color": theme["status"][s][0]}} for s in STATUS_VALUES],
        }
    )
    donut.set_title(_chart_title("Status mix", theme))
    donut.set_hole_size(55)
    donut.set_legend({"position": "right", "font": _chart_font(9, theme)})
    donut.set_size({"width": 400, "height": 240})
    _theme_chart(donut, theme)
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
            "fill": {"color": theme["rule"]},
        }
    )
    stage_chart.add_series(
        {
            "name": "Implemented",
            "categories": ["Dashboard", stage_start, 0, stage_end, 0],
            "values": ["Dashboard", stage_start, 2, stage_end, 2],
            "fill": {"color": theme["accent"]},
        }
    )
    stage_chart.set_title(_chart_title("Coverage by pipeline stage", theme))
    stage_chart.set_legend({"position": "bottom", "font": _chart_font(9, theme)})
    stage_chart.set_x_axis({"num_font": _chart_font(8, theme)})
    # One call, not two: set_y_axis replaces the axis options rather than
    # merging them, so the earlier major_gridlines setting used to be
    # silently discarded by a second call setting num_font.
    stage_chart.set_y_axis(
        {
            "num_font": _chart_font(9, theme),
            "major_gridlines": {"visible": True, "line": {"color": theme["rule"]}},
        }
    )
    stage_chart.set_size({"width": 400, "height": 250})
    _theme_chart(stage_chart, theme)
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
        {"type": "data_bar", "bar_color": theme["data_bar"],
         "bar_solid": theme["data_bar_solid"],
         "min_type": "num", "min_value": 0, "max_type": "num", "max_value": 1},
    )
    ws.conditional_format(
        stage_start, 3, stage_end, 3,
        {"type": "data_bar", "bar_color": theme["data_bar"],
         "bar_solid": theme["data_bar_solid"],
         "min_type": "num", "min_value": 0, "max_type": "num", "max_value": 1},
    )

    level_chart = workbook.add_chart({"type": "bar"})
    level_chart.add_series(
        {
            "name": "Implemented",
            "categories": ["Dashboard", level_start, 0, level_end, 0],
            "values": ["Dashboard", level_start, 2, level_end, 2],
            "fill": {"color": theme["accent"]},
        }
    )
    level_chart.add_series(
        {
            "name": "Total",
            "categories": ["Dashboard", level_start, 0, level_end, 0],
            "values": ["Dashboard", level_start, 1, level_end, 1],
            "fill": {"color": theme["rule"]},
        }
    )
    level_chart.set_title(_chart_title("Coverage by maturity level", theme))
    level_chart.set_legend({"position": "bottom", "font": _chart_font(9, theme)})
    level_chart.set_x_axis({"num_font": _chart_font(8, theme)})
    level_chart.set_y_axis({"num_font": _chart_font(9, theme)})
    level_chart.set_size({"width": 400, "height": 210})
    _theme_chart(level_chart, theme)
    ws.insert_chart(CHART_ROWS["level"], CHART_COL, level_chart)

    ws.set_landscape()
    ws.set_paper(9)
    ws.fit_to_pages(1, 1)
    ws.set_margins(0.4, 0.4, 0.5, 0.5)


def build(output_path: Path, demo: bool = False, theme: str = DEFAULT_THEME) -> int:
    """Write one workbook in one theme. Returns the control count.

    Deliberately one file per call: the tests build to their own temp
    paths, so writing both themes here would make a single build
    unpredictable. main() does the looping.
    """
    try:
        palette = THEMES[theme]
    except KeyError:
        # Loudly, rather than falling back to light: a typo'd theme that
        # silently produced the default would ship the wrong workbook.
        raise ValueError(
            f"unknown theme {theme!r}; expected one of {', '.join(sorted(THEMES))}"
        ) from None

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

    fmt = _build_formats(workbook, palette)
    _build_instructions_sheet(workbook, fmt, palette, total)
    _build_controls_sheet(workbook, fmt, palette, controls, demo)
    _build_dashboard_sheet(workbook, fmt, palette, total)
    workbook.close()  # XlsxWriter only writes the file on close()
    return total


def output_path(theme: str, demo: bool = False) -> Path:
    """Where a given theme's workbook belongs, at the tool root."""
    suffix = "_demo" if demo else ""
    return TOOL_ROOT / f"SPVS_2.0_Audit_Workbook_{theme.capitalize()}{suffix}.xlsx"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Write a throwaway copy pre-filled with a sample audit, for screenshots. Not committed.",
    )
    parser.add_argument(
        "--theme",
        choices=sorted(THEMES),
        help="Build only this theme. Default: every theme, so the committed workbooks stay in step.",
    )
    args = parser.parse_args()

    # Both themes by default. The two files are the same workbook in
    # different colors, so building one without the other is how they
    # drift apart.
    themes = [args.theme] if args.theme else sorted(THEMES)
    for theme in themes:
        out = output_path(theme, demo=args.demo)
        total = build(out, demo=args.demo, theme=theme)
        print(f"Wrote {out} with {total} controls{' (demo data)' if args.demo else ''}")


if __name__ == "__main__":
    main()
