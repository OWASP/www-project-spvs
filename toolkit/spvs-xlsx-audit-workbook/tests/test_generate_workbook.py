"""Tests for generate_workbook.py.

These guard invariants, not appearance. The workbook is redesigned from time
to time; what must not change without someone noticing is:

  * the Controls sheet never carries a live formula (spreadsheet injection),
  * the Controls sheet is never protected (it silently breaks sorting),
  * the sheet name, column headers and Status values other tools read,
  * both themes are the same workbook in different colours.

Run from the tool root: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import csv
import re
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

TOOL_ROOT = Path(__file__).parent.parent
SRC = TOOL_ROOT / "src"
sys.path.insert(0, str(SRC))

import generate_workbook as gw  # noqa: E402

# The Controls sheet is an interface. spvs-webapp-visualizer imports a
# filled-in workbook by resolving the sheet by name and reading these
# headers by exact string; anything it cannot find, it cannot import.
CONTRACT_HEADERS = ["Req ID", "Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed"]

ALL_HEADERS = [
    "Req ID", "Requirement Name", "Requirement", "Stage", "Sub-Category",
    "Maturity Level", "Tags", "NIST 800-53", "NIST SSDF", "OWASP CI/CD Top 10",
    "Category ID", "Sub-Category ID", "Source Version", "Source Req ID",
    "Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed",
]


def _sheet_xml(xlsx_path: Path, sheet_name: str) -> str:
    """The XML of a sheet, found by name.

    Never index worksheets by position. A redesign moved Controls from
    sheet2.xml to sheet6.xml, and a positional lookup would have kept
    passing against whatever sheet happened to land in that slot. This
    resolves the name through workbook.xml and its relationships, which is
    also exactly what the visualizer's xlsx.ts does.
    """
    with zipfile.ZipFile(xlsx_path) as zf:
        book = zf.read("xl/workbook.xml").decode("utf-8")
        match = re.search(rf'<sheet name="{re.escape(sheet_name)}"[^>]*r:id="(rId\d+)"', book)
        if not match:
            raise AssertionError(f"no sheet named {sheet_name!r} in {xlsx_path.name}")
        rels = zf.read("xl/_rels/workbook.xml.rels").decode("utf-8")
        target = re.search(rf'Id="{match.group(1)}"[^>]*Target="([^"]+)"', rels).group(1)
        return zf.read("xl/" + target.lstrip("/")).decode("utf-8")


def _shared_strings(xlsx_path: Path) -> list[str]:
    with zipfile.ZipFile(xlsx_path) as zf:
        xml = zf.read("xl/sharedStrings.xml").decode("utf-8")
    # A styled cell is split into <r><t> runs; concatenating them is what
    # reassembles "Not Applicable" from "Not " + "Applicable".
    return ["".join(re.findall(r"<t[^>]*>(.*?)</t>", si, re.S))
            for si in re.findall(r"<si>(.*?)</si>", xml, re.S)]


def _header_row(xlsx_path: Path, sheet_name: str) -> list[str]:
    xml = _sheet_xml(xlsx_path, sheet_name)
    strings = _shared_strings(xlsx_path)
    row = re.search(r'<row r="1"[^>]*>(.*?)</row>', xml, re.S)
    if not row:
        raise AssertionError(f"{sheet_name} has no row 1")
    return [strings[int(i)] for i in re.findall(r'<c [^>]*t="s"[^>]*><v>(\d+)</v>', row.group(1))]


class WorkbookTests(unittest.TestCase):
    """Builds a real workbook once; the assertions read it back."""

    @classmethod
    def setUpClass(cls):
        import tempfile

        cls._dir = tempfile.mkdtemp()
        cls.csv = gw.find_csv()
        cls.controls = gw.load_controls(cls.csv)
        cls.light = Path(cls._dir) / "light.xlsx"
        cls.dark = Path(cls._dir) / "dark.xlsx"
        gw.Book(cls.light, gw.load_controls(cls.csv), "light", False)
        gw.Book(cls.dark, gw.load_controls(cls.csv), "dark", False)

    @classmethod
    def tearDownClass(cls):
        import shutil

        shutil.rmtree(cls._dir, ignore_errors=True)

    def test_builds_every_expected_sheet(self):
        self.assertEqual(len(self.controls), 291)
        for name in ("Start Here", "Maturity Map", "Dashboard", "Control Lookup",
                     "Gaps", "Controls", "Audit Info", "Legend", "Resources", "Engine"):
            _sheet_xml(self.light, name)  # raises if absent

    def test_controls_headers_schema_snapshot(self):
        self.assertEqual(_header_row(self.light, gw.CONTROLS), ALL_HEADERS)
        self.assertEqual(_header_row(self.dark, gw.CONTROLS), ALL_HEADERS)

    def test_controls_sheet_carries_the_import_contract(self):
        headers = _header_row(self.light, gw.CONTROLS)
        missing = [h for h in CONTRACT_HEADERS if h not in headers]
        self.assertEqual(missing, [], "spvs-webapp-visualizer reads these by exact name")

    def test_status_values_are_exactly_the_five(self):
        self.assertEqual(gw.STATUSES, [
            "Not Started", "In Progress", "Implemented",
            "Not Applicable", "N/A - Compensating Control",
        ])
        xml = _sheet_xml(self.light, gw.CONTROLS)
        dropdowns = re.findall(r"<formula1>\"([^\"]+)\"</formula1>", xml)
        self.assertIn(",".join(gw.STATUSES), dropdowns)

    def test_controls_sheet_has_no_protection(self):
        """Regression guard: sheet protection was removed because Excel cannot
        sort a range containing locked cells on a protected sheet, even with
        Sort explicitly allowed -- it silently broke the sortable table this
        tool promises. Don't reintroduce it.
        """
        self.assertNotIn("<sheetProtection", _sheet_xml(self.light, gw.CONTROLS))
        self.assertNotIn("<sheetProtection", _sheet_xml(self.dark, gw.CONTROLS))

    def test_last_reviewed_validation_uses_a_serial_not_a_formula_string(self):
        """Regression guard: a 'date' validation needs a serial number.
        A formula string like "=DATE(1900,1,1)" is written verbatim and Excel
        does not evaluate it for this validation type, so every real date
        entered gets rejected. Asserts the shape, not a particular range, so
        changing the accepted window doesn't require editing a test.
        """
        xml = _sheet_xml(self.light, gw.CONTROLS)
        date_dvs = re.findall(r'<dataValidation [^>]*type="date"[^>]*>(.*?)</dataValidation>', xml, re.S)
        self.assertTrue(date_dvs, "Last Reviewed should carry a date validation")
        for body in date_dvs:
            for bound in re.findall(r"<formula\d>([^<]*)</formula\d>", body):
                self.assertRegex(bound.strip(), r"^\d+(\.\d+)?$",
                                 "date validation bounds must be serial numbers")

    def test_sheets_are_resolved_by_name_not_position(self):
        """The helper has to do real work: Controls is no longer sheet2.xml,
        and a positional lookup would silently read the wrong sheet.
        """
        with zipfile.ZipFile(self.light) as zf:
            by_position = zf.read("xl/worksheets/sheet2.xml").decode("utf-8")
        self.assertNotEqual(by_position, _sheet_xml(self.light, gw.CONTROLS))


class InjectionTests(unittest.TestCase):
    def test_controls_sheet_has_no_formulas_from_hostile_csv(self):
        """Regression guard: the Controls sheet is built entirely from CSV text
        via write_string. If a future change routes that text through write()
        -- or through merge_range(), which calls write() internally -- a cell
        starting with '=', '+', '-' or '@' becomes a live formula: classic
        spreadsheet injection. A live formula anywhere on this sheet means
        that guarantee broke.
        """
        import tempfile

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))

        with gw.find_csv().open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.reader(fh)
            head = next(reader)
            rows = [r for r in reader if any(c.strip() for c in r)]

        def at(prefix):
            norm = [re.sub(r"\s+", " ", h).strip().lower() for h in head]
            return next(i for i, h in enumerate(norm) if h.startswith(prefix))

        rows[0][at("req_description")] = '=HYPERLINK("http://example.invalid","x")'
        rows[1][at("req_name")] = "+SUM(1,1)"
        rows[2][at("tags")] = "-2+3"
        rows[3][at("owasp_cicd")] = "@SUM(1,1)"

        hostile = tmp / "hostile.csv"
        with hostile.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(head)
            writer.writerows(rows)

        out = tmp / "hostile.xlsx"
        gw.Book(out, gw.load_controls(hostile), "light", False)

        xml = _sheet_xml(out, gw.CONTROLS)
        # "<formula>" from a conditional format contains neither of these, so
        # the guard stays specific to live cell formulas. Do not loosen to
        # "<f" -- that is the whole margin this test runs on.
        self.assertNotIn("<f>", xml)
        self.assertNotIn("<f ", xml)


class ThemeTests(unittest.TestCase):
    def test_every_theme_defines_every_role(self):
        """A role missing from one theme is a KeyError part-way through
        writing a file, which leaves a half-built workbook behind.
        """
        roles = {k for t in gw.THEMES.values() for k in t}
        for name, theme in gw.THEMES.items():
            self.assertEqual(set(theme), roles, f"{name} theme is missing a role")

    def test_unknown_theme_fails_loudly(self):
        """Silently falling back to a default would ship the wrong workbook."""
        with self.assertRaises(KeyError):
            gw.Book(Path("/dev/null"), [], "solarized", False)

    def test_themes_carry_identical_control_data(self):
        """The dark workbook must be the same standard, not a different or
        reordered one -- that is what another tool imports.

        Compares the Controls sheet's text rather than the whole shared
        string table: the two themes legitimately differ in prose elsewhere,
        because the onboarding text names the colour of the input cells
        ("the orange boxes" / "the yellow boxes").
        """
        import tempfile

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))
        csv_path = gw.find_csv()
        light, dark = tmp / "l.xlsx", tmp / "d.xlsx"
        gw.Book(light, gw.load_controls(csv_path), "light", False)
        gw.Book(dark, gw.load_controls(csv_path), "dark", False)

        def controls_text(path):
            xml = _sheet_xml(path, gw.CONTROLS)
            strings = _shared_strings(path)
            return [strings[int(i)]
                    for i in re.findall(r'<c [^>]*t="s"[^>]*><v>(\d+)</v>', xml)]

        light_text, dark_text = controls_text(light), controls_text(dark)
        self.assertEqual(light_text, dark_text)
        self.assertGreater(len(light_text), len(ALL_HEADERS),
                           "expected the control rows, not just the header")

        with zipfile.ZipFile(light) as zf:
            light_styles = zf.read("xl/styles.xml")
        with zipfile.ZipFile(dark) as zf:
            dark_styles = zf.read("xl/styles.xml")
        self.assertNotEqual(light_styles, dark_styles)

    def test_theme_prose_difference_is_only_the_input_colour(self):
        """The two themes name their input cells by colour, so a handful of
        strings differ. Pin that to the colour words: any *other* text
        drifting apart means the workbooks have stopped being the same
        document in two palettes.
        """
        import tempfile

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))
        csv_path = gw.find_csv()
        light, dark = tmp / "l.xlsx", tmp / "d.xlsx"
        gw.Book(light, gw.load_controls(csv_path), "light", False)
        gw.Book(dark, gw.load_controls(csv_path), "dark", False)

        def blank_colour(strings, word):
            # Case-insensitive: the word appears mid-sentence ("the orange
            # boxes") and title-cased as a label ("Orange boxes only").
            pattern = re.compile(re.escape(word), re.IGNORECASE)
            return [pattern.sub("<input>", s) for s in strings]

        self.assertEqual(
            blank_colour(_shared_strings(light), gw.THEMES["light"]["input_name"]),
            blank_colour(_shared_strings(dark), gw.THEMES["dark"]["input_name"]),
        )


class LoaderTests(unittest.TestCase):
    def test_rejects_a_control_without_exactly_one_maturity_level(self):
        import tempfile

        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__("shutil").rmtree(tmp, ignore_errors=True))

        with gw.find_csv().open(newline="", encoding="utf-8-sig") as fh:
            reader = csv.reader(fh)
            head = next(reader)
            rows = [r for r in reader if any(c.strip() for c in r)]

        norm = [re.sub(r"\s+", " ", h).strip().lower() for h in head]
        for n in gw.LEVELS:
            rows[0][next(i for i, h in enumerate(norm) if h.startswith(f"level {n}"))] = ""

        bad = tmp / "bad.csv"
        with bad.open("w", newline="", encoding="utf-8") as fh:
            writer = csv.writer(fh)
            writer.writerow(head)
            writer.writerows(rows)

        with self.assertRaises(ValueError):
            gw.load_controls(bad)


class CliTests(unittest.TestCase):
    def test_help_exits_zero_and_documents_the_flags(self):
        result = subprocess.run(
            [sys.executable, "src/generate_workbook.py", "--help"],
            cwd=TOOL_ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("--demo", result.stdout)
        self.assertIn("--csv", result.stdout)

    def test_pinned_xlsxwriter_matches_requirements(self):
        """The script refuses to run against any other version, so a bump in
        one place and not the other is an immediate hard failure.
        """
        req = (SRC / "requirements.txt").read_text()
        self.assertIn(f"XlsxWriter=={gw.PINNED_XLSXWRITER}", req)


if __name__ == "__main__":
    unittest.main()
