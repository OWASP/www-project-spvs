#!/usr/bin/env python3
"""Generate the SPVS audit workbooks, light and dark, from the requirements CSV.

Run from the tool root (not from inside src/):

    python3 src/generate_workbook.py            # both themes, empty audit
    python3 src/generate_workbook.py --demo     # also a pre-filled sample per theme

Writes ../SPVS_2.0_Audit_Workbook_Light.xlsx and ..._Dark.xlsx -- the same
workbook in two colour themes. Commit both. CI rebuilds them and fails if
either differs from what is committed, so a change here that was never
re-run cannot ship.

The --demo copies carry fabricated audit data so the charts have real
numbers for screenshots. They are gitignored and must never be committed:
the distributed workbooks ship with blank audit columns.

Needs XlsxWriter==3.3.5. No network. Same CSV in, same bytes out.

Rules this file keeps:
  * CSV text only ever reaches a cell through write_string(). It is never passed to
    merge_range() (which calls write() internally) and never placed inside a formula.
    This is the spreadsheet-injection mitigation the security review rests on: a
    requirement description beginning = + - or @ must stay text, not become a live
    formula in the auditor's Excel.
  * write_formula() is used only for formulas built here. Every formula is given the
    value it evaluates to, so viewers that do not recalculate still show real numbers.
  * Colours live in THEMES and nowhere else.
  * Every range and layout size comes from the CSV.

The Controls sheet is a contract, not just a layout. spvs-webapp-visualizer
imports a filled-in workbook by looking up the sheet named "Controls" and
reading Req ID, Status, Owner, Evidence / Link, Notes and Last Reviewed by
exact header string, plus the five Status values. Renaming any of those
breaks that import silently. tests/ pins them.
"""
import argparse
import csv
import math
import re
import sys
import zlib
from datetime import date
from pathlib import Path

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name, xl_range_abs, xl_rowcol_to_cell

# --------------------------------------------------------------------------- theme
# Add a theme by adding an entry with the same roles. No code change needed.
THEMES = {
    "light": {
        "bg": "#FAFBFE", "surface": "#EDF0F7", "surface2": "#DFE6F4", "band": "#E5EAF4",
        "border": "#C9D1E1", "text": "#151B2B", "body": "#36405A", "muted": "#5B6478",
        "accent": "#2F62E6", "head_fill": "#DCE6FF", "head_text": "#1E3A8A",
        "met": "#15803D", "partial": "#A85B00", "compensating": "#0F766E",
        "na": "#6B7489", "notassessed": "#5B6478", "track": "#BCC6DA", "bad": "#D92D3F",
        "proof": "#7E22CE", "input_text": "#C2570C", "input_fill": "#FFF1DC",
        "input_name": "orange",
        "level1": "#1D4ED8", "level2": "#4B78EA", "level3": "#7FA0F2",
        "heat1": "#D3DEFA", "heat2": "#B3C8FA", "heat3": "#8FAFF8",
    },
    "dark": {
        "bg": "#0A0B0F", "surface": "#13151B", "surface2": "#1A1D25", "band": "#171A21",
        "border": "#272B36", "text": "#EDEFF2", "body": "#C3C8D2", "muted": "#8D93A3",
        "accent": "#6D9BFF", "head_fill": "#1D2740", "head_text": "#9DBBFF",
        "met": "#3EC971", "partial": "#E0A93D", "compensating": "#35C4B4",
        "na": "#A0A4BA", "notassessed": "#7C8396", "track": "#3A4154", "bad": "#FF6B81",
        "proof": "#C06BFF", "input_text": "#FFD23F", "input_fill": "#2B2710",
        "input_name": "yellow",
        "level1": "#7FA8FF", "level2": "#5B84E8", "level3": "#4166BE",
        "heat1": "#1E2A47", "heat2": "#28407A", "heat3": "#3459A8",
    },
}

# ------------------------------------------------------------------------ settings
VERSION = "2.0"
CSV_NAME = "OWASP_SPVS_2.0_-en_Requirements.csv"
PINNED_XLSXWRITER = "3.3.5"
BUILD_DATE = date(2026, 11, 17)      # pinned so every build is identical
DEFAULT_WINDOW = 90                  # days a review stays current
DEFAULT_THRESHOLD = 1.0              # share of in-scope controls needed to clear a level

LEVELS = (1, 2, 3)
# Contract with the importer: this sheet name, these headers, these values.
CONTROLS = "Controls"
AUDIT_HEADERS = ["Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed"]
STATUSES = ["Not Started", "In Progress", "Implemented", "Not Applicable",
            "N/A - Compensating Control"]
NOT_STARTED, IN_PROGRESS, IMPLEMENTED, NOT_APPLICABLE, COMPENSATING = STATUSES
STATUS_ROLE = {IMPLEMENTED: "met", COMPENSATING: "compensating", NOT_APPLICABLE: "na",
               IN_PROGRESS: "partial", NOT_STARTED: "notassessed"}
SHOW_ORDER = [IMPLEMENTED, COMPENSATING, NOT_APPLICABLE, IN_PROGRESS, NOT_STARTED]
SHORT = {COMPENSATING: "Compensating"}
SCOPES = ["All controls", "AI controls only", "Non-AI controls"]
GAP_SHOW = ["Everything", "Still open", "Missing proof"]
LEVEL_NAMES = {1: "Foundational", 2: "Standard", 3: "Advanced"}
NEXT_ROWS = 10
OWNER_ROWS = 15
HISTORY_ROWS = 12
OFF = 999                            # parks a chart point outside the axis range
DOT, RING = "\u25CF", "\u25CB"
CELL = 16                            # px, width of one dashboard grid column
FONT, MONO = "Arial", "Consolas"
HERE = "You are here"


