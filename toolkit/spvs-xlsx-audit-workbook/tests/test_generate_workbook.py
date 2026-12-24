"""Smoke tests for generate_workbook.py: current CLI/file-format behavior,
plus a regression guard on the spreadsheet-formula-injection mitigation.

Run from the tool root: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import csv
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

TOOL_ROOT = Path(__file__).parent.parent
SRC = TOOL_ROOT / "src"
sys.path.insert(0, str(SRC))

import generate_workbook as gw  # noqa: E402


def _sheet_xml(xlsx_path: Path, sheet_filename: str) -> str:
    with zipfile.ZipFile(xlsx_path) as zf:
        return zf.read(f"xl/worksheets/{sheet_filename}").decode("utf-8")


def _workbook_xml(xlsx_path: Path) -> str:
    with zipfile.ZipFile(xlsx_path) as zf:
        return zf.read("xl/workbook.xml").decode("utf-8")


class BuildTests(unittest.TestCase):
    def test_build_writes_all_controls_and_expected_sheets(self):
        out = Path(self._tmp_dir()) / "out.xlsx"
        total = gw.build(out)

        self.assertEqual(total, 291)
        self.assertTrue(out.exists())
        self.assertTrue(zipfile.is_zipfile(out))

        workbook_xml = _workbook_xml(out)
        for sheet_name in ("Instructions", "Controls", "Dashboard"):
            self.assertIn(f'name="{sheet_name}"', workbook_xml)

    def test_demo_build_fills_audit_columns(self):
        out = Path(self._tmp_dir()) / "demo.xlsx"
        total = gw.build(out, demo=True)

        self.assertEqual(total, 291)
        controls_xml = _sheet_xml(out, "sheet2.xml")
        # DEMO_CYCLE always starts with "Implemented" for the first data row.
        self.assertIn("Implemented", controls_xml)

    def test_controls_sheet_has_no_formulas(self):
        """Regression guard: the Controls sheet is built entirely from CSV
        and demo text via write_string/write_number. If a future change
        reintroduces the generic write() for CSV-derived content, a cell
        starting with '=', '+', '-' or '@' would be promoted to a live
        formula -- classic spreadsheet/CSV injection. A live formula
        anywhere on this sheet means that guarantee broke.
        """
        tmp = Path(self._tmp_dir())
        out = tmp / "formula_check.xlsx"
        # The real CSV has no cell starting with = + - or @, so build from a
        # copy that does.
        with gw.SOURCE_CSV.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            fieldnames, rows = reader.fieldnames, list(reader)
        rows[0]["req_description"] = '=HYPERLINK("http://example.invalid","x")'
        rows[1]["req_name"] = "+SUM(1,1)"
        rows[2]["tags"] = "-2+3"
        rows[3]["OWASP_CICD_Top10"] = "@SUM(1,1)"
        hostile = tmp / "hostile.csv"
        with hostile.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)

        original_source = gw.SOURCE_CSV
        gw.SOURCE_CSV = hostile
        try:
            gw.build(out, demo=True)
        finally:
            gw.SOURCE_CSV = original_source

        controls_xml = _sheet_xml(out, "sheet2.xml")
        self.assertNotIn("<f>", controls_xml)
        self.assertNotIn("<f ", controls_xml)

    def test_last_reviewed_date_validation_uses_serial_numbers(self):
        """Regression guard: XlsxWriter needs a datetime.date (converted to
        a serial number) for a 'date'-type validation's minimum/maximum,
        not a formula string. A formula string like "=DATE(1900,1,1)" gets
        written verbatim and Excel does not evaluate it for this
        validation type, so every real date entered is rejected.
        """
        out = Path(self._tmp_dir()) / "dates.xlsx"
        gw.build(out)

        controls_xml = _sheet_xml(out, "sheet2.xml")
        self.assertIn("<formula1>1</formula1><formula2>109574</formula2>", controls_xml)

    def test_controls_sheet_has_no_protection(self):
        """Regression guard: sheet protection was removed because Excel
        cannot sort a range containing locked cells on a protected sheet,
        even with Sort explicitly allowed -- it silently broke the
        sortable table this tool promises. Don't reintroduce it.
        """
        out = Path(self._tmp_dir()) / "unprotected.xlsx"
        gw.build(out)

        controls_xml = _sheet_xml(out, "sheet2.xml")
        self.assertNotIn("<sheetProtection", controls_xml)

    def test_controls_headers_schema_snapshot(self):
        self.assertEqual(
            gw.CONTROLS_HEADERS,
            [
                "Req ID", "Requirement Name", "Requirement", "Stage", "Sub-Category",
                "Maturity Level", "Tags", "NIST 800-53", "NIST SSDF", "OWASP CI/CD Top 10",
                "Category ID", "Sub-Category ID", "Source Version", "Source Req ID",
                "Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed",
            ],
        )

    def test_load_controls_raises_on_missing_level_marker(self):
        tmp_csv = Path(self._tmp_dir()) / "bad.csv"
        fieldnames = [col for _, col, _, _ in gw.CONTROL_COLUMNS if col is not None]
        fieldnames += ["level 1", "level 2", "level 3"]
        with tmp_csv.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            row = {name: "x" for name in fieldnames}
            row["req_id"] = "SPVS-TEST-1"
            row["level 1"] = row["level 2"] = row["level 3"] = ""
            writer.writerow(row)

        original_source = gw.SOURCE_CSV
        gw.SOURCE_CSV = tmp_csv
        try:
            with self.assertRaises(ValueError):
                gw._load_controls()
        finally:
            gw.SOURCE_CSV = original_source

    def _tmp_dir(self) -> str:
        import tempfile

        d = tempfile.mkdtemp()
        self.addCleanup(lambda: __import__("shutil").rmtree(d, ignore_errors=True))
        return d


class CliTests(unittest.TestCase):
    def test_help_exits_zero_and_documents_demo_flag(self):
        result = subprocess.run(
            [sys.executable, "src/generate_workbook.py", "--help"],
            cwd=TOOL_ROOT,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("--demo", result.stdout)


if __name__ == "__main__":
    unittest.main()