# ---------------------------------------------------------------------------- data
def load_controls(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        # The NIST header can hold a line break, so collapse whitespace and match by prefix.
        head = [re.sub(r"\s+", " ", h).strip().lower() for h in next(reader)]
        rows = [r for r in reader if any(c.strip() for c in r)]

    def col(prefix):
        hits = [i for i, h in enumerate(head) if h.startswith(prefix)]
        if len(hits) != 1:
            raise ValueError(f"CSV: expected one column starting '{prefix}', found {len(hits)}")
        return hits[0]

    keys = {"cat": "category_id", "stage": "category_name", "sub": "sub-category_id",
            "subname": "sub-category_name", "id": "req_id", "name": "req_name",
            "desc": "req_description", "tags": "tags", "ver": "source_version",
            "src": "source_req_id", "nist": "nist 800-53", "ssdf": "nist ssdf",
            "risk": "owasp_cicd"}
    at = {k: col(p) for k, p in keys.items()}
    marks = [(n, col(f"level {n}")) for n in LEVELS]
    out, seen = [], {}
    for line, r in enumerate(rows, 2):
        if len(r) != len(head):
            raise ValueError(f"CSV record {line}: {len(r)} fields, expected {len(head)}")
        c = {k: r[i].strip() for k, i in at.items()}
        hit = [n for n, i in marks if r[i].strip()]
        if len(hit) != 1:
            raise ValueError(f"{c['id']}: needs exactly one maturity level, found {hit}")
        if c["id"] in seen:
            raise ValueError(f"{c['id']}: duplicate requirement ID")
        seen[c["id"]] = True
        c["level"] = hit[0]
        tags = [t.strip() for t in c["tags"].split(";")]
        c["ai"] = int("ai" in tags or "ai-agent" in tags)
        c["risks"] = [int(x) for x in re.findall(r"CICD-SEC-(\d+)", c["risk"])]
        c.update(status=NOT_STARTED, owner="", evidence="", notes="", reviewed=None)
        out.append(c)
    if not out:
        raise ValueError("CSV has no controls")
    return out


def serial(d):
    return (d - date(1899, 12, 30)).days


def fill_demo(controls):
    """Made-up answers, derived from each ID so they never change between runs."""
    stages = list(dict.fromkeys(c["stage"] for c in controls))
    teams = ["Platform", "AppSec", "DevEx", "SRE"]
    for c in controls:
        h = zlib.crc32(c["id"].encode())
        a, b = h % 100, (h >> 8) % 100
        cut = {1: 100 if stages.index(c["stage"]) in (0, 1, 3) else 78, 2: 40, 3: 9}[c["level"]]
        if a < cut:
            c["status"] = (COMPENSATING if b < 7 else NOT_APPLICABLE if b < 13 else IMPLEMENTED)
        elif b < 32:
            c["status"] = IN_PROGRESS
        if c["status"] != NOT_STARTED and (h >> 16) % 10 < 8:
            c["owner"] = teams[h % len(teams)]
        if c["status"] in (IMPLEMENTED, COMPENSATING):
            if (h >> 12) % 10 < 6:
                c["evidence"] = f"TICKET-{1000 + h % 900}"
            if (h >> 20) % 10 < 7:
                c["reviewed"] = serial(BUILD_DATE) - (h >> 5) % 130
        if c["status"] == NOT_APPLICABLE and h % 2:
            c["notes"] = "Sample: say why this control cannot apply here."
        if c["status"] == COMPENSATING and h % 3:
            c["notes"] = "Sample: describe the control you use instead and who accepted the risk."


# -------------------------------------------------------------------------- colour
def mix(top, base, share):
    """Blend `share` of one theme colour over another."""
    pair = [[int(x[i:i + 2], 16) for i in (1, 3, 5)] for x in (top, base)]
    return "#" + "".join(f"{round(a * share + b * (1 - share)):02X}" for a, b in zip(*pair))


# ------------------------------------------------------------------------ workbook
class Book:
    def __init__(self, path, controls, theme, demo):
        self.cs, self.t, self.demo = controls, THEMES[theme], demo
        self.wb = xlsxwriter.Workbook(str(path), {
            "strings_to_formulas": False, "strings_to_urls": False, "strings_to_numbers": False})
        self.wb.set_properties({"title": f"SPVS {VERSION} Audit Workbook",
                                "subject": "OWASP Secure Pipeline Verification Standard",
                                "created": BUILD_DATE})
        self._fmt = {}
        names = ["Start Here", "Maturity Map", "Dashboard", "Control Lookup", "Gaps", CONTROLS, "Audit Info", "Legend",
                 "Resources", "Engine"]
        self.ws = {n: self.wb.add_worksheet(n) for n in names}
        self.visible = names[:-1]
        tabs = ["proof", "level1", "level1", "level1", "partial", "met", "met", "muted", "muted"]
        for n, role in zip(self.visible, tabs):
            self.ws[n].set_tab_color(self.t[role])
        self.derive()
        self.layout()
        self.engine()
        self.maturity_map()
        self.dashboard()
        self.lookup()
        self.gaps()
        self.controls()
        self.audit_info()
        self.legend()
        self.resources()
        self.start()
        self.ws["Engine"].hide()
        self.ws["Start Here"].activate()
        self.wb.close()

    # ---- formats and cell helpers
    def fmt(self, **p):
        base = {"font_name": FONT, "font_size": 10, "font_color": self.t["text"],
                "bg_color": self.t["bg"], "valign": "vcenter"}
        base.update(p)
        key = tuple(sorted(base.items()))
        if key not in self._fmt:
            self._fmt[key] = self.wb.add_format(base)
        return self._fmt[key]

    def cf(self, **p):
        key = ("cf",) + tuple(sorted(p.items()))
        if key not in self._fmt:
            self._fmt[key] = self.wb.add_format(p)
        return self._fmt[key]

    def words(self, text):
        """Reference text says "orange" for input cells. Swap in this theme's colour name."""
        name = self.t["input_name"]
        return text.replace("orange", name).replace("Orange", name.title())

    def put(self, ws, r, c, r2, c2, value="", formula=None, **p):
        """Write one value into a cell or a merged block."""
        f = self.fmt(**p)
        if (r, c) != (r2, c2):
            ws.merge_range(r, c, r2, c2, "", f)
        if formula:
            ws.write_formula(r, c, formula, f, value)
        elif isinstance(value, str):
            if value:
                ws.write_string(r, c, value, f)
            else:
                ws.write_blank(r, c, None, f)
        else:
            ws.write_number(r, c, value, f)

    def panel(self, ws, r, c, r2, c2, role="surface", edge="border"):
        for i in range(r, r2 + 1):
            for j in range(c, c2 + 1):
                p = {"bg_color": self.t[role]}
                if edge:
                    for on, side in ((i == r, "top"), (i == r2, "bottom"),
                                     (j == c, "left"), (j == c2, "right")):
                        if on:
                            p[side], p[side + "_color"] = 1, self.t[edge]
                ws.write_blank(i, j, None, self.fmt(**p))

    def canvas(self, name, subtitle, cover=False):
        """Shared page setup, header band and navigation for the three visual tabs."""
        ws, t = self.ws[name], self.t
        ws.hide_gridlines(2)
        ws.hide_row_col_headers()
        ws.set_column_pixels(0, 16383, CELL, self.fmt())
        last = self.x0 + self.W - 1
        shade = {}
        for r, h in enumerate((14, 48, 24, 14) if cover else (8, 30, 20, 8)):
            ws.set_row_pixels(r, h)
            for c in range(last + self.x0 + 1):
                s = max(0, (c - self.x0 - 30) / (last - 30))
                tint = mix(t["proof"], t["accent"], max(0, s * 1.5 - .5))
                shade[c] = mix(tint, t["bg"], .26 - .14 * s)
                ws.write_blank(r, c, None, self.fmt(bg_color=shade[c]))
        left = mix(t["accent"], t["bg"], .24)
        self.put(ws, 1, self.x0, 1, self.x0 + (34 if cover else 20),
                 f"SPVS {VERSION} {'Audit Workbook' if cover else name}", bold=True,
                 font_size=28 if cover else 18, bg_color=left)
        self.put(ws, 2, self.x0, 2, self.x0 + 29, subtitle, font_size=11 if cover else 9, font_color=t["body"],
                 bg_color=left)
        others = [] if cover else [n for n in self.visible if n != name]
        wide = [math.ceil((len(n) * 6.3 + 14) / CELL) for n in others]
        c = last + 2 - sum(wide) - len(wide)
        for n, w in zip(others, wide):
            self.put(ws, 1, c, 1, c + w - 1, n, f"=HYPERLINK(\"#'{n}'!A1\",\"{n}\")", bold=True,
                     font_size=9, font_color=t["head_text"], bg_color=t["surface"], align="center",
                     underline=0, border=1, border_color=t["accent"])
            c += w + 1
        if "subject" in self.ref:            # what was audited, from the Audit Info tab
            # One unmerged cell: right-aligned text spills left and keeps the band intact.
            self.put(ws, 2, last, 2, last, self.val["subject"], f"={self.ref['subject']}",
                     font_size=9, font_color=t["body"], align="right", bg_color=shade[last])
        ws.set_row_pixels(4, 12)
        ws.set_landscape()
        ws.set_paper(1)
        ws.set_margins(.3, .3, .3, .3)
        ws.fit_to_pages(1, 1)
        return ws

    def tile(self, ws, r, k, value, formula, label, sub, subf, role, numfmt="0"):
        """KPI tile k of 4, three rows tall, starting at row r."""
        n, gap = 4, 1
        w = (self.W - gap * (n - 1)) // n
        c = self.x0 + k * (w + gap)
        c2 = self.x0 + self.W - 1 if k == n - 1 else c + w - 1
        self.panel(ws, r, c, r + 2, c2)
        top = {"top": 1, "top_color": self.t["border"]}
        bot = {"bottom": 1, "bottom_color": self.t["border"]}
        for i in range(3):
            ws.write_blank(r + i, c, None, self.fmt(bg_color=self.t["surface"], left=5,
                                                     left_color=self.t[role],
                                                     **(top if i == 0 else bot if i == 2 else {})))
        s = {"bg_color": self.t["surface"]}
        self.put(ws, r, c + 1, r, c2 - 1, value, formula, bold=True, font_size=26, align="left",
                 font_color=self.t[role], num_format=numfmt, **s, **top)
        self.put(ws, r + 1, c + 1, r + 1, c2 - 1, *label, bold=True, **s)
        self.put(ws, r + 2, c + 1, r + 2, c2 - 1, sub, subf, font_size=9,
                 font_color=self.t["muted"], valign="top", **s, **bot)

    def heading(self, ws, r, c, c2, title, sub="", subf=None):
        self.put(ws, r, c, r, c2, title, bold=True, font_size=13, bg_color=self.t["surface"],
                 top=1, top_color=self.t["border"])
        if sub:
            self.put(ws, r + 1, c, r + 1, c2, sub, subf, font_size=9,
                     font_color=self.t["muted"], bg_color=self.t["surface"])

    # ---- the same facts the formulas compute, worked out once for cached values
    def derive(self):
        cs = self.cs
        self.stages = list(dict.fromkeys(c["stage"] for c in cs))
        self.short = [re.sub(r"\s*\(.*?\)", "", s) for s in self.stages]
        self.risks = sorted({x for c in cs for x in c["risks"]})
        today = serial(BUILD_DATE)
        for c in cs:
            c["s"] = self.stages.index(c["stage"]) + 1
            c["aligned"] = int(c["status"] in (IMPLEMENTED, COMPENSATING))
            c["state"] = (2 if c["aligned"] or c["status"] == NOT_APPLICABLE
                          else 1 if c["status"] == IN_PROGRESS else 0)
            c["hasowner"], c["hasev"] = int(bool(c["owner"])), int(bool(c["evidence"]))
            c["fresh"] = int(c["reviewed"] is not None
                             and 0 <= today - c["reviewed"] <= DEFAULT_WINDOW)
            c["proven"] = c["aligned"] * c["hasowner"] * c["hasev"] * c["fresh"]
            c["hasnotes"] = int(bool(c["notes"]))
            need_note = c["status"] in (COMPENSATING, NOT_APPLICABLE)
            c["missing"] = ", ".join(w for w, on in (
                ("Close it", c["state"] < 2), ("Owner", not c["hasowner"]),
                ("Evidence", c["aligned"] and not c["hasev"]),
                ("Review", c["aligned"] and not c["fresh"]),
                ("Reason", need_note and not c["hasnotes"])) if on)
            c["who"] = c["owner"] or "Unassigned"

    def n(self, **want):
        return sum(all(c[k] == v for k, v in want.items()) for c in self.cs)

    def layout(self):
        """Maturity Map box sizes, from how many controls sit in each stage and level."""
        cnt = [[self.n(s=s + 1, level=l) for l in LEVELS] for s in range(len(self.stages))]
        self.cnt = cnt
        self.cols = [max(6, math.ceil(max(row) / 4.5)) for row in cnt]
        self.rows = [max([4] + [math.ceil(cnt[s][i] / self.cols[s]) for s in range(len(cnt))])
                     for i in range(len(LEVELS))]
        self.x0, self.label_w, self.verdict_w = 2, 10, 10
        self.box_x, x = [], self.x0 + self.label_w + 1
        for w in self.cols:
            self.box_x.append(x)
            x += w + 3
        self.verdict_x = x
        self.W = x + self.verdict_w - self.x0

    # ---- hidden calculations
    def engine(self):
        ws, N = self.ws["Engine"], len(self.cs)
        plain = self.fmt(font_size=9)
        ws.set_column(0, 60, 11, plain)
        heads = ["Req ID", "Row", "Stage #", "Level", "AI", "Status", "State", "Aligned", "Owner",
                 "Evidence", "Fresh", "Proven", "In scope", "Next key", "Web X", "Web Y",
                 "Y open", "Y progress", "Y closed"] + [f"Risk {k}" for k in self.risks] + [
                     "Notes", "Missing", "Gap", "Who", "Gap key", "Gap row", "Who key"]
        for j, h in enumerate(heads):
            ws.write_string(0, j, h, self.fmt(font_size=9, bold=True))
        ws.freeze_panes(1, 1)
        self.E = {h: f"Engine!{xl_range_abs(1, j, N, j)}" for j, h in enumerate(heads)}
        E = self.E

        def ctl(header):
            j = self.control_headers().index(header)
            return f"{CONTROLS}!{xl_range_abs(1, j, N, j)}"
        self.ctl = ctl

        # Single values, stacked in two columns to the right.
        lab, val = len(heads) + 1, len(heads) + 2
        self.ref, self.val, self._row = {}, {}, 1

        def calc(name, formula, value, text=False):
            r = self._row
            ws.write_string(r, lab, name, plain)
            if formula is None:
                (ws.write_string if text else ws.write_number)(r, val, value, plain)
            else:
                ws.write_formula(r, val, formula, plain, value)
            self.ref[name] = f"Engine!{xl_rowcol_to_cell(r, val, True, True)}"
            self.val[name] = value
            self._row += 1
        R, V = self.ref, self.val

        # Inputs on the Dashboard strip (row fixed by dashboard()).
        self.inputs = {k: (5, self.x0 + off) for k, off in
                       (("scope", 4), ("window", 27), ("asof", 42), ("threshold", 61))}
        I = {k: f"Dashboard!{xl_rowcol_to_cell(r, c, True, True)}"
             for k, (r, c) in self.inputs.items()}
        gap_in = [f"Gaps!{xl_rowcol_to_cell(*rc, True, True)}" for rc in self.gap_inputs()]
        info = {k: f"'Audit Info'!{xl_rowcol_to_cell(r, self.x0 + INFO_LABEL + 1, True, True)}"
                for k, r in self.info_rows().items()}
        demo = DEMO_INFO if self.demo else {}
        sel = f"'Control Lookup'!{xl_rowcol_to_cell(*self.picker(), True, True)}"

        calc("asof", f"=IF(ISNUMBER({I['asof']}),{I['asof']},TODAY())", serial(BUILD_DATE))
        calc("window", f"=IF(ISNUMBER({I['window']}),{I['window']},{DEFAULT_WINDOW})",
             DEFAULT_WINDOW)
        calc("threshold", f"=IF(ISNUMBER({I['threshold']}),{I['threshold']},{DEFAULT_THRESHOLD:g})",
             DEFAULT_THRESHOLD)
        for i, s in enumerate(SCOPES):
            calc(f"scope{i}", None, s, True)
        for s in STATUSES:
            calc(s, None, s, True)
        for i, g in enumerate(GAP_SHOW):
            calc(f"show{i}", None, g, True)
        for l in LEVELS:
            calc(f"lv{l}", None, f"Level {l}", True)
        target = demo.get("target", "")
        calc("target", f"=IFERROR(MATCH({info['target']},{self.span([R[f'lv{l}'] for l in LEVELS])[1:]},0),"
                       f"{len(LEVELS)})", int(target[-1]) if target else len(LEVELS))
        calc("targettext", f"=IF(LEN({info['target']}&\"\")=0,\"out of {len(LEVELS)}\","
                           f"\"out of {len(LEVELS)}, target is \"&{info['target']})",
             f"out of {len(LEVELS)}" + (f", target is {target}" if target else ""))
        org, pipe = demo.get("org", ""), demo.get("pipeline", "")
        calc("subject", f"=IF(LEN({info['org']}&{info['pipeline']})=0,\"\",{info['org']}&"
                        f"IF(AND(LEN({info['org']}&\"\")>0,LEN({info['pipeline']}&\"\")>0),\"  |  \",\"\")&"
                        f"{info['pipeline']})", "  |  ".join(x for x in (org, pipe) if x))
        first, last = R[STATUSES[0]], R[STATUSES[-1]].split("!")[1]
        status_list = f"{first}:{last}"

        self.web_geometry()
        for i, c in enumerate(self.cs):
            r, x = i + 1, i + 2
            ws.write_string(r, 0, c["id"], plain)
            fx = lambda col, f, v: ws.write_formula(r, heads.index(col), f, plain, v)
            fx("Row", f"=MATCH($A{x},{ctl('Req ID')},0)", i + 1)
            for col, v in (("Stage #", c["s"]), ("Level", c["level"]), ("AI", c["ai"]),
                           ("Web X", c["x"]), ("Web Y", c["y"])):
                ws.write_number(r, heads.index(col), v, plain)
            look = lambda h: f"INDEX({ctl(h)},$B{x})"
            fx("Status", f"=IF(ISNUMBER(MATCH({look('Status')},{status_list},0)),"
                         f"{look('Status')},{R[NOT_STARTED]})", c["status"])
            fx("State", f"=IF(OR(F{x}={R[IMPLEMENTED]},F{x}={R[COMPENSATING]},"
                        f"F{x}={R[NOT_APPLICABLE]}),2,IF(F{x}={R[IN_PROGRESS]},1,0))", c["state"])
            fx("Aligned", f"=IF(OR(F{x}={R[IMPLEMENTED]},F{x}={R[COMPENSATING]}),1,0)",
               c["aligned"])
            fx("Owner", f"=IF(LEN(TRIM({look('Owner')}&\"\"))>0,1,0)", c["hasowner"])
            fx("Evidence", f"=IF(LEN(TRIM({look('Evidence / Link')}&\"\"))>0,1,0)", c["hasev"])
            d = look("Last Reviewed")
            fx("Fresh", f"=IF(ISNUMBER({d}),IF(AND({d}<={R['asof']},"
                        f"{R['asof']}-{d}<={R['window']}),1,0),0)", c["fresh"])
            fx("Proven", f"=H{x}*I{x}*J{x}*K{x}", c["proven"])
            fx("In scope", f"=IF({I['scope']}={R['scope1']},E{x},"
                           f"IF({I['scope']}={R['scope2']},1-E{x},1))", 1)
            for k, col in enumerate(("Y open", "Y progress", "Y closed")):
                fx(col, f"=IF(G{x}={k},P{x},{OFF})", c["y"] if c["state"] == k else OFF)
            for k in self.risks:
                ws.write_number(r, heads.index(f"Risk {k}"), int(k in c["risks"]), plain)

        # Gaps: what each control still needs, then a sorted list and a count per person.
        col = lambda h: "$" + xl_col_to_name(heads.index(h))
        M = 10 ** len(str(N))
        for i, c in enumerate(self.cs):
            r, x = i + 1, i + 2
            fx = lambda h, f, v: ws.write_formula(r, heads.index(h), f, plain, v)
            look = lambda h: f"INDEX({ctl(h)},$B{x})"
            fx("Notes", f"=IF(LEN(TRIM({look('Notes')}&\"\"))>0,1,0)", c["hasnotes"])
            fx("Missing", f"=MID(IF(G{x}<2,\", Close it\",\"\")&IF(I{x}=0,\", Owner\",\"\")&"
                          f"IF(AND(H{x}=1,J{x}=0),\", Evidence\",\"\")&"
                          f"IF(AND(H{x}=1,K{x}=0),\", Review\",\"\")&"
                          f"IF(AND(OR(F{x}={R[COMPENSATING]},F{x}={R[NOT_APPLICABLE]}),"
                          f"{col('Notes')}{x}=0),\", Reason\",\"\"),3,99)", c["missing"])
            c["gap"] = int(bool(c["missing"]) and c["level"] <= V["target"])
            fx("Gap", f"=IF(AND(D{x}<={R['target']},LEN({col('Missing')}{x})>0),1,0)", c["gap"])
            fx("Who", f"=IF(I{x}=1,TRIM({look('Owner')}&\"\"),\"Unassigned\")", c["who"])
            kind = 1 if c["state"] < 2 else 2
            c["gapkey"] = (c["level"] * 10 + kind) * M + i + 1 if c["gap"] else ""
            k = f"IF(G{x}<2,1,2)"
            fx("Gap key", f"=IF(AND({col('Gap')}{x}=1,OR({gap_in[0]}&\"\"={R['show0']},"
                          f"LEN({gap_in[0]}&\"\")=0,AND({gap_in[0]}&\"\"={R['show1']},G{x}<2),"
                          f"AND({gap_in[0]}&\"\"={R['show2']},G{x}=2)),OR(LEN({gap_in[1]}&\"\")=0,"
                          f"ISNUMBER(SEARCH({gap_in[1]}&\"\",{col('Who')}{x})))),"
                          f"(D{x}*10+{k})*{M}+ROW()-1,\"\")", c["gapkey"])
        who = [c["who"].lower() for c in self.cs]
        for i, c in enumerate(self.cs):
            r, x, w = i + 1, i + 2, f"{col('Who')}{i + 2}"
            cnt = sum(d["gap"] for d in self.cs if d["who"].lower() == who[i])
            c["whokey"] = cnt * M + N - i if who.index(who[i]) == i and cnt else ""
            f = (f"SUMPRODUCT(({E['Who']}={w})*{E['Gap']})")
            ws.write_formula(r, heads.index("Who key"),
                             f"=IF(MATCH(TRUE,INDEX({E['Who']}={w},0),0)=ROW()-1,IF({f}>0,"
                             f"{f}*{M}+{N + 1}-(ROW()-1),\"\"),\"\")", plain, c["whokey"])
        self.gaplist = sorted((c for c in self.cs if c["gap"]), key=lambda c: c["gapkey"])
        for i in range(N):
            v = self.cs.index(self.gaplist[i]) + 1 if i < len(self.gaplist) else ""
            ws.write_formula(i + 1, heads.index("Gap row"),
                             f"=IFERROR(MOD(SMALL({E['Gap key']},{i + 1}),{M}),\"\")", plain, v)
        g1 = f"{E['Gap']},1"
        calc("gaps", f"=SUM({E['Gap']})", self.n(gap=1))
        calc("gapview", f"=COUNT({E['Gap key']})", self.n(gap=1))
        calc("gapopen", f"=COUNTIFS({g1},{E['State']},\"<2\")",
             self.n(gap=1) - self.n(gap=1, state=2))
        calc("gapproof", f"=COUNTIFS({g1},{E['State']},2)", self.n(gap=1, state=2))
        calc("gapnoowner", f"=COUNTIFS({g1},{E['Owner']},0)", self.n(gap=1, hasowner=0))
        self.M = M
        rows = list(self.info_rows().values())
        a = self.x0 + INFO_LABEL + 1
        calc("filled", f"=COUNTA('Audit Info'!{xl_range_abs(rows[0], a, rows[-1], a)})",
             sum(1 for k, *_ in INFO if demo.get(k, "") != ""))

        # Whole-standard figures for the Maturity Map.
        calc("total", f"=COUNTA({E['Req ID']})", N)
        calc("na", f"=COUNTIF({E['Status']},{R[NOT_APPLICABLE]})", self.n(status=NOT_APPLICABLE))
        calc("aligned", f"=SUM({E['Aligned']})", self.n(aligned=1))
        calc("proven", f"=SUM({E['Proven']})", self.n(proven=1))
        calc("closed", f"=COUNTIF({E['State']},2)", self.n(state=2))
        for l in LEVELS:
            L = f"{E['Level']},{l}"
            calc(f"tot{l}", f"=COUNTIF({L})", self.n(level=l))
            calc(f"closed{l}", f"=COUNTIFS({L},{E['State']},2)", self.n(level=l, state=2))
            calc(f"na{l}", f"=COUNTIFS({L},{E['Status']},{R[NOT_APPLICABLE]})",
                 self.n(level=l, status=NOT_APPLICABLE))
            al = self.n(level=l, aligned=1)
            need = max(0, math.ceil(round((V[f"tot{l}"] - V[f"na{l}"]) * DEFAULT_THRESHOLD, 6)) - al)
            calc(f"need{l}", f"=MAX(0,ROUNDUP(ROUND(({R[f'tot{l}']}-{R[f'na{l}']})*"
                             f"{R['threshold']},6),0)-COUNTIFS({L},{E['Aligned']},1))", need)
        got = 0
        while got < len(LEVELS) and V[f"need{got + 1}"] == 0:
            got += 1
        calc("level", f"=IF({R['need1']}>0,0,IF({R['need2']}>0,1,IF({R['need3']}>0,2,3)))", got)
        calc("work", f"={R['level']}+1", got + 1)
        for s in range(1, len(self.stages) + 1):
            for l in LEVELS:
                q = f"{E['Stage #']},{s},{E['Level']},{l}"
                calc(f"b{s}{l}tot", f"=COUNTIFS({q})", self.n(s=s, level=l))
                calc(f"b{s}{l}closed", f"=COUNTIFS({q},{E['State']},2)",
                     self.n(s=s, level=l, state=2))
                calc(f"b{s}{l}prog", f"=COUNTIFS({q},{E['State']},1)",
                     self.n(s=s, level=l, state=1))
        for k in self.risks:
            hit = [c for c in self.cs if k in c["risks"]]
            calc(f"r{k}tot", f"=SUM({E[f'Risk {k}']})", len(hit))
            calc(f"r{k}closed", f"=COUNTIFS({E[f'Risk {k}']},1,{E['State']},2)",
                 sum(c["state"] == 2 for c in hit))
        for i, c in enumerate(self.cs):      # open controls in the level being worked on
            x = i + 2
            c["key"] = ((0 if c["state"] else N) + i + 1
                        if c["level"] == got + 1 and c["state"] < 2 else "")
            ws.write_formula(i + 1, heads.index("Next key"),
                             f"=IF(AND(D{x}={R['work']},G{x}<2),IF(G{x}=1,0,{N})+ROW()-1,\"\")",
                             plain, c["key"])

        # Scoped figures for the Dashboard.
        on = f"{E['In scope']},1"
        # Each loop fills one unbroken block, because the charts read them as ranges.
        q = {st: f"{on},{E['Status']},{R[st]}" for st in STATUSES}
        for st in SHOW_ORDER:
            calc(f"d {st}", f"=COUNTIFS({q[st]})", self.n(status=st))
        for st in SHOW_ORDER:
            for s in range(1, len(self.stages) + 1):
                calc(f"d{s} {st}", f"=COUNTIFS({q[st]},{E['Stage #']},{s})",
                     self.n(status=st, s=s))
        for st in SHOW_ORDER:
            for l in LEVELS:
                calc(f"dl{l} {st}", f"=COUNTIFS({q[st]},{E['Level']},{l})",
                     self.n(status=st, level=l))
        calc("dtotal", f"=SUM({E['In scope']})", N)
        calc("daligned", f"=COUNTIFS({on},{E['Aligned']},1)", self.n(aligned=1))
        for name, col, key in (("downer", "Owner", "hasowner"), ("dev", "Evidence", "hasev"),
                               ("dfresh", "Fresh", "fresh"), ("dproven", "Proven", "proven")):
            calc(name, f"=COUNTIFS({on},{E['Aligned']},1,{E[col]},1)",
                 self.n(aligned=1, **{key: 1}))
        for s in range(1, len(self.stages) + 1):
            for l in LEVELS:
                q = f"{on},{E['Stage #']},{s},{E['Level']},{l}"
                calc(f"m{s}{l}tot", f"=COUNTIFS({q})", self.n(s=s, level=l))
                calc(f"m{s}{l}closed", f"=COUNTIFS({q},{E['State']},2)",
                     self.n(s=s, level=l, state=2))

        # Control Lookup: picked control, chart labels, guide lines.
        pick = min(range(N), key=lambda i: (self.cs[i]["state"] != 1, self.cs[i]["level"], i))
        self.pick = pick
        calc("pick", f"=IFERROR(MATCH({sel},{E['Req ID']},0),0)", pick + 1)
        for ax in ("X", "Y"):
            calc(f"pick{ax}", f"=IF({R['pick']}=0,{OFF},INDEX({E['Web ' + ax]},{R['pick']}))",
                 self.cs[pick][ax.lower()])
        calc("centre", f"={R['closed']}&\"\"", str(V["closed"]))
        calc("centre2", f"=\"of \"&{R['total']}&\" closed\"", f"of {N} closed")
        for s, name in enumerate(self.short, 1):
            calc(f"stage{s}", None, name, True)
            tot = "+".join(R[f"b{s}{l}tot"] for l in LEVELS)
            cl = "+".join(R[f"b{s}{l}closed"] for l in LEVELS)
            calc(f"weblabel{s}", f"={R[f'stage{s}']}&\"  \"&({cl})&\"/\"&({tot})",
                 f"{name}  {self.n(s=s, state=2)}/{self.n(s=s)}")
        for l in LEVELS:
            calc(f"ringlabel{l}", None, f"L{l}", True)
        self.guides, g = [], val + 2
        for pts in self.lines:
            for r, (px, py) in enumerate(pts, 1):
                ws.write_number(r, g, px, plain)
                ws.write_number(r, g + 1, py, plain)
            self.guides.append([["Engine", 1, g + k, len(pts), g + k] for k in (0, 1)])
            g += 2

    def picker(self):
        return 6, self.x0 + 52

    def web_geometry(self):
        """Fixed spot for every control: slice = stage, ring = level, ID order inside."""
        rings = {1: (42, 74), 2: (88, 124), 3: (138, 158)}
        step, N, k = 9, len(self.cs), len(self.stages)
        self.lines, self.web_labels = [], []
        for l in LEVELS:
            e = rings[l][1] + 7
            self.lines.append([(round(e * math.sin(a * math.pi / 36), 3),
                                round(e * math.cos(a * math.pi / 36), 3)) for a in range(73)])
        ang = 0.0
        for s in range(1, k + 1):
            width = 2 * math.pi * (.5 * self.n(s=s) / N + .5 / k)
            a0, a1 = ang + .05, ang + width - .05
            self.lines.append([(round(d * math.sin(ang), 3), round(d * math.cos(ang), 3))
                               for d in (34, 165)])
            for l in LEVELS:
                group = [c for c in self.cs if c["s"] == s and c["level"] == l]
                lo, hi = rings[l]
                radii = [lo + step * i for i in range((hi - lo) // step + 1)]
                left, weight, slots = len(group), sum(radii), []
                for i, rad in enumerate(radii):
                    m = left if i == len(radii) - 1 else min(left, round(left * rad / weight))
                    weight -= rad
                    left -= m
                    slots += [(a0 + (a1 - a0) * (j + .5) / m, rad) for j in range(m)]
                for c, (a, rad) in zip(group, sorted(slots)):
                    c["x"], c["y"] = round(rad * math.sin(a), 3), round(rad * math.cos(a), 3)
            mid = ang + width / 2
            side = math.sin(mid)
            d = 170 if abs(side) > .25 else 180
            self.web_labels.append((round(d * side, 3), round(d * math.cos(mid), 3),
                                    "right" if side > .25 else "left" if side < -.25 else "center"))
            ang += width
        self.ring_spots = [(1, rings[l][1] + 1, "right") for l in LEVELS]

    # ---- Maturity Map
    def maturity_map(self):
        t, R, V, x0 = self.t, self.ref, self.val, self.x0
        ws = self.canvas("Maturity Map", "What level are we at, and what is blocking the next one?")
        end, N = x0 + self.W - 1, len(self.cs)
        for r, h in ((5, 42), (6, 18), (7, 20), (8, 12)):
            ws.set_row_pixels(r, h)
        lvl, work, top = V["level"], V["work"], len(LEVELS)
        self.tile(ws, 5, 0, lvl, f"={R['level']}", ("Level achieved",),
                  V["targettext"], f"={R['targettext']}", "level1")
        need = V.get(f"need{work}", 0)
        pick = lambda p: f"CHOOSE({R['work']},{R[p + '1']},{R[p + '2']},{R[p + '3']},0)"
        self.tile(ws, 5, 1, need, f"={pick('need')}",
                  (f"Left for Level {work}" if work <= top else "All levels cleared",
                   f"=IF({R['work']}>{top},\"All levels cleared\",\"Left for Level \"&{R['work']})"),
                  f"{V.get(f'closed{work}', 0)} of {V.get(f'tot{work}', 0)} closed",
                  f"={pick('closed')}&\" of \"&{pick('tot')}&\" closed\"", "partial")
        scope = N - V["na"]
        self.tile(ws, 5, 2, V["aligned"] / scope if scope else 0,
                  f"=IF({R['total']}={R['na']},0,{R['aligned']}/({R['total']}-{R['na']}))",
                  ("Aligned",), f"{V['aligned']} of {scope} in-scope controls",
                  f"={R['aligned']}&\" of \"&({R['total']}-{R['na']})&\" in-scope controls\"",
                  "met", "0%")
        self.tile(ws, 5, 3, V["proven"] / V["aligned"] if V["aligned"] else 0,
                  f"=IF({R['aligned']}=0,0,{R['proven']}/{R['aligned']})", ("Proven",),
                  f"{V['proven']} of {V['aligned']} aligned controls have full proof",
                  f"={R['proven']}&\" of \"&{R['aligned']}&"
                  "\" aligned controls have full proof\"", "proof", "0%")

        # Pipeline map
        r = 9
        ws.set_row_pixels(r, 24)
        ws.set_row_pixels(r + 1, 18)
        self.put(ws, r, x0, r, x0 + 12, "Pipeline map", bold=True, font_size=13)
        self.put(ws, r, x0 + 13, r, end, "Each dot is one control. Clear Level 1 first, then move "
                 "down a lane. A box turns green when everything in it is closed.",
                 font_size=9, font_color=t["muted"])
        for s, name in enumerate(self.short):
            self.put(ws, r + 1, self.box_x[s], r + 1, self.box_x[s] + self.cols[s] + 1, name,
                     bold=True, align="center")
        r += 2
        for l in LEVELS:
            r = self.lane(ws, r, l)
        # Key
        ws.set_row_pixels(r, 18)
        c = x0 + self.label_w + 1
        for sym, role, text, w in ((DOT, "met", "Closed: Implemented, Compensating or "
                                    "Not Applicable", 22), (DOT, "partial", "In progress", 7),
                                   (RING, "notassessed", "Not started", 7)):
            self.put(ws, r, c, r, c, sym, font_color=t[role], align="center", font_size=11)
            self.put(ws, r, c + 1, r, c + w - 1, text, font_size=9, font_color=t["muted"])
            c += w
        ws.set_row_pixels(r + 1, 12)
        r += 2

        # Next up and CI/CD Top 10 share the same rows
        rw = 30
        a2, b = end - rw - 1, end - rw + 1
        body = max(NEXT_ROWS, len(self.risks))
        bottom = r + 3 + body
        self.panel(ws, r, x0, bottom, a2)
        self.panel(ws, r, b, bottom, end)
        ws.set_row_pixels(r, 30)
        ws.set_row_pixels(r + 1, 16)
        ws.set_row_pixels(r + 2, 20)
        ws.set_row_pixels(bottom, 8)
        bot = {"bg_color": t["surface"]}
        self.heading(ws, r, x0 + 1, a2 - 1, "Next up",
                     "Open controls in the level you are working on, in-progress first. "
                     "Click an ID to open its row.")
        self.heading(ws, r, b + 1, end - 1, "OWASP CI/CD Top 10",
                     "Closed controls mapped to each risk. Names shortened.")
        c = x0 + 1
        spare = (a2 - 1) - c + 1 - (5 + 5 + 5 + 5)
        cols = [("ID", 5), ("Control", spare), ("Stage", 5), ("Status", 5), ("Owner", 5)]
        small = {"font_size": 8, "font_color": t["muted"], "bold": True, **bot}
        spans = []
        for name, w in cols:
            self.put(ws, r + 2, c, r + 2, c + w - 1, name, **small)
            spans.append((c, c + w - 1))
            c += w
        E, ctl = self.E, self.ctl
        order = sorted((c for c in self.cs if c["key"] != ""), key=lambda c: c["key"])
        line = {"bottom": 1, "bottom_color": t["border"], **bot}
        for i in range(body):
            ws.set_row_pixels(r + 3 + i, 22)
        for i in range(NEXT_ROWS):
            q = r + 3 + i
            e = order[i] if i < len(order) else None
            key = f"SMALL({E['Next key']},{i + 1})"
            idx = f"IF({key}>{N},{key}-{N},{key})"
            row = f"INDEX({E['Row']},{idx})"
            get = lambda h: f"=IFERROR(INDEX({ctl(h)},{row})&\"\",\"\")"
            vals = [(e["id"], f"=IFERROR(HYPERLINK(\"#{CONTROLS}!A\"&({row}+1),"
                              f"INDEX({ctl('Req ID')},{row})),\"\")"),
                    (e["name"], get("Requirement Name")),
                    (self.short[e["s"] - 1],
                     "=IFERROR(CHOOSE(INDEX(" + E["Stage #"] + f",{idx})," +
                     ",".join(R[f"stage{s}"] for s in range(1, len(self.stages) + 1)) + "),\"\")"),
                    (e["status"], f"=IFERROR(INDEX({E['Status']},{idx}),\"\")"),
                    (e["owner"] or "Unassigned",
                     f"=IFERROR(IF(INDEX({E['Owner']},{idx})=1,INDEX({ctl('Owner')},{row}),"
                     "\"Unassigned\"),\"\")")] if e else None
            if vals is None:
                blank = self.cs[0]
                vals = [("", f"=IFERROR(HYPERLINK(\"#{CONTROLS}!A\"&({row}+1),"
                             f"INDEX({ctl('Req ID')},{row})),\"\")"), ("", get("Requirement Name")),
                        ("", "=IFERROR(CHOOSE(INDEX(" + E["Stage #"] + f",{idx})," +
                         ",".join(R[f"stage{s}"] for s in range(1, len(self.stages) + 1)) +
                         "),\"\")"), ("", f"=IFERROR(INDEX({E['Status']},{idx}),\"\")"),
                        ("", f"=IFERROR(IF(INDEX({E['Owner']},{idx})=1,INDEX({ctl('Owner')},{row}),"
                             "\"Unassigned\"),\"\")")]
            for j, ((c1, c2), (v, f)) in enumerate(zip(spans, vals)):
                p = dict(line, font_size=9)
                if j == 0:
                    p.update(font_name=MONO, font_color=t["accent"], bold=True)
                elif j == 1:
                    p.update(shrink=True)
                else:
                    p.update(font_color=t["body"])
                self.put(ws, q, c1, q, c2, v, f, **p)
            sc = spans[3][0]
            ws.conditional_format(q, sc, q, sc, {"type": "cell", "criteria": "==",
                                                 "value": f'"{IN_PROGRESS}"',
                                                 "format": self.cf(font_color=t["partial"])})
        for i, k in enumerate(self.risks):
            q, c = r + 3 + i, b + 1
            tot, cl = V[f"r{k}tot"], V[f"r{k}closed"]
            self.put(ws, q, c, q, c + 3, f"SEC-{k}", font_name=MONO, font_size=9, bold=True,
                     font_color=t["accent"], **line)
            self.put(ws, q, c + 4, q, c + 14, self.risk_name(k), font_size=9, **line)
            self.meter(ws, q, c + 15, q, c + 24, R[f"r{k}closed"], R[f"r{k}tot"], cl, tot,
                       "met", **line)
            self.put(ws, q, c + 25, q, end - 1, f"{cl}/{tot}",
                     f"={R[f'r{k}closed']}&\"/\"&{R[f'r{k}tot']}", font_size=9, align="right",
                     font_color=t["body"], **line)
        ws.print_area(0, 0, bottom + 1, end + x0)

    def meter(self, ws, r, c, r2, c2, a, b, va, vb, role, n=10, **p):
        full = 0 if not vb else n * va // vb
        k = f"IF({b}=0,0,INT({n}*{a}/{b}))"
        self.put(ws, r, c, r2, c2, DOT * full + RING * (n - full),
                 f"=REPT(\"{DOT}\",{k})&REPT(\"{RING}\",{n}-{k})", font_size=10,
                 font_color=self.t[role], **p)

    def lane(self, ws, r, l):
        t, R, V, x0 = self.t, self.ref, self.val, self.x0
        nrows, end = self.rows[l - 1], x0 + self.W - 1
        last = r + nrows + 2                          # pad, dots, count, pad
        heights = [7] + [CELL] * nrows + [CELL + 2, 7]
        for i, h in enumerate(heights):
            ws.set_row_pixels(r + i, h)
        self.panel(ws, r, x0, last, end)
        for i in range(r, last + 1):
            ws.write_blank(i, x0, None, self.fmt(bg_color=t["surface"], left=5,
                                                  left_color=t[f"level{l}"]))
        s = {"bg_color": t["surface"]}
        lx2, vx, d = x0 + self.label_w - 1, self.verdict_x, r + 1
        self.put(ws, d, x0 + 1, d + 1, lx2, f"Level {l}", bold=True, font_size=15, **s)
        tot, cl, need = (V[f"{k}{l}"] for k in ("tot", "closed", "need"))
        self.put(ws, d + 2, x0 + 1, d + 2, lx2, LEVEL_NAMES.get(l, ""), font_size=10, bold=True,
                 font_color=t["muted"], **s)
        self.put(ws, d + 3, x0 + 1, d + 3, lx2, f"{cl} of {tot} closed",
                 f"={R[f'closed{l}']}&\" of \"&{R[f'tot{l}']}&\" closed\"", font_size=9,
                 font_color=t["body"], **s)
        self.meter(ws, d + 4, x0 + 1, d + 4, lx2, R[f"closed{l}"], R[f"tot{l}"], cl, tot,
                   "met", **s)
        work = V["work"]
        big = "Cleared" if work > l else f"{need} to go"
        sub = "Done" if work > l else HERE if work == l \
            else f"Opens after Level {l - 1}"
        self.put(ws, d, vx, d + 1, end - 1, big,
                 f"=IF({R['work']}>{l},\"Cleared\",{R[f'need{l}']}&\" to go\")",
                 bold=True, font_size=13, font_color=t["body"], **s)
        self.put(ws, d + 2, vx, d + 2, end - 1, sub,
                 f"=IF({R['work']}>{l},\"Done\",IF({R['work']}={l},\"{HERE}\","
                 f"\"Opens after Level {l - 1}\"))", font_size=9, font_color=t["muted"], **s)
        here = "$" + xl_col_to_name(vx) + f"${d + 3}"
        for role, text in (("partial", HERE), ("met", "Done")):
            ws.conditional_format(d, vx, d + 2, end - 1, {
                "type": "formula", "criteria": f'={here}="{text}"',
                "format": self.cf(font_color=t[role])})
        # Accent outline around the lane being worked on
        for area, side in (((r, x0, r, end), "top"), ((last, x0, last, end), "bottom"),
                           ((r, end, last, end), "right")):
            ws.conditional_format(*area, {"type": "formula", "criteria": f'={here}="{HERE}"',
                                          "format": self.cf(bg_color=t["surface"], **{side: 1,
                                                               side + "_color": t["accent"]})})
        for si in range(len(self.stages)):
            s1, bx, w = si + 1, self.box_x[si], self.cols[si]
            k = f"b{s1}{l}"
            n, closed, prog = V[k + "tot"], V[k + "closed"], V[k + "prog"]
            self.panel(ws, d, bx, last - 1, bx + w + 1, "surface2", None)
            for i in range(n):
                q, c = d + i // w, bx + 1 + i % w
                v = 2 if i < closed else 1 if i < closed + prog else 0
                self.put(ws, q, c, q, c, v,
                         f"=IF({R[k + 'closed']}>{i},2,IF({R[k + 'closed']}+{R[k + 'prog']}>{i},1,0))",
                         bg_color=t["surface2"], align="center", font_size=11,
                         font_color=t["notassessed"],
                         num_format=f'[=2]"{DOT}";[=1]"{DOT}";"{RING}"')
            cr = last - 1
            self.put(ws, cr, bx + 1, cr, bx + w, "none" if not n else "clear" if closed == n
                     else f"{closed}/{n}",
                     f"=IF({R[k + 'tot']}=0,\"none\",IF({R[k + 'closed']}={R[k + 'tot']},\"clear\","
                     f"{R[k + 'closed']}&\"/\"&{R[k + 'tot']}))", font_size=9, align="right",
                     font_color=t["muted"], bg_color=t["surface2"])
            # First rule wins: in a clear box every dot is closed, so one format covers it all.
            cell = xl_rowcol_to_cell(cr, bx + 1, True, True)
            ws.conditional_format(d, bx, cr, bx + w + 1, {
                "type": "formula", "criteria": f'={cell}="clear"', "stop_if_true": True,
                "format": self.cf(bg_color=mix(t["met"], t["surface"], .15),
                                  font_color=t["met"])})
            if n:
                area = (d, bx + 1, d + (n - 1) // w, bx + w)
                for v, role in ((2, "met"), (1, "partial")):
                    ws.conditional_format(*area, {"type": "cell", "criteria": "==", "value": v,
                                                  "format": self.cf(font_color=t[role])})
        ws.set_row_pixels(last + 1, 8)
        return last + 2

    # ---- Dashboard
    def chart(self, kind, sub=None):
        ch = self.wb.add_chart({"type": kind, **({"subtype": sub} if sub else {})})
        ch.set_chartarea({"border": {"none": True}, "fill": {"none": True}})
        ch.set_plotarea({"border": {"none": True}, "fill": {"none": True},
                         "layout": {"x": .002, "y": .002, "width": .996, "height": .996}})
        ch.set_legend({"none": True})
        ch.set_title({"none": True})
        return ch

    @staticmethod
    def span(refs):
        return f"={refs[0]}:{refs[-1].split('!')[1]}"

    def stacked(self, ws, r, c, cols, rows, height, prefix, count, biggest):
        """Stacked status bars laid exactly over `rows` equal table rows."""
        ch = self.chart("bar", "stacked")
        for st in SHOW_ORDER:
            cells = [self.ref[f"{prefix}{k} {st}"] for k in range(1, count + 1)]
            role = "track" if st == NOT_STARTED else STATUS_ROLE[st]
            ch.add_series({"name": SHORT.get(st, st), "values": self.span(cells),
                           "values_data": [self.val[f"{prefix}{k} {st}"]
                                           for k in range(1, count + 1)],
                           "fill": {"color": self.t[role]},
                           "border": {"color": self.t["surface"], "width": 1}, "gap": 55})
        # In a bar chart XlsxWriter's y axis is the category axis.
        ch.set_y_axis({"reverse": True, "visible": False, "major_gridlines": {"visible": False}})
        ch.set_x_axis({"min": 0, "max": biggest, "visible": False,
                       "major_gridlines": {"visible": False}})
        ch.set_size({"width": cols * CELL, "height": rows * height})
        ws.insert_chart(r, c, ch, {"object_position": 1,
                                   "description": "Stacked bars of control status"})

    def dashboard(self):
        t, R, V, x0 = self.t, self.ref, self.val, self.x0
        ws = self.canvas("Dashboard", "The numbers behind the level")
        end, N = x0 + self.W - 1, len(self.cs)
        sf = {"bg_color": t["surface"]}

        # Inputs
        ws.set_row_pixels(5, 24)
        ws.set_row_pixels(6, 12)
        box = {"font_color": t["input_text"], "bg_color": t["input_fill"], "border": 1,
               "border_color": t["input_text"], "align": "center", "bold": True}
        for key, label, lw, w in (("scope", "Show", 4, 9), ("window", "Review window (days)", 10, 4),
                                  ("asof", "As of (blank = today)", 10, 6),
                                  ("threshold", "Level clears at", 8, 4)):
            r, c = self.inputs[key]
            self.put(ws, r, c - lw, r, c - 1, label + "  ", font_size=9, font_color=t["muted"],
                     align="right" if key != "scope" else "left")
            v, nf = {"scope": (SCOPES[0], "@"), "window": (DEFAULT_WINDOW, "0"),
                     "asof": (serial(BUILD_DATE) if self.demo else "", "yyyy-mm-dd"),
                     "threshold": (DEFAULT_THRESHOLD, "0%")}[key]
            self.put(ws, r, c, r, c + w - 1, v, num_format=nf, **box)
        dv = lambda k, o: ws.data_validation(*self.inputs[k], *self.inputs[k], o)
        dv("scope", {"validate": "list", "source": SCOPES})
        dv("window", {"validate": "integer", "criteria": ">", "value": 0,
                      "error_message": "Enter a whole number of days."})
        dv("asof", {"validate": "date", "criteria": ">=", "value": date(2000, 1, 1)})
        dv("threshold", {"validate": "decimal", "criteria": "between", "minimum": .01,
                         "maximum": 1, "error_message": "Enter a share up to 100%."})

        # KPIs
        for r, h in ((7, 42), (8, 18), (9, 20), (10, 12)):
            ws.set_row_pixels(r, h)
        im, co, na, ns = (f"d {s}" for s in (IMPLEMENTED, COMPENSATING, NOT_APPLICABLE, NOT_STARTED))
        self.tile(ws, 7, 0, V[im], f"={R[im]}", ("Implemented",), f"plus {V[co]} compensating",
                  f"=\"plus \"&{R[co]}&\" compensating\"", "met")
        sc = V["dtotal"] - V[na]
        self.tile(ws, 7, 1, V["daligned"] / sc if sc else 0,
                  f"=IF({R['dtotal']}={R[na]},0,{R['daligned']}/({R['dtotal']}-{R[na]}))",
                  ("Aligned",), f"{V['daligned']} of {sc} in scope, N/A removed",
                  f"={R['daligned']}&\" of \"&({R['dtotal']}-{R[na]})&\" in scope, N/A removed\"",
                  "level1", "0%")
        self.tile(ws, 7, 2, N - V[ns], f"={R['dtotal']}-{R[ns]}", ("Assessed",),
                  f"{V[ns]} not started", f"={R[ns]}&\" not started\"", "text")
        openl = {l: V[f"dl{l} {IN_PROGRESS}"] + V[f"dl{l} {NOT_STARTED}"] for l in LEVELS}
        closedl = {l: V[f"tot{l}"] - openl[l] for l in LEVELS}
        fo = {l: f"({R[f'dl{l} {IN_PROGRESS}']}+{R[f'dl{l} {NOT_STARTED}']})" for l in LEVELS}
        fc = {l: "(" + "+".join(R[f"dl{l} {s}"] for s in SHOW_ORDER[:3]) + ")" for l in LEVELS}
        work = V["work"]
        ch = lambda d: f"CHOOSE({R['work']}," + ",".join(d[l] for l in LEVELS) + ",0)"
        self.tile(ws, 7, 3, openl.get(work, 0), f"={ch(fo)}",
                  (f"Open in Level {work}" if work <= 3 else "All levels cleared",
                   f"=IF({R['work']}>3,\"All levels cleared\",\"Open in Level \"&{R['work']})"),
                  f"{closedl.get(work, 0)} closed", f"={ch(fc)}&\" closed\"", "partial")

        # Status | proof
        r, half = 11, self.W // 2
        m = x0 + half - 1
        for i, h in enumerate([30, 18] + [26] * 5 + [12, 12]):
            ws.set_row_pixels(r + i, h)
        self.panel(ws, r, x0, r + 7, m)
        self.panel(ws, r, m + 2, r + 7, end)
        self.heading(ws, r, x0 + 1, m - 1, "By status", "Blank rows count as Not Started, so "
                     "this always covers every control in view.")
        d = self.chart("doughnut")
        refs = [R[f"d {s}"] for s in SHOW_ORDER]
        d.add_series({"name": "Status", "values": self.span(refs),
                      "values_data": [V[f"d {s}"] for s in SHOW_ORDER],
                      "points": [{"fill": {"color": t["track" if s == NOT_STARTED else STATUS_ROLE[s]]},
                                  "border": {"color": t["surface"], "width": 1.5}}
                                 for s in SHOW_ORDER]})
        d.set_hole_size(66)
        d.set_size({"width": 9 * CELL, "height": 5 * 26 + 8})
        self.put(ws, r + 3, x0 + 3, r + 4, x0 + 7, V["dtotal"], f"={R['dtotal']}", bold=True,
                 font_size=20, align="center", valign="bottom", **sf)
        self.put(ws, r + 5, x0 + 3, r + 5, x0 + 7, "controls", font_size=9, align="center",
                 valign="top", font_color=t["muted"], **sf)
        ws.insert_chart(r + 2, x0 + 1, d, {"object_position": 1,
                                           "description": "Share of controls by status"})
        for i, s in enumerate(SHOW_ORDER):
            q, c = r + 2 + i, x0 + 12
            role = "track" if s == NOT_STARTED else STATUS_ROLE[s]
            self.put(ws, q, c, q, c, "\u25A0", font_color=t[role], font_size=13, align="center", **sf)
            self.put(ws, q, c + 1, q, m - 9, s, **sf)
            self.put(ws, q, m - 8, q, m - 5, V[f"d {s}"], f"={R[f'd {s}']}", bold=True,
                     align="right", **sf)
            self.put(ws, q, m - 4, q, m - 1, V[f"d {s}"] / V["dtotal"],
                     f"=IF({R['dtotal']}=0,0,{R[f'd {s}']}/{R['dtotal']})", num_format="0%",
                     align="right", font_color=t["muted"], **sf)
        c, al = m + 3, V["daligned"]
        self.heading(ws, r, c, end - 1, "Can you prove it?",
                     f"Of the {al} aligned controls, how many have each piece of proof",
                     f"=\"Of the \"&{R['daligned']}&\" aligned controls, how many have each piece "
                     "of proof\"")
        rows = [("Has an owner", None, "downer", "level2"), ("Has evidence", None, "dev", "level2"),
                (f"Reviewed in {DEFAULT_WINDOW} days",
                 f"=\"Reviewed in \"&{R['window']}&\" days\"", "dfresh", "level2"),
                ("Proven: all three", None, "dproven", "proof")]
        for i, (lab, lf, k, role) in enumerate(rows):
            q = r + 2 + i
            b = {"bold": i == 3, **sf}
            self.put(ws, q, c, q, c + 10, lab, lf, **b)
            self.meter(ws, q, c + 11, q, end - 8, R[k], R["daligned"], V[k], al, role, n=15, **sf)
            self.put(ws, q, end - 7, q, end - 5, V[k], f"={R[k]}", align="right", bold=True, **sf)
            self.put(ws, q, end - 4, q, end - 1, V[k] / al if al else 0,
                     f"=IF({R['daligned']}=0,0,{R[k]}/{R['daligned']})", num_format="0%",
                     align="right", font_color=t["muted"], **sf)
        self.put(ws, r + 6, c, r + 6, end - 1, "The Gaps tab lists every control that is missing "
                 "one of these.", font_size=8,
                 font_color=t["muted"], **sf)

        # By stage, with a level heat grid
        r += 9
        cw, gap = 5, 1
        hx = end - len(LEVELS) * (cw + gap)
        closed_x, bar_x = hx - 7, x0 + 8
        bar_w = closed_x - bar_x - 1
        k = len(self.stages)
        rh = 28
        for i, h in enumerate([30, 20] + [rh] * k + [10, 12]):
            ws.set_row_pixels(r + i, h)
        self.panel(ws, r, x0, r + k + 2, end)
        self.heading(ws, r, x0 + 1, hx - 8, "By stage")
        mut = {"font_size": 9, "font_color": t["muted"], "align": "center", **sf}
        self.put(ws, r, hx, r, end - 1, "% closed by level", top=1, top_color=t["border"], **mut)
        self.put(ws, r + 1, bar_x, r + 1, closed_x - 1, "Bar length is the number of controls. "
                 "Colors match the status key above.", font_size=9, font_color=t["muted"], **sf)
        self.put(ws, r + 1, closed_x, r + 1, closed_x + 5, "Closed", **mut)
        for j, l in enumerate(LEVELS):
            x = hx + j * (cw + gap)
            self.put(ws, r + 1, x, r + 1, x + cw - 1, f"Level {l}", **mut)
        for s in range(1, k + 1):
            q = r + 1 + s
            self.put(ws, q, x0 + 1, q, x0 + 7, self.short[s - 1], bold=True, **sf)
            a = "+".join(R[f"d{s} {z}"] for z in SHOW_ORDER[:3])
            b = "+".join(R[f"d{s} {z}"] for z in SHOW_ORDER)
            self.put(ws, q, closed_x, q, closed_x + 5, f"{self.n(s=s, state=2)}/{self.n(s=s)}",
                     f"=({a})&\"/\"&({b})", align="center", **sf)
            for j, l in enumerate(LEVELS):
                x = hx + j * (cw + gap)
                tt, cc = V[f"m{s}{l}tot"], V[f"m{s}{l}closed"]
                self.put(ws, q, x, q, x + cw - 1, cc / tt if tt else "none",
                         f"=IF({R[f'm{s}{l}tot']}=0,\"none\",{R[f'm{s}{l}closed']}/{R[f'm{s}{l}tot']})",
                         num_format="0%", align="center", bg_color=t["surface2"],
                         top=2, bottom=2, top_color=t["surface"], bottom_color=t["surface"])
        # Text sorts above numbers in Excel, so test ISNUMBER first.
        h0 = xl_rowcol_to_cell(r + 2, hx)
        for low, colour in ((1, dict(bg_color=mix(t["met"], t["surface"], .2),
                                     font_color=t["met"], bold=True)),
                            (.5, dict(bg_color=t["heat3"])), (.25, dict(bg_color=t["heat2"])),
                            (.0001, dict(bg_color=t["heat1"]))):
            ws.conditional_format(r + 2, hx, r + 1 + k, end - 1, {
                "type": "formula", "criteria": f"=AND(ISNUMBER({h0}),{h0}>={low})",
                "stop_if_true": True, "format": self.cf(**colour)})
        self.stacked(ws, r + 2, bar_x, bar_w, k, rh, "d", k, max(self.n(s=s) for s in range(1, k + 1)))

        # By level
        r += k + 4
        for i, h in enumerate([30] + [rh] * len(LEVELS) + [10]):
            ws.set_row_pixels(r + i, h)
        self.panel(ws, r, x0, r + len(LEVELS) + 1, end)
        self.heading(ws, r, x0 + 1, closed_x - 1, "By maturity level")
        edge = {"top": 1, "top_color": t["border"], **mut}
        self.put(ws, r, closed_x, r, closed_x + 5, "Closed", **edge)
        self.put(ws, r, hx, r, end - 1, "Still open", **edge)
        for l in LEVELS:
            q = r + l
            self.put(ws, q, x0 + 1, q, x0 + 7, f"Level {l}", bold=True, **sf)
            self.put(ws, q, closed_x, q, closed_x + 5, f"{closedl[l]}/{V[f'tot{l}']}",
                     f"={fc[l]}&\"/\"&({fc[l]}+{fo[l]})", align="center", **sf)
            self.put(ws, q, hx, q, end - 1, openl[l], f"={fo[l]}", align="center", bold=True, **sf)
        self.stacked(ws, r + 1, bar_x, bar_w, len(LEVELS), rh, "dl", len(LEVELS),
                     max(self.n(level=l) for l in LEVELS))
        ws.print_area(0, 0, r + len(LEVELS) + 2, end + x0)

    # ---- Control Lookup
    def lookup(self):
        t, R, V, x0, E, ctl = self.t, self.ref, self.val, self.x0, self.E, self.ctl
        ws = self.canvas("Control Lookup", "Find any control and see where it sits")
        end, N = x0 + self.W - 1, len(self.cs)
        m, r0, nrow, rh = x0 + 42, 5, 30, 22
        for i in range(nrow):
            ws.set_row_pixels(r0 + i, rh)
        bottom = r0 + nrow - 1
        self.panel(ws, r0, x0, bottom, m)
        self.panel(ws, r0, m + 2, bottom, end)
        sf = {"bg_color": t["surface"]}
        self.heading(ws, r0, x0 + 1, m - 1, "Every control is one dot",
                     "Slice = stage. Ring = level, with Level 1 at the core. Neighbors belong to "
                     "the same sub-category.")
        c = x0 + 1
        for sym, role, text, w in ((DOT, "met", "Closed", 6), (DOT, "partial", "In progress", 7),
                                   (DOT, "track", "Not started", 7),
                                   (RING, "bad", "Selected", 6)):
            self.put(ws, bottom - 1, c, bottom - 1, c, sym, font_color=t[role], align="center", **sf)
            self.put(ws, bottom - 1, c + 1, bottom - 1, c + w - 1, text, font_size=9,
                     font_color=t["muted"], **sf)
            c += w

        ch = self.chart("scatter", "straight")
        none = {"type": "none"}
        for i, (gx, gy) in enumerate(self.guides):
            ring = i < len(LEVELS)
            ch.add_series({"categories": gx, "values": gy, "marker": none, "line": {
                "color": t[f"level{i + 1}"] if ring else t["border"], "width": 1}})

        def point(cx, cy, name, font, pos):
            ch.add_series({"name": "=" + name, "categories": cx, "values": cy, "marker": none,
                           "line": {"none": True},
                           "data_labels": {"series_name": True, "value": False, "position": pos,
                                           "font": {"name": FONT, **font}}})
        # Fixed label spots live beside the guide lines.
        en, g = self.ws["Engine"], self.guides[-1][1][2] + 2
        spots = [(f"weblabel{i + 1}", p, {"size": 10, "bold": True, "color": t["text"]})
                 for i, p in enumerate(self.web_labels)]
        spots += [(f"ringlabel{l}", p, {"size": 9, "bold": True, "color": t[f"level{l}"]})
                  for l, p in zip(LEVELS, self.ring_spots)]
        spots += [("centre", (0, 6, "center"), {"size": 22, "bold": True, "color": t["text"]}),
                  ("centre2", (0, -12, "center"), {"size": 8, "color": t["muted"]})]
        for i, (_, (px, py, _p), _f) in enumerate(spots, 1):
            en.write_number(i, g, px)
            en.write_number(i, g + 1, py)
        ch.add_series({"name": "Selected", "categories": "=" + R["pickX"], "values": "=" + R["pickY"],
                       "line": {"none": True},
                       "marker": {"type": "circle", "size": 15, "fill": {"none": True},
                                  "border": {"color": t["bad"], "width": 2.5}}})
        for col, name, role, dim in (("Y open", "Not started", "track", True),
                                        ("Y progress", "In progress", "partial", False),
                                        ("Y closed", "Closed", "met", False)):
            ch.add_series({"name": name, "categories": "=" + E["Web X"], "values": "=" + E[col],
                           "line": {"none": True},
                           "marker": {"type": "circle", "size": 7,
                                      "fill": {"color": t[role]},
                                      "border": {"color": t["notassessed" if dim else role],
                                                 "width": .75}}})
        for i, (name, (_x, _y, pos), font) in enumerate(spots, 1):
            point(["Engine", i, g, i, g], ["Engine", i, g + 1, i, g + 1], R[name], font, pos)
        w, h = (m - x0 - 1) * CELL, (nrow - 5) * rh
        span = 192
        wide = span * w / h
        ch.set_x_axis({"min": -round(wide), "max": round(wide), "visible": False,
                       "major_gridlines": {"visible": False}})
        ch.set_y_axis({"min": -span, "max": span, "visible": False,
                       "major_gridlines": {"visible": False}})
        ch.set_size({"width": w, "height": h})
        ws.insert_chart(r0 + 2, x0 + 1, ch, {"object_position": 1, "description":
                                             "Radial map of every control by stage and level"})

        # Inspector
        a, z = m + 3, end - 1
        p = self.cs[self.pick]
        self.heading(ws, r0, a, z, "Control inspector")
        pr, pc = self.picker()
        self.put(ws, pr, a, pr, pc - 1, "Pick an ID", font_color=t["input_text"], bold=True, **sf)
        self.put(ws, pr, pc, pr, pc + 6, p["id"], font_name=MONO, bold=True, align="center",
                 font_size=12, font_color=t["input_text"], bg_color=t["input_fill"], border=1,
                 border_color=t["input_text"])
        ws.data_validation(pr, pc, pr, pc, {"validate": "list", "source": "=" + E["Req ID"],
                                            "error_message": "Pick an ID from the list."})
        row = f"INDEX({E['Row']},{R['pick']})"
        ok = f"{R['pick']}=0"
        self.put(ws, pr, pc + 8, pr, z, "Open its row \u2192",
                 f"=IF({ok},\"\",HYPERLINK(\"#{CONTROLS}!A\"&({row}+1),\"Open its row \u2192\"))",
                 font_color=t["accent"], bold=True, align="right", **sf)
        get = lambda hd: f"INDEX({ctl(hd)},{row})&\"\""
        q = r0 + 3
        self.put(ws, q, a, q + 1, z, p["name"], f"=IF({ok},\"ID not found\",{get('Requirement Name')})",
                 bold=True, font_size=13, text_wrap=True, **sf)
        q += 2
        self.put(ws, q, a, q, z, p["subname"], f"=IF({ok},\"\",{get('Sub-Category')})", font_size=9,
                 font_color=t["muted"], **sf)
        q += 2
        show = lambda s: s or "None"
        rev = f"INDEX({ctl('Last Reviewed')},{row})"
        iso = (date.fromordinal(date(1899, 12, 30).toordinal() + p["reviewed"]).isoformat()
               if p["reviewed"] else "Never")
        fields = [("Level", "Maturity Level", str(p["level"])), ("Stage", "Stage", p["stage"]),
                  ("Status", None, p["status"]), ("Owner", "Owner", show(p["owner"])),
                  ("Last reviewed", 0, iso), ("Evidence", "Evidence / Link", show(p["evidence"])),
                  ("CI/CD Top 10", "OWASP CI/CD Top 10", show(p["risk"])),
                  ("NIST 800-53", "NIST 800-53", show(p["nist"])),
                  ("NIST SSDF", "NIST SSDF", show(p["ssdf"]))]
        n, gap = 2, 1
        fw = (z - a + 1 - gap * (n - 1)) // n
        s2 = {"bg_color": t["surface2"], "indent": 1}
        for i, (lab, hd, v) in enumerate(fields):
            fr, x = q + 2 * (i // n), a + (i % n) * (fw + gap)
            x2 = z if i == len(fields) - 1 or i % n == n - 1 else x + fw - 1
            if hd is None:
                f = f"=IF({ok},\"\",INDEX({E['Status']},{R['pick']}))"
            elif hd == 0:
                f = f"=IF({ok},\"\",IF(ISNUMBER({rev}),TEXT({rev},\"yyyy-mm-dd\"),\"Never\"))"
            else:
                f = f"=IF({ok},\"\",IF({get(hd)}=\"\",\"None\",{get(hd)}))"
            self.put(ws, fr, x, fr, x2, lab, font_size=8, font_color=t["muted"], valign="bottom", align="left",
                     top=5, top_color=t["surface"], **s2)
            self.put(ws, fr + 1, x, fr + 1, x2, v, f, bold=True, font_size=10,
                     font_color=t["head_text"], shrink=True, align="left", **s2)
            if hd is None:
                for s in STATUSES:
                    ws.conditional_format(fr + 1, x, fr + 1, x2, {
                        "type": "cell", "criteria": "==", "value": f'"{s}"',
                        "format": self.cf(font_color=t[STATUS_ROLE[s]])})
        q = fr + 2
        self.put(ws, q, a, q, z, "Requirement", font_size=8, font_color=t["muted"], **sf)
        self.put(ws, q + 1, a, bottom - 1, z, p["desc"], f"=IF({ok},\"\",{get('Requirement')})",
                 text_wrap=True, valign="top", font_color=t["body"], **sf)
        ws.print_area(0, 0, bottom + 1, end + x0)

    # ---- Controls
    @staticmethod
    def control_headers():
        return [h for h, *_ in COLUMNS] + AUDIT_HEADERS

    def controls(self):
        ws, t, N = self.ws[CONTROLS], self.t, len(self.cs)
        heads = self.control_headers()
        ws.hide_gridlines(2)
        ws.set_column(0, 16383, 9, self.fmt())
        widths = [w for _, _, w, _ in COLUMNS] + [25, 18, 30, 38, 15]
        ref = [j for j, c in enumerate(COLUMNS) if c[3]]
        for j, w in enumerate(widths):
            opt = {"level": 1, "hidden": True} if j in ref else \
                {"collapsed": True} if j == max(ref) + 1 else {}
            ws.set_column(j, j, w, self.fmt(), opt)
        edge = {"bottom": 1, "bottom_color": t["border"], "bg_color": t["surface"],
                "valign": "top", "font_color": t["body"]}
        hf = self.fmt(bold=True, font_color=t["head_text"], bg_color=t["head_fill"], bottom=2,
                      bottom_color=t["accent"], text_wrap=True)
        hi = self.fmt(bold=True, font_color=t["input_text"], bg_color=t["input_fill"], bottom=2,
                      bottom_color=t["input_text"], text_wrap=True)
        first = heads.index("Status")
        # style None + own header format: an explicit cell fill would hide a table style.
        ws.add_table(0, 0, N, len(heads) - 1, {
            "name": "SPVS_Controls", "style": None, "banded_rows": False,
            "columns": [{"header": h, "header_format": hi if j >= first else hf}
                        for j, h in enumerate(heads)]})
        ws.set_row_pixels(0, 38)
        idf = self.fmt(**{**edge, "font_name": MONO, "bold": True, "font_color": t["accent"]})
        nm = self.fmt(**{**edge, "bold": True, "text_wrap": True, "font_color": t["text"]})
        wrap, mid = self.fmt(**edge, text_wrap=True), self.fmt(**edge, align="center")
        mono = self.fmt(**{**edge, "font_name": MONO, "font_size": 9, "text_wrap": True})
        datef = self.fmt(**edge, num_format="yyyy-mm-dd", align="center")
        stf = self.fmt(**{**edge, "bold": True, "font_size": 9, "font_color": t["notassessed"]})
        kinds = {"id": idf, "name": nm,
                 "nist": mono, "ssdf": mono, "risk": mono, "cat": mid, "sub": mid,
                 "ver": mid, "src": mid}
        for i, c in enumerate(self.cs, 1):
            for j, (_, key, _w, _r) in enumerate(COLUMNS):
                f = kinds.get(key, wrap)
                if key == "level":
                    ws.write_number(i, j, c[key], self.fmt(**{
                        **edge, "bold": True, "align": "center",
                        "font_color": t[f"level{c[key]}"]}))
                else:
                    ws.write_string(i, j, c[key], f)
            ws.write_string(i, first, c["status"], stf)
            for j, key in enumerate(("owner", "evidence", "notes"), first + 1):
                if c[key]:
                    ws.write_string(i, j, c[key], wrap)
                else:
                    ws.write_blank(i, j, None, wrap)
            if c["reviewed"]:
                ws.write_number(i, first + 4, c["reviewed"], datef)
            else:
                ws.write_blank(i, first + 4, None, datef)
        ws.data_validation(1, first, N, first, {
            "validate": "list", "source": STATUSES,
            "error_message": "Pick one of the five statuses from the list."})
        ws.data_validation(1, first + 4, N, first + 4, {
            "validate": "date", "criteria": ">=", "value": date(2000, 1, 1),
            "error_message": "Enter a date, for example 2026-11-17."})
        # Conditional formats: first added wins, so banding goes last.
        for s in STATUSES[1:]:
            col = t[STATUS_ROLE[s]]
            p = {"font_color": col, "bg_color": mix(col, t["surface"], .15)}
            ws.conditional_format(1, first, N, first, {"type": "cell", "criteria": "==",
                                                       "value": f'"{s}"', "format": self.cf(**p)})
        st = xl_rowcol_to_cell(1, first, False, True)
        # Amber: a closed control that is missing something an auditor will ask for.
        amber = self.cf(bg_color=mix(t["partial"], t["surface"], .22))
        for off, needs in ((1, (IMPLEMENTED, COMPENSATING, NOT_APPLICABLE)),
                           (2, (IMPLEMENTED, COMPENSATING)), (3, (COMPENSATING, NOT_APPLICABLE))):
            test = ",".join(f'{st}="{z}"' for z in needs)
            ws.conditional_format(1, first + off, N, first + off, {
                "type": "formula", "format": amber, "criteria":
                f"=AND(OR({test}),LEN({xl_rowcol_to_cell(1, first + off)})=0)"})
        ws.conditional_format(1, 0, N, len(heads) - 1, {
            "type": "formula", "criteria": "=MOD(ROW(),2)=0",
            "format": self.cf(bg_color=t["band"])})
        ws.freeze_panes(1, 2)
        ws.set_landscape()
        ws.set_paper(1)
        ws.repeat_rows(0)
        ws.fit_to_pages(1, 0)
        ws.print_area(0, 0, N, len(heads) - 1)

    # ---- Gaps
    def gap_inputs(self):
        return (5, self.x0 + 4), (5, self.x0 + 22)

    def gaps(self):
        t, R, V, x0, E, ctl = self.t, self.ref, self.val, self.x0, self.E, self.ctl
        ws = self.canvas("Gaps", "Everything an auditor would send back")
        end, N = x0 + self.W - 1, len(self.cs)
        for r, h in ((5, 24), (6, 12), (7, 42), (8, 18), (9, 20), (10, 12), (11, 26)):
            ws.set_row_pixels(r, h)
        box = {"font_color": t["input_text"], "bg_color": t["input_fill"], "border": 1,
               "border_color": t["input_text"], "align": "center", "bold": True}
        small = {"font_size": 9, "font_color": t["muted"]}
        (r, c1), (_, c2) = self.gap_inputs()
        self.put(ws, r, x0, r, c1 - 1, "Show", **small)
        self.put(ws, r, c1, r, c1 + 8, GAP_SHOW[0], **box)
        self.put(ws, r, c2 - 7, r, c2 - 1, "Owner contains  ", align="right", **small)
        self.put(ws, r, c2, r, c2 + 9, "", **box)
        self.put(ws, r, c2 + 11, r, end, "Leave Owner blank for everyone. Only levels up to the "
                 "target on Audit Info are listed.", **small)
        ws.data_validation(r, c1, r, c1, {"validate": "list", "source": GAP_SHOW})

        self.tile(ws, 7, 0, V["gapview"], f"={R['gapview']}", ("Gaps listed",),
                  f"of {V['gaps']} up to Level {V['target']}",
                  f"=\"of \"&{R['gaps']}&\" up to Level \"&{R['target']}", "text")
        self.tile(ws, 7, 1, V["gapopen"], f"={R['gapopen']}", ("Still open",),
                  "Not Started or In Progress", None, "partial")
        self.tile(ws, 7, 2, V["gapproof"], f"={R['gapproof']}", ("Closed, missing proof",),
                  "No owner, evidence, review or reason", None, "proof")
        self.tile(ws, 7, 3, V["gapnoowner"], f"={R['gapnoowner']}", ("No owner",),
                  "Counted in the two numbers before this", None, "bad")

        # Left: the list. Right: who holds the gaps.
        head = {"bold": True, "font_color": t["head_text"], "bg_color": t["head_fill"],
                "bottom": 2, "bottom_color": t["accent"], "font_size": 9}
        pw = 14
        cols = [("ID", 5), ("Control", self.W - pw - 1 - 35), ("Level", 3), ("Stage", 5),
                ("Status", 7), ("Owner", 6), ("Missing", 9)]
        spans, c = [], x0
        for name, w in cols:
            self.put(ws, 11, c, 11, c + w - 1, name, align="center" if name == "Level" else "left",
                     **head)
            spans.append((c, c + w - 1))
            c += w
        p1 = end - pw + 1
        self.put(ws, 11, p1, 11, end - 4, "Gaps by owner", **head)
        self.put(ws, 11, end - 3, 11, end, "Count", align="right", **head)
        stages = ",".join(R[f"stage{s}"] for s in range(1, len(self.stages) + 1))
        for i in range(N):
            q = 12 + i
            ws.set_row_pixels(q, 22)
            e = self.gaplist[i] if i < len(self.gaplist) else None
            gr = f"INDEX({E['Gap row']},{i + 1})"
            row = f"INDEX({E['Row']},{gr})"
            at = lambda h: f"INDEX({E[h]},{gr})"
            safe = lambda f: f"=IF({gr}=\"\",\"\",{f})"
            vals = [(e and e["id"], safe(f"HYPERLINK(\"#{CONTROLS}!A\"&({row}+1),{at('Req ID')})")),
                    (e and e["name"], safe(f"INDEX({ctl('Requirement Name')},{row})")),
                    (e and e["level"], safe(at("Level"))),
                    (e and self.short[e["s"] - 1], safe(f"CHOOSE({at('Stage #')},{stages})")),
                    (e and e["status"], safe(at("Status"))), (e and e["who"], safe(at("Who"))),
                    (e and e["missing"], safe(at("Missing")))]
            for j, ((a, b), (v, f)) in enumerate(zip(spans, vals)):
                p = {"font_size": 9, "shrink": True}
                if j == 0:
                    p.update(font_name=MONO, font_color=t["accent"], bold=True)
                elif j == 2:
                    p.update(align="center")
                elif j > 2:
                    p.update(font_color=t["partial"] if j == 6 else t["body"])
                self.put(ws, q, a, q, b, v if e else "", f, **p)
        last = 11 + N
        ids = xl_rowcol_to_cell(12, x0, False, True)
        sc = spans[4][0]
        stat = xl_rowcol_to_cell(12, sc, False, True)
        line = {"bottom": 1, "bottom_color": t["border"], "bg_color": t["surface"]}
        for st in STATUSES[1:]:
            ws.conditional_format(12, sc, last, spans[4][1], {
                "type": "formula", "criteria": f'={stat}="{st}"', "stop_if_true": True,
                "format": self.cf(font_color=t[STATUS_ROLE[st]], **line)})
        ws.conditional_format(12, x0, last, spans[-1][1], {
            "type": "formula", "criteria": f'=LEN({ids})>0', "format": self.cf(**line)})
        people = sorted((c for c in self.cs if c["whokey"] != ""), key=lambda c: -c["whokey"])
        for i in range(min(OWNER_ROWS, N)):
            q = 12 + i
            key = f"LARGE({E['Who key']},{i + 1})"
            p = people[i] if i < len(people) else None
            o = {"font_size": 9, "bg_color": t["surface"], "bottom": 1, "bottom_color": t["border"]}
            self.put(ws, q, p1, q, end - 4, p["who"] if p else "",
                     f"=IFERROR(INDEX({E['Who']},{N + 1}-MOD({key},{self.M})),\"\")", shrink=True, **o)
            self.put(ws, q, end - 3, q, end, p["whokey"] // self.M if p else "",
                     f"=IFERROR(INT({key}/{self.M}),\"\")", bold=True, align="right", **o)
        q = 12 + min(OWNER_ROWS, N)
        self.put(ws, q, p1, q + 2, end, "Filter the list by typing a name, or Unassigned, in the "
                 "Owner box.", text_wrap=True, valign="top", **small)
        ws.freeze_panes(12, 0)
        ws.repeat_rows(11)
        ws.fit_to_pages(1, 0)
        ws.print_area(0, 0, last, end + x0)

    # ---- page helpers for the reading tabs
    def section(self, ws, r, title, sub=""):
        ws.set_row_pixels(r, 14)
        ws.set_row_pixels(r + 1, 26)
        end = self.x0 + self.W - 1
        self.put(ws, r + 1, self.x0, r + 1, end, title, bold=True, font_size=14)
        if sub:
            ws.set_row_pixels(r + 2, 20)
            self.put(ws, r + 2, self.x0, r + 2, end, self.words(sub), font_size=9,
                     font_color=self.t["muted"])
            return r + 3
        return r + 2

    def table(self, ws, r, cols, rows):
        """cols: (header, share of the width). Cell: text, or (text, {format, url, formula})."""
        t, W = self.t, self.W
        total = sum(w for _, w in cols)
        wide = [max(2, W * w // total) for _, w in cols]
        wide[-1] += W - sum(wide)
        starts = [self.x0 + sum(wide[:i]) for i in range(len(wide))]
        if any(h for h, _ in cols):
            ws.set_row_pixels(r, 24)
            for (h, _), c, w in zip(cols, starts, wide):
                self.put(ws, r, c, r, c + w - 1, h, bold=True, font_size=9, font_color=t["head_text"],
                         bg_color=t["head_fill"], bottom=2, bottom_color=t["accent"])
            r += 1
        for row in rows:
            lines = 1
            for j, (cell, c, w) in enumerate(zip(row, starts, wide)):
                text, p = cell if isinstance(cell, tuple) else (cell, {})
                p, text = dict(p), self.words(text) if isinstance(text, str) else text
                url, formula = p.pop("url", None), p.pop("formula", None)
                if url:
                    formula = f"=HYPERLINK(\"{url}\",\"{text}\")"
                    p = {"font_color": t["accent"], "bold": True, **p}
                lines = max(lines, math.ceil(len(str(text)) * 6.1 / (w * CELL - 8)))
                self.put(ws, r, c, r, c + w - 1, text, formula, **{
                    "font_color": t["text"] if j == 0 else t["body"], "bold": j == 0,
                    "bg_color": t["surface"], "bottom": 1, "bottom_color": t["border"],
                    "text_wrap": True, "align": "left", **p})
            ws.set_row_pixels(r, 8 + 16 * lines)
            r += 1
        return r

    def finish(self, ws, r):
        ws.fit_to_pages(1, 0)
        ws.print_area(0, 0, r, self.x0 * 2 + self.W - 1)

    # ---- Audit Info
    @staticmethod
    def info_rows():
        return {k: 7 + i for i, (k, *_) in enumerate(INFO)}

    def audit_info(self):
        t, R, V, x0 = self.t, self.ref, self.val, self.x0
        ws = self.canvas("Audit Info", "What was audited, by whom, and how it has changed")
        end, demo = x0 + self.W - 1, DEMO_INFO if self.demo else {}
        ws.set_row_pixels(5, 26)
        ws.set_row_pixels(6, 20)
        self.put(ws, 5, x0, 5, end, "About this audit", bold=True, font_size=14)
        self.put(ws, 6, x0, 6, end, self.words("Fill in the orange boxes. Organization and pipeline "
                 "appear at the top right of every tab but Controls."), font_size=9, font_color=t["muted"])
        box = {"font_color": t["text"], "bg_color": t["input_fill"], "border": 1,
               "border_color": t["border"], "text_wrap": True, "align": "left"}
        for (k, label, hint, kind), r in zip(INFO, self.info_rows().values()):
            ws.set_row_pixels(r, 42 if kind == "long" else 24)
            self.put(ws, r, x0, r, x0 + INFO_LABEL, label, bold=True, bg_color=t["surface"],
                     bottom=1, bottom_color=t["border"])
            a, b = x0 + INFO_LABEL + 1, x0 + INFO_LABEL + 32
            self.put(ws, r, a, r, b, demo.get(k, ""), num_format="yyyy-mm-dd" if kind == "date"
                     else "@", **box)
            self.put(ws, r, b + 1, r, end, "  " + hint, font_size=9, font_color=t["muted"],
                     text_wrap=True)
            if kind == "level":
                ws.data_validation(r, a, r, a, {"validate": "list",
                                                "source": [f"Level {l}" for l in LEVELS]})
            if kind == "date":
                ws.data_validation(r, a, r, a, {"validate": "date", "criteria": ">=",
                                                "value": date(2000, 1, 1)})
        r = self.section(ws, 7 + len(INFO), "History", "Each time you finish a review, type today's "
                         "numbers into the next empty row. The chart draws itself.")
        heads = [("Date", 7), ("Level", 5), ("Aligned", 5), ("Proven", 5), ("Still open", 6),
                 ("Note", self.W - 28 - 25)]
        fmts = ["yyyy-mm-dd", "0", "0%", "0%", "0", "@"]
        spans, c = [], x0
        ws.set_row_pixels(r, 24)
        for h, w in heads:
            self.put(ws, r, c, r, c + w - 1, h, bold=True, font_size=9, font_color=t["head_text"],
                     bg_color=t["head_fill"], bottom=2, bottom_color=t["accent"], align="left")
            spans.append((c, c + w - 1))
            c += w
        scope = V["total"] - V["na"]
        now = [(serial(BUILD_DATE), f"={R['asof']}"), (V["level"], f"={R['level']}"),
               (V["aligned"] / scope if scope else 0,
                f"=IF({R['total']}={R['na']},0,{R['aligned']}/({R['total']}-{R['na']}))"),
               (V["proven"] / V["aligned"] if V["aligned"] else 0,
                f"=IF({R['aligned']}=0,0,{R['proven']}/{R['aligned']})"),
               (V["total"] - V["closed"], f"={R['total']}-{R['closed']}"),
               ("Today, live. Copy these numbers.", None)]
        ws.set_row_pixels(r + 1, 24)
        for (a, b), (v, f), nf in zip(spans, now, fmts):
            self.put(ws, r + 1, a, r + 1, b, v, f, num_format=nf, bold=True, align="left",
                     font_color=t["accent"], bg_color=t["surface"], bottom=1,
                     bottom_color=t["border"])
        rows = DEMO_HISTORY if self.demo else []
        h0 = r + 2
        for i in range(HISTORY_ROWS):
            ws.set_row_pixels(h0 + i, 22)
            row = rows[i] if i < len(rows) else [""] * len(spans)
            for (a, b), v, nf in zip(spans, row, fmts):
                self.put(ws, h0 + i, a, h0 + i, b, v, num_format=nf, **box)
        h1 = h0 + HISTORY_ROWS - 1
        rule = lambda j, o: ws.data_validation(h0, spans[j][0], h1, spans[j][0], o)
        rule(0, {"validate": "date", "criteria": ">=", "value": date(2000, 1, 1)})
        rule(1, {"validate": "integer", "criteria": "between", "minimum": 0, "maximum": len(LEVELS)})
        for j in (2, 3):
            rule(j, {"validate": "decimal", "criteria": "between", "minimum": 0, "maximum": 1,
                     "error_message": "Enter a percentage from 0% to 100%."})
        ch = self.wb.add_chart({"type": "line"})
        for j, role in ((2, "met"), (3, "proof")):
            cc = spans[j][0]
            ch.add_series({"name": heads[j][0], "categories": ["Audit Info", h0, x0, h1, x0],
                           "values": ["Audit Info", h0, cc, h1, cc],
                           "line": {"color": t[role], "width": 2.25},
                           "marker": {"type": "circle", "size": 7, "fill": {"color": t[role]},
                                      "border": {"color": t["surface"]}}})
        font = {"name": FONT, "size": 9, "color": t["muted"]}
        ch.set_chartarea({"border": {"color": t["border"]}, "fill": {"color": t["surface"]}})
        ch.set_plotarea({"fill": {"color": t["surface"]}})
        ch.set_title({"none": True})
        ch.set_legend({"position": "top", "font": font})
        ch.set_x_axis({"num_font": font, "text_axis": True, "num_format": "yyyy-mm",
                       "line": {"color": t["border"]}})
        ch.set_y_axis({"min": 0, "max": 1, "major_unit": .25, "num_format": "0%", "num_font": font,
                       "line": {"none": True},
                       "major_gridlines": {"visible": True, "line": {"color": t["border"],
                                                                     "width": .75}}})
        ch.show_blanks_as("gap")
        ch.set_size({"width": 24 * CELL, "height": 48 + 22 * HISTORY_ROWS})
        ws.insert_chart(r, end - 23, ch, {"object_position": 1, "description":
                                          "Aligned and proven percentages at each review"})
        self.finish(ws, h1 + 1)

    # ---- Legend
    def legend(self):
        ws, t, cs = self.canvas("Legend", "What the IDs, columns, colors and codes mean"), self.t, self.cs
        ex = cs[self.pick]
        r = self.section(ws, 4, "Tabs")
        r = self.table(ws, r, [("Tab", 12), ("What it is for", 41), ("Edit it?", 18)],
                       [[a, b.format(n=len(cs)), c] for a, b, c in TABS])
        r = self.section(ws, r, "How to read an ID", "In findings and tickets, cite the version too: "
                         f"v{VERSION}-{ex['id']}")
        r = self.table(ws, r, [("Part", 12), ("What it is", 16), ("In this example", 43)], [
            [(ex["cat"], {"font_name": MONO}), "Stage", ex["stage"]],
            [(ex["sub"], {"font_name": MONO}), "Sub-category", ex["subname"]],
            [(ex["id"], {"font_name": MONO}), "Control", ex["name"]]])
        r = self.section(ws, r, "Maturity levels", "Levels build on each other. Level 2 includes "
                         "Level 1, and Level 3 includes both.")
        r = self.table(ws, r, [("Level", 12), ("Name", 10), ("What it means", 24),
                               ("Who it is for", 18), ("Controls", 7)], [
            [(f"Level {l}", {"font_color": t[f"level{l}"]}), LEVEL_NAMES[l], *LEVEL_TEXT[l],
             str(self.n(level=l))] for l in LEVELS])
        r = self.section(ws, r, "Stages", "CI and CD mark the stages that usually map to that tooling.")
        r = self.table(ws, r, [("Stage", 12), ("Covers", 52), ("Controls", 7)], [
            [name, STAGE_TEXT.get(next(c["cat"] for c in cs if c["stage"] == name), ""),
             str(self.n(s=i))] for i, name in enumerate(self.stages, 1)])
        r = self.section(ws, r, "Status", "Pick these from the list on the Controls tab.")
        r = self.table(ws, r, [("Status", 17), ("What it means", 41), ("Counts as", 13)], [
            [(s, {"font_color": t[STATUS_ROLE[s]],
                  "bg_color": mix(t[STATUS_ROLE[s]], t["surface"], .15)}), *STATUS_TEXT[s]]
            for s in STATUSES])
        r = self.section(ws, r, "Dots and colors")
        r = self.table(ws, r, [("Mark", 7), ("What it means", 64)], [
            [(a, {"font_color": t[role], "font_size": 12, "align": "center"}), b]
            for a, role, b in MARKS])
        r = self.section(ws, r, "How the numbers work")
        r = self.table(ws, r, [("Number", 12), ("How it is counted", 59)], [list(x) for x in SCORES])
        r = self.section(ws, r, "Missing, on the Gaps tab")
        r = self.table(ws, r, [("Word", 12), ("What to do", 59)], [list(x) for x in GAP_WORDS])
        r = self.section(ws, r, "Columns on the Controls tab", "Blue headers come from the standard. "
                         "Orange headers are yours to fill in.")
        r = self.table(ws, r, [("Column", 14), ("What it holds", 45), ("Edit it?", 12)], [
            [(h, {"font_color": t["input_text"]} if h in AUDIT_HEADERS else {}), COLUMN_TEXT[h],
             "Yes" if h in AUDIT_HEADERS else "No"] for h in self.control_headers()])
        tags = {}
        for c in cs:
            for tag in c["tags"].split(";"):
                if tag.strip():
                    tags[tag.strip()] = tags.get(tag.strip(), 0) + 1
        r = self.section(ws, r, "Tags", "The tag list is official. These descriptions are this "
                         "workbook's own, written from the controls that carry each tag.")
        r = self.table(ws, r, [("Tag", 14), ("What it covers", 50), ("Controls", 7)], [
            [(k, {"font_name": MONO}), TAG_TEXT.get(k, ""), str(tags[k])] for k in sorted(tags)])
        r = self.section(ws, r, "OWASP CI/CD Top 10 codes", "Links are on the Resources tab.")
        r = self.table(ws, r, [("Code", 12), ("Official name", 34), ("Name on Maturity Map", 18),
                               ("Controls", 7)], [
            [(f"CICD-SEC-{k}", {"font_name": MONO}), RISKS[k][1] if k in RISKS else "",
             self.risk_name(k), str(self.val[f"r{k}tot"])] for k in self.risks])
        fam = sorted({x.strip()[:2] for c in cs for x in c["nist"].split(";") if x.strip()})
        r = self.section(ws, r, "NIST SP 800-53 families", "The letters at the start of each code. A "
                         "number in parentheses, as in SI-7(6), is a control enhancement.")
        r = self.table(ws, r, [("Family", 12), ("Name", 59)], [
            [(k, {"font_name": MONO}), NIST_FAMILIES.get(k, "")] for k in fam])
        grp = sorted({x.strip()[:2] for c in cs for x in c["ssdf"].split(";") if x.strip()})
        r = self.section(ws, r, "NIST SSDF practice groups")
        r = self.table(ws, r, [("Group", 12), ("Name", 59)], [
            [(k, {"font_name": MONO}), SSDF_GROUPS.get(k, "")] for k in grp])
        self.finish(ws, r)

    @staticmethod
    def risk_name(k):
        return RISKS[k][0] if k in RISKS else ""

    # ---- Resources
    def resources(self):
        ws, t = self.canvas("Resources", "The standard, the frameworks it maps to, and further reading"), self.t
        r = 4
        for title, sub, rows in RESOURCES:
            r = self.section(ws, r, title, sub)
            r = self.table(ws, r, [("Link", 18), ("What it is", 30), ("Address", 23)], [
                [(a, {"url": u}), b, (u.split("//", 1)[1], {"font_size": 8, "font_name": MONO,
                                                           "font_color": t["muted"]})]
                for a, u, b in rows])
        r = self.section(ws, r, "OWASP CI/CD Top 10, risk by risk")
        r = self.table(ws, r, [("Code", 9), ("Link", 31), ("Address", 31)], [
            [(f"CICD-SEC-{k}", {"font_name": MONO}), (RISKS[k][1], {"url": RISK_BASE + RISKS[k][2]}),
             ((RISK_BASE + RISKS[k][2]).split("//", 1)[1],
              {"font_size": 8, "font_name": MONO, "font_color": t["muted"]})]
            for k in self.risks if k in RISKS])
        ws.set_row_pixels(r, 24)
        self.put(ws, r, self.x0, r, self.x0 + self.W - 1, f"Links last checked {LINKS_CHECKED}.",
                 font_size=9, font_color=t["muted"])
        self.finish(ws, r + 1)

    # ---- Start Here
    def start(self):
        t, R, V, x0, W = self.t, self.ref, self.val, self.x0, self.W
        ws = self.canvas("Start Here", "Check your software pipeline against the "
                         f"{len(self.cs)} controls in OWASP SPVS", cover=True)
        end, N, r = x0 + W - 1, len(self.cs), 5
        sf = {"bg_color": t["surface"]}
        top = {"top": 1, "top_color": t["border"], **sf}
        bot = {"bottom": 1, "bottom_color": t["border"], **sf}
        if self.demo:
            ws.set_row_pixels(r, 24)
            self.put(ws, r, x0, r, end, "SAMPLE FILE. Every name, status, ticket, date and score in "
                     "this copy is made up.", bold=True, font_color=t["bad"])
            r += 1
        link = lambda tab, text: f"=HYPERLINK(\"#'{tab}'!A1\",\"{text}\")"

        def split(n):
            """n equal panels across the page, as (first, last) columns."""
            w = (W - (n - 1)) // n
            return [(x0 + i * (w + 1), end if i == n - 1 else x0 + i * (w + 1) + w - 1)
                    for i in range(n)]

        def title(text, sub):
            self.put(ws, r, x0, r, x0 + 15, text, bold=True, font_size=14)
            self.put(ws, r, x0 + 16, r, end, self.words(sub), font_size=9, font_color=t["muted"])

        # Three steps
        for i, h in enumerate((30, 30, 40, 24, 14)):
            ws.set_row_pixels(r + i, h)
        title("Start here", "Only the orange cells are yours to fill in. Everything else updates "
              "by itself.")
        for i, ((a, b), (tab, name, text)) in enumerate(zip(split(len(STEPS)), STEPS), 1):
            self.panel(ws, r + 1, a, r + 3, b)
            self.put(ws, r + 1, a, r + 3, a + 3, str(i), bold=True, font_size=32, align="center",
                     font_color=t["head_text"], bg_color=t["head_fill"])
            self.put(ws, r + 1, a + 4, r + 1, b, "  " + name, bold=True, font_size=12,
                     right=1, right_color=t["border"], **top)
            self.put(ws, r + 2, a + 4, r + 2, b, self.words(text), text_wrap=True, valign="top",
                     font_color=t["body"], font_size=9, indent=1, align="left", right=1,
                     right_color=t["border"], **sf)
            self.put(ws, r + 3, a + 4, r + 3, b, f"  Open {tab} \u2192", link(tab, f"  Open {tab} \u2192"),
                     bold=True, font_color=t["accent"], right=1, right_color=t["border"], **bot)
        r += 5

        # Stage strip
        for i, h in enumerate((30, 24, 34, 20, 22, 14)):
            ws.set_row_pixels(r + i, h)
        title("Where you stand", "How much of each stage is closed, across all three levels.")
        boxes = split(len(self.stages))
        for s, (a, b) in enumerate(boxes, 1):
            tot, cl = self.n(s=s), self.n(s=s, state=2)
            ft = "(" + "+".join(R[f"b{s}{l}tot"] for l in LEVELS) + ")"
            fc = "(" + "+".join(R[f"b{s}{l}closed"] for l in LEVELS) + ")"
            self.panel(ws, r + 1, a, r + 4, b)
            for i, (v, f, p) in enumerate((
                    (self.short[s - 1], None, {"bold": True, "font_size": 11, **top}),
                    (cl / tot if tot else 0, f"=IF({ft}=0,0,{fc}/{ft})",
                     {"bold": True, "font_size": 22, "num_format": "0%", "font_color": t["level1"],
                      **sf}))):
                self.put(ws, r + 1 + i, a + 1, r + 1 + i, b - 1, v, f, align="left", **p)
            self.meter(ws, r + 3, a + 1, r + 3, b - 1, fc, ft, cl, tot, "met", align="left", **sf)
            self.put(ws, r + 4, a + 1, r + 4, b - 1, f"{cl} of {tot} closed",
                     f"={fc}&\" of \"&{ft}&\" closed\"", font_size=9, font_color=t["muted"],
                     align="left", **bot)
            pct = xl_rowcol_to_cell(r + 2, a + 1, True, True)
            ws.conditional_format(r + 1, a, r + 4, b, {
                "type": "formula", "criteria": f"={pct}=1",
                "format": self.cf(bg_color=mix(t["met"], t["surface"], .15), font_color=t["met"])})
        r += 6

        # One card per tab, each with a live line
        scope = V["total"] - V["na"]
        pct = lambda a, b: (200 * a + b) // (2 * b) if b else 0      # rounds half up, as TEXT does
        fp = lambda a, b: f"TEXT(IF({b}=0,0,{a}/{b}),\"0%\")"
        work, top_l = V["work"], len(LEVELS)
        need = "CHOOSE(" + R["work"] + "," + ",".join(R[f"need{l}"] for l in LEVELS) + ",0)"
        tags = {x.strip() for c in self.cs for x in c["tags"].split(";") if x.strip()}
        links = sum(len(rows) for *_, rows in RESOURCES) + sum(k in RISKS for k in self.risks)
        live = {
            "Maturity Map": (f"Level {V['level']}, " + (f"{V[f'need{work}']} to go" if work <= top_l
                                                        else "all levels cleared"),
                             f"=\"Level \"&{R['level']}&IF({R['work']}>{top_l},\", all levels cleared\","
                             f"\", \"&{need}&\" to go\")", "level1"),
            "Dashboard": (f"{pct(V['aligned'], scope)}% aligned, {pct(V['proven'], V['aligned'])}% proven",
                          f"={fp(R['aligned'], '(' + R['total'] + '-' + R['na'] + ')')}&\" aligned, \"&"
                          f"{fp(R['proven'], R['aligned'])}&\" proven\"", "level1"),
            "Control Lookup": (f"Showing {self.cs[self.pick]['id']}",
                               f"=IF({R['pick']}=0,\"Pick an ID\",\"Showing \"&"
                               f"INDEX({self.E['Req ID']},{R['pick']}))", "level1"),
            "Gaps": (f"{V['gaps']} gaps, {V['gapnoowner']} with no owner",
                     f"={R['gaps']}&\" gaps, \"&{R['gapnoowner']}&\" with no owner\"", "partial"),
            CONTROLS: (f"{V['closed']} of {N} closed",
                       f"={R['closed']}&\" of \"&{R['total']}&\" closed\"", "met"),
            "Audit Info": (f"{V['filled']} of {len(INFO)} fields filled in",
                           f"={R['filled']}&\" of {len(INFO)} fields filled in\"", "met"),
            "Legend": (f"{len(tags)} tags, {len(self.risks)} risk codes", None, "muted"),
            "Resources": (f"{links} links", None, "muted")}
        ws.set_row_pixels(r, 30)
        title("Tabs", "Click a name to open it. The last line of each card is live.")
        r += 1
        for i, n in enumerate(self.visible[1:]):
            a, b = split(4)[i % 4]
            if i % 4 == 0:
                q = r + i // 4 * 4
                for k, h in enumerate((30, 36, 26, 10)):
                    ws.set_row_pixels(q + k, h)
            v, f, role = live[n]
            self.panel(ws, q, a, q + 2, b)
            for k, edge in enumerate((top, sf, bot)):
                ws.write_blank(q + k, a, None, self.fmt(left=5, left_color=t[role], **edge))
            self.put(ws, q, a + 1, q, b - 1, n, link(n, n), bold=True, font_size=13,
                     font_color=t["accent"], **top)
            self.put(ws, q + 1, a + 1, q + 1, b - 1, CARDS[n], text_wrap=True, valign="top",
                     font_size=9, font_color=t["body"], **sf)
            self.put(ws, q + 2, a + 1, q + 2, b - 1, v, f, bold=True, font_color=t[role], **bot)
        r = q + 3

        # Reference, then the small print
        r = self.section(ws, r, "Example of a filled-in row", "The five orange columns on Controls.")
        r = self.table(ws, r, [("Status", 11), ("Owner", 11), ("Evidence / Link", 18), ("Notes", 21),
                               ("Last Reviewed", 10)], [
            [(IMPLEMENTED, {"font_color": t["met"]}), "Platform team", "Ticket or document link",
             "Enforced for the whole organization.", (serial(BUILD_DATE),
                                                       {"num_format": "yyyy-mm-dd"})]])
        r = self.section(ws, r, "Settings", "The orange boxes at the top of the Dashboard.")
        r = self.table(ws, r, [("Setting", 14), ("What it changes", 57)], [list(x) for x in SETTINGS])
        for i, h in enumerate((14, 22)):
            ws.set_row_pixels(r + i, h)
        self.put(ws, r + 1, x0, r + 1, end - 24, "Community-maintained, unofficial self-assessment "
                 "tool. It is not an OWASP certification.", font_size=9, font_color=t["muted"])
        for (text, url, _), (a, b) in zip(RESOURCES[0][2][:2], ((end - 23, end - 12), (end - 11, end))):
            self.put(ws, r + 1, a, r + 1, b, text, f"=HYPERLINK(\"{url}\",\"{text}\")", bold=True,
                     font_size=9, font_color=t["accent"], align="right")
        self.finish(ws, r + 2)
        ws.fit_to_pages(1, 1)


# header, data key, width, folded away by default
COLUMNS = [
    ("Req ID", "id", 11, False), ("Requirement Name", "name", 30, False),
    ("Requirement", "desc", 58, False), ("Stage", "stage", 15, False),
    ("Sub-Category", "subname", 25, False), ("Maturity Level", "level", 11, False),
    ("Tags", "tags", 24, True), ("NIST 800-53", "nist", 19, True),
    ("NIST SSDF", "ssdf", 17, True), ("OWASP CI/CD Top 10", "risk", 22, True),
    ("Category ID", "cat", 12, True), ("Sub-Category ID", "sub", 14, True),
    ("Source Version", "ver", 12, True), ("Source Req ID", "src", 13, True),
]


# ------------------------------------------------------------------ reference text
# Words for the Start Here, Audit Info, Legend and Resources tabs. No control text here.
INFO_LABEL = 13                      # label width on Audit Info, in grid columns
INFO = [  # key, label, hint, kind
    ("org", "Organization", "Company or business unit", "text"),
    ("pipeline", "Pipeline in scope", "The product or pipeline being audited", "text"),
    ("systems", "Systems covered", "Repositories, CI/CD platform, registries, deployment targets",
     "long"),
    ("excluded", "Out of scope", "What you left out, and why", "long"),
    ("target", "Target level", "Limits the Gaps tab to this level and below", "level"),
    ("assessor", "Assessed by", "Name and team", "text"),
    ("start", "Start date", "", "date"), ("end", "End date", "", "date"),
    ("approver", "Approved by", "The person accountable for the result", "text"),
    ("approved", "Approval date", "", "date"),
    ("summary", "Conclusion", "Two or three sentences for someone who reads nothing else", "long"),
]
DEMO_INFO = {
    "org": "Example Corp", "pipeline": "Payments API pipeline",
    "systems": "12 repositories, the CI platform, the container registry and the production cluster",
    "excluded": "Mobile apps. They use a separate pipeline with its own audit.",
    "target": "Level 2", "assessor": "Sample Assessor, AppSec",
    "start": serial(date(2026, 11, 2)), "end": serial(date(2026, 11, 17)),
    "approver": "Sample Approver, Engineering",
    "summary": "Sample: Level 1 is close. Most closed controls still lack full proof, so collect "
               "evidence before the next review."}
DEMO_HISTORY = [
    [serial(date(2026, 2, 16)), 0, .12, .04, 262, "First pass"],
    [serial(date(2026, 5, 18)), 0, .21, .09, 236, "Branch protection rolled out"],
    [serial(date(2026, 8, 17)), 0, .34, .18, 197, "Secrets moved to a vault"]]

LEVEL_TEXT = {
    1: ("Baseline pipeline hygiene that is simple to enforce", "Teams setting up the basics"),
    2: ("Adds automation, monitoring and evidence of enforcement", "Most organizations"),
    3: ("Adds continuous verification and independent assurance", "Regulated or high-risk pipelines")}
STAGE_TEXT = {
    "V1": "Policy, risk, identity, training, endpoint and tool hardening, AI asset governance",
    "V2": "Secure coding, pre-commit scanning, credential hygiene, dependency screening",
    "V3": "Build environment, artifact integrity, SBOM and provenance, controls on AI agents",
    "V4": "Final assessments, change control, deployment, adversarial testing, AIBOM gates",
    "V5": "Access audit, patching, monitoring, incident response, agent observability"}
STATUS_TEXT = {
    NOT_STARTED: ("Not looked at yet. A blank cell counts the same way.", "Open"),
    IN_PROGRESS: ("Work is under way.", "Open"),
    IMPLEMENTED: ("The control is in place.", "Closed, aligned"),
    NOT_APPLICABLE: ("The control cannot apply, such as an IaC control where there is no "
                     "infrastructure code. Say why in Notes.", "Closed, out of scope"),
    COMPENSATING: ("You meet the intent another way. Explain how in Notes.", "Closed, aligned")}
MARKS = [
    (DOT, "met", "Closed control on the pipeline map and the Control Lookup"),
    (DOT, "partial", "Control in progress"),
    (RING, "notassessed", "Control not started, on the pipeline map"),
    (DOT, "track", "Control not started, on the Control Lookup"),
    (RING, "bad", "The control you picked on the Control Lookup"),
    ("\u25A0", "met", "Green box: every control in that stage and level is closed"),
    ("\u25A0", "input_text", "Orange box or orange header: yours to fill in"),
    ("\u25A0", "partial", "Amber cell on Controls: a closed control is missing an owner, evidence "
     "or a reason"),
    ("\u25A0", "proof", "Purple: proven")]
SCORES = [
    ("Closed", "Implemented, Compensating or Not Applicable."),
    ("Aligned", "Implemented plus Compensating, divided by every control that is not marked Not "
     "Applicable."),
    ("Level achieved", "A level clears when its aligned controls reach the Level clears at setting, "
     "100% by default. Level 2 also needs Level 1, and Level 3 needs both."),
    ("Proven", "An aligned control with an owner, evidence and a review inside the review window, "
     f"{DEFAULT_WINDOW} days by default. Shown as a share of aligned controls."),
    ("Assessed", "Every control with a status other than Not Started.")]
GAP_WORDS = [
    ("Close it", "The control is still open. Finish it and change the status."),
    ("Owner", "No one is named. Fill in Owner."),
    ("Evidence", "Marked as done with nothing to back it up. Add a link, ticket or document."),
    ("Review", "Last Reviewed is blank, in the future or older than the review window."),
    ("Reason", "Not Applicable or Compensating with an empty Notes cell. Explain the decision.")]
COLUMN_TEXT = {
    "Req ID": "The control's ID. See How to read an ID.",
    "Requirement Name": "Short title.", "Requirement": "The condition to verify.",
    "Stage": "Where in the pipeline it applies.", "Sub-Category": "The topic inside the stage.",
    "Maturity Level": "The lowest level that includes the control.",
    "Tags": "Topics, for filtering across stages. Folded away by default.",
    "NIST 800-53": "Matching NIST SP 800-53 controls. Folded away.",
    "NIST SSDF": "Matching SSDF tasks. Blank if none applies. Folded away.",
    "OWASP CI/CD Top 10": "Matching CI/CD risks. Blank if none applies. Folded away.",
    "Category ID": "Stage number. Folded away.", "Sub-Category ID": "Sub-category number. Folded away.",
    "Source Version": "The SPVS release the control first appeared in. Folded away.",
    "Source Req ID": "Its ID in that release. Blank if new in 2.0. Folded away.",
    "Status": "Where the control stands. Pick from the list.",
    "Owner": "The person or team accountable, not whoever filled in the row.",
    "Evidence / Link": "What proves it: a link, ticket or document. One line is enough.",
    "Notes": "Context. Required for Compensating and Not Applicable.",
    "Last Reviewed": "The date someone last checked it. It does not update by itself."}
TAG_TEXT = {
    "access-control": "Who or what can reach a system, and with which permissions",
    "ai": "Any AI system in or around the pipeline",
    "ai-agent": "AI agents that act on their own. These also carry the ai tag",
    "artifacts": "Build outputs: how they are stored, signed, versioned and released",
    "build": "Build servers, runners and the build process",
    "change-control": "Review and approval before a change goes through",
    "configuration": "Secure settings, hardening and keeping tools up to date",
    "dependencies": "Third-party and open source packages",
    "deployment": "Getting a release into production",
    "developer-tools": "IDEs, extensions and local tooling",
    "endpoint": "Developer laptops and workstations",
    "governance": "Policies, standards, exceptions and risk decisions",
    "identity": "Accounts for people and machines, and how they sign in",
    "incident-response": "Plans, playbooks and recovery when something goes wrong",
    "integrity": "Proof that code or an artifact was not tampered with",
    "inventory": "Knowing what exists: assets, tools, models and components",
    "logging": "Recording events and protecting those records",
    "monitoring": "Watching for problems and raising alerts",
    "network": "Network access, isolation and outbound traffic",
    "provenance": "Where something came from, including SBOM and AIBOM records",
    "secrets": "Credentials, tokens and keys",
    "security-scanner": "Automated scanning, and keeping the scanners current",
    "source-control": "Repositories, branches and commits",
    "testing": "Unit, integration, dynamic and adversarial tests"}
# Code: short name for Maturity Map, official name, page on owasp.org.
RISK_BASE = "https://owasp.org/www-project-top-10-ci-cd-security-risks/"
RISKS = {
    1: ("Flow control", "Insufficient Flow Control Mechanisms",
        "CICD-SEC-01-Insufficient-Flow-Control-Mechanisms"),
    2: ("Identity and access", "Inadequate Identity and Access Management",
        "CICD-SEC-02-Inadequate-Identity-And-Access-Management"),
    3: ("Dependency chain abuse", "Dependency Chain Abuse", "CICD-SEC-03-Dependency-Chain-Abuse"),
    4: ("Poisoned pipeline execution", "Poisoned Pipeline Execution (PPE)",
        "CICD-SEC-04-Poisoned-Pipeline-Execution"),
    5: ("Pipeline access controls", "Insufficient PBAC (Pipeline-Based Access Controls)",
        "CICD-SEC-05-Insufficient-PBAC"),
    6: ("Credential hygiene", "Insufficient Credential Hygiene",
        "CICD-SEC-06-Insufficient-Credential-Hygiene"),
    7: ("System configuration", "Insecure System Configuration",
        "CICD-SEC-07-Insecure-System-Configuration"),
    8: ("Third-party services", "Ungoverned Usage of 3rd Party Services",
        "CICD-SEC-08-Ungoverned-Usage-of-3rd-Party-Services"),
    9: ("Artifact integrity", "Improper Artifact Integrity Validation",
        "CICD-SEC-09-Improper-Artifact-Integrity-Validation"),
    10: ("Logging and visibility", "Insufficient Logging and Visibility",
         "CICD-SEC-10-Insufficient-Logging-And-Visibility")}
NIST_FAMILIES = {
    "AC": "Access Control", "AT": "Awareness and Training", "AU": "Audit and Accountability",
    "CA": "Assessment, Authorization, and Monitoring", "CM": "Configuration Management",
    "CP": "Contingency Planning", "IA": "Identification and Authentication",
    "IR": "Incident Response", "PL": "Planning", "RA": "Risk Assessment",
    "SA": "System and Services Acquisition", "SC": "System and Communications Protection",
    "SI": "System and Information Integrity", "SR": "Supply Chain Risk Management"}
SSDF_GROUPS = {"PO": "Prepare the Organization", "PS": "Protect the Software",
               "PW": "Produce Well-Secured Software", "RV": "Respond to Vulnerabilities"}
LINKS_CHECKED = "2027-01-01"
REPO = "https://github.com/OWASP/www-project-spvs"
RESOURCES = [
    ("SPVS", "Official project pages. SPVS is licensed under CC BY-SA 4.0.", [
        ("OWASP project page", "https://owasp.org/projects/secure-pipeline-verification-standard-spvs",
         "The official home of SPVS"),
        ("GitHub repository", REPO, "The standard, its history and the README"),
        ("2.0 requirements (CSV)", f"{REPO}/blob/main/2.0/OWASP_SPVS_2.0_-en_Requirements.csv",
         "The file this workbook is built from"),
        ("How to Use SPVS", f"{REPO}/blob/main/2.0/OWASP_SPVS_How_To_Use_SPVS.md",
         "Adoption guide, including how to pick a level"),
        ("Categories Overview", f"{REPO}/blob/main/2.0/OWASP_SPVS_Categories_Overview.md",
         "Every stage, sub-category and CSV column explained"),
        ("2.0 release notes", f"{REPO}/blob/main/2.0/OWASP_SPVS-2.0-Release_Notes.md",
         "What changed from 1.0, 1.5 and 1.6"),
        ("SPVS and other frameworks", f"{REPO}/blob/main/docs/comparison.md",
         "How it fits with SLSA, S2C2F, SCVS, SCITT and C-SCRM"),
        ("Report a problem", f"{REPO}/issues", "Wrong, unclear or missing control"),
        ("Propose a control", f"{REPO}/tree/main/community-controls", "Where new controls start"),
        ("OWASP Slack, #owasp-spvs", "https://owasp.slack.com/archives/C0AQW879656",
         "Ask the project team. New here? Get an invite at owasp.org/slack/invite")]),
    ("Frameworks mapped in this workbook", "These match the three mapping columns on Controls.", [
        ("OWASP Top 10 CI/CD Security Risks", RISK_BASE, "The CICD-SEC codes"),
        ("NIST SP 800-53 Rev. 5", "https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final",
         "Security and privacy controls. SPVS maps to Release 5.2.0"),
        ("SP 800-53 control browser",
         "https://csrc.nist.gov/projects/cprt/catalog#/cprt/framework/version/SP_800_53_5_2_0/home",
         "Look up a code such as SI-7(6)"),
        ("NIST SP 800-218, SSDF 1.1", "https://csrc.nist.gov/pubs/sp/800/218/final",
         "Secure software development practices"),
        ("SSDF practices (Excel)", "https://csrc.nist.gov/files/pubs/sp/800/218/final/docs/"
         "nist.sp.800-218.ssdf-table.xlsx", "Look up a code such as PO.5.1")]),
    ("Related standards and guides", "Useful next to SPVS. Not mapped here.", [
        ("OWASP CI/CD Security Cheat Sheet",
         "https://cheatsheetseries.owasp.org/cheatsheets/CI_CD_Security_Cheat_Sheet.html",
         "Practical steps for hardening a pipeline"),
        ("SLSA 1.2", "https://slsa.dev/spec/v1.2/", "Levels for build and source integrity"),
        ("S2C2F", "https://github.com/ossf/s2c2f", "Consuming open source packages safely"),
        ("OWASP SCVS", "https://scvs.owasp.org/", "Verifying software components and SBOMs"),
        ("OWASP ASVS", "https://asvs.owasp.org/", "The application itself. SPVS covers the pipeline"),
        ("NIST SP 800-161 Rev. 1", "https://csrc.nist.gov/pubs/sp/800/161/r1/upd1/final",
         "Supply chain risk management for the whole organization"),
        ("OWASP Top 10 for Agentic Applications",
         "https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/",
         "Background for the controls tagged ai-agent")])]
STEPS = [  # tab to open, title, what to do
    ("Audit Info", "Say what you are auditing",
     "Fill in the pipeline, what is out of scope and the level you are aiming for."),
    (CONTROLS, "Work through the controls",
     "Set Status, then add an owner, evidence, notes and the review date. Start with Level 1."),
    ("Gaps", "Clear the gaps",
     "Chase what is missing by owner. Then record sign-off and today's numbers on Audit Info.")]
CARDS = {
    "Maturity Map": "The level you have reached and what is blocking the next one.",
    "Dashboard": "Counts by status, stage and level, and how much you can prove.",
    "Control Lookup": "Pick an ID to read the control in full and see where it sits.",
    "Gaps": "Everything still open or missing proof, with a count per owner.",
    CONTROLS: "The full list. This is where the audit work happens.",
    "Audit Info": "Scope, people, sign-off and the results of past reviews.",
    "Legend": "What every ID, column, color, tag and code means.",
    "Resources": "SPVS, NIST, the CI/CD Top 10 and further reading."}
TABS = [
    ("Start Here", "How to begin, and a live summary of every tab.", "No"),
    ("Maturity Map", "The level you have reached and what is blocking the next one. Always covers all "
     "{n} controls.", "No"),
    ("Dashboard", "The counts behind the level. Show limits it to AI or non-AI controls.",
     "Orange boxes only"),
    ("Control Lookup", "Pick an ID to read the control and see where it sits.", "The ID box only"),
    ("Gaps", "Open controls, and closed ones that are missing proof.", "Orange boxes only"),
    (CONTROLS, "All {n} controls. Tags, NIST, CI/CD Top 10 and source columns are folded away. Click "
     "the + above Status to open them.", "Orange columns only"),
    ("Audit Info", "Scope, people, sign-off and the history of past reviews.", "Yes"),
    ("Legend", "This page.", "No"),
    ("Resources", "Links to SPVS, the mapped frameworks and related guides.", "No")]
SETTINGS = [
    ("Show", "Limits the Dashboard to AI or non-AI controls. Other tabs are not affected."),
    ("Review window", "How many days a review stays current. Changes Proven and Gaps."),
    ("As of", "Leave blank to use today. Set it to the audit date to freeze an old audit."),
    ("Level clears at", "The share of in-scope controls needed to clear a level.")]


def find_csv():
    here = Path(__file__).resolve().parent
    spots = [
        # In this repository: src/ -> tool root -> toolkit/ -> repo root -> 2.0/.
        # The workbook is a projection of that file, which is why the tool
        # reads it in place rather than keeping its own copy.
        here.parent.parent.parent / VERSION / CSV_NAME,
        here / VERSION / CSV_NAME, here / CSV_NAME, here.parent / VERSION / CSV_NAME,
        Path.cwd() / VERSION / CSV_NAME, Path.cwd() / CSV_NAME,
    ]
    for p in spots:
        if p.is_file():
            return p
    raise FileNotFoundError(f"Cannot find {CSV_NAME}. Pass it with --csv.")


def main():
    ap = argparse.ArgumentParser(description="Build the SPVS audit workbook.")
    ap.add_argument("--csv", type=Path, help="requirements CSV (default: the repo's 2.0/ copy)")
    # The .xlsx files are this tool's entry points -- they belong at the tool
    # root, where someone double-clicks one, not inside src/ alongside the
    # script that builds them. Defaulting here rather than to the working
    # directory means the documented command works from the tool root.
    ap.add_argument("--out", type=Path, default=Path(__file__).resolve().parent.parent,
                    help="output folder (default: the tool root)")
    ap.add_argument("--demo", action="store_true", help="also build pre-filled sample workbooks")
    args = ap.parse_args()
    if xlsxwriter.__version__ != PINNED_XLSXWRITER:
        sys.exit(f"Needs XlsxWriter=={PINNED_XLSXWRITER}, found {xlsxwriter.__version__}")
    src = args.csv or find_csv()
    args.out.mkdir(parents=True, exist_ok=True)
    for demo in ([False, True] if args.demo else [False]):
        for theme in THEMES:
            controls = load_controls(src)
            if demo:
                fill_demo(controls)
            name = f"SPVS_{VERSION}_Audit_Workbook_{'Sample_' if demo else ''}{theme.title()}.xlsx"
            Book(args.out / name, controls, theme, demo)
            print(args.out / name)


if __name__ == "__main__":
    main()
