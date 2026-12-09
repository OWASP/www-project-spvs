/**
 * Read a named sheet out of an .xlsx as rows of strings. No dependencies.
 *
 * Only the parts a spreadsheet of text needs: the workbook part (to find
 * the sheet by name), its relationships (to resolve the sheet's file),
 * the shared string table, and the sheet itself. Formatting, formulas,
 * charts and styles are ignored -- for a value we want the cached result,
 * not the formula that produced it.
 *
 * XML is parsed with the platform's own DOMParser rather than a library.
 * DOMParser does not resolve external entities, so an uploaded file
 * cannot use XXE to reach the filesystem or the network.
 */

import { ZipArchive, ZipError } from "./zip";

export class XlsxError extends Error {
  constructor(message: string) {
    super(message);
    this.name = "XlsxError";
  }
}

/**
 * Excel's real ceiling is column XFD (16384, 1-indexed). A cell reference
 * claiming more is not something any spreadsheet application could have
 * produced -- reject it before it is used to pad `row` out to that index,
 * which would otherwise try to grow an array by however large a number an
 * attacker cares to spell out in uppercase letters.
 */
const MAX_COLUMN_INDEX = 16383;

export interface SheetTable {
  sheetName: string;
  /** Header row, trimmed. */
  headers: string[];
  /** Data rows, each aligned to `headers` by column index. */
  rows: string[][];
}

function parseXml(text: string, what: string): Document {
  const doc = new DOMParser().parseFromString(text, "application/xml");
  // DOMParser reports failures as a <parsererror> element rather than
  // throwing, so a malformed part would otherwise look like an empty one.
  if (doc.getElementsByTagName("parsererror").length > 0) {
    throw new XlsxError(`${what} is not valid XML`);
  }
  return doc;
}

/** "BC12" -> 54 (0-based column index). */
export function columnIndexFromRef(ref: string): number {
  let n = 0;
  for (const ch of ref) {
    const code = ch.charCodeAt(0);
    if (code < 65 || code > 90) break; // stop at the row digits
    n = n * 26 + (code - 64);
  }
  return n - 1;
}

/** The text of a shared-string <si>, concatenating its runs. */
function sharedStringText(si: Element): string {
  // A styled cell is split into <r><t> runs; concatenating them is what
  // reassembles "Not Applicable" from "Not " + "Applicable".
  const ts = si.getElementsByTagName("t");
  let out = "";
  for (let i = 0; i < ts.length; i++) out += ts[i]?.textContent ?? "";
  return out;
}

/**
 * Extract one sheet by name.
 *
 * @param data the raw .xlsx bytes
 * @param sheetName the tab name, e.g. "Controls"
 */
export async function readSheet(data: ArrayBuffer, sheetName: string): Promise<SheetTable> {
  let zip: ZipArchive;
  try {
    zip = ZipArchive.open(data);
    zip.assertSaneSize();
  } catch (err) {
    if (err instanceof ZipError) throw new XlsxError(`not a readable .xlsx file: ${err.message}`);
    throw err;
  }

  if (!zip.has("xl/workbook.xml")) {
    throw new XlsxError("not an Excel workbook (no xl/workbook.xml inside)");
  }

  // --- find the sheet's part via workbook.xml + its .rels ----------------
  const wbDoc = parseXml(await zip.readText("xl/workbook.xml"), "xl/workbook.xml");
  const sheetEls = [...wbDoc.getElementsByTagName("sheet")];
  const names = sheetEls.map((s) => s.getAttribute("name") ?? "");
  const sheetEl = sheetEls.find((s) => s.getAttribute("name") === sheetName);
  if (!sheetEl) {
    throw new XlsxError(
      `workbook has no sheet named "${sheetName}". Sheets found: ${names.filter(Boolean).join(", ") || "none"}`,
    );
  }
  // r:id, read without a namespace lookup so it works regardless of the
  // prefix the producing application chose.
  const rid =
    sheetEl.getAttribute("r:id") ??
    sheetEl.getAttributeNS("http://schemas.openxmlformats.org/officeDocument/2006/relationships", "id");
  if (!rid) throw new XlsxError(`sheet "${sheetName}" has no relationship id`);

  const relsDoc = parseXml(await zip.readText("xl/_rels/workbook.xml.rels"), "workbook relationships");
  const rel = [...relsDoc.getElementsByTagName("Relationship")].find((r) => r.getAttribute("Id") === rid);
  const target = rel?.getAttribute("Target");
  if (!target) throw new XlsxError(`sheet "${sheetName}" relationship ${rid} does not resolve to a part`);

  const partName = target.startsWith("/")
    ? target.slice(1)
    : `xl/${target.replace(/^\.\//, "")}`;
  if (!zip.has(partName)) throw new XlsxError(`sheet part "${partName}" is missing from the archive`);

  // --- shared strings (optional: a sheet can be all inline strings) ------
  const shared: string[] = [];
  if (zip.has("xl/sharedStrings.xml")) {
    const ssDoc = parseXml(await zip.readText("xl/sharedStrings.xml"), "shared strings");
    const sis = ssDoc.getElementsByTagName("si");
    for (let i = 0; i < sis.length; i++) shared.push(sharedStringText(sis[i] as Element));
  }

  // --- the sheet ----------------------------------------------------------
  const sheetDoc = parseXml(await zip.readText(partName), `sheet "${sheetName}"`);
  const rowEls = sheetDoc.getElementsByTagName("row");

  const table: string[][] = [];
  for (let r = 0; r < rowEls.length; r++) {
    const rowEl = rowEls[r] as Element;
    const cells = rowEl.getElementsByTagName("c");
    const row: string[] = [];
    for (let c = 0; c < cells.length; c++) {
      const cell = cells[c] as Element;
      const ref = cell.getAttribute("r") ?? "";
      const col = ref ? columnIndexFromRef(ref) : row.length;
      if (col < 0 || col > MAX_COLUMN_INDEX) {
        throw new XlsxError(`sheet "${sheetName}" has a cell reference "${ref}" with an out-of-range column`);
      }
      const type = cell.getAttribute("t");

      let value = "";
      if (type === "s") {
        // Shared string: <v> holds an index into the table.
        const idx = Number(cell.getElementsByTagName("v")[0]?.textContent ?? "");
        value = Number.isInteger(idx) ? shared[idx] ?? "" : "";
      } else if (type === "inlineStr") {
        const is = cell.getElementsByTagName("is")[0];
        value = is ? sharedStringText(is) : "";
      } else {
        // Numbers, booleans and formula cells all expose their value in
        // <v>. For a formula we deliberately take the cached result.
        value = cell.getElementsByTagName("v")[0]?.textContent ?? "";
      }

      // Pad gaps: a sparse sheet omits empty cells entirely, so column
      // position has to come from the cell reference, not the loop index.
      while (row.length < col) row.push("");
      row[col] = value;
    }
    table.push(row);
  }

  // Drop leading blank rows, then take the first non-empty row as headers.
  const firstReal = table.findIndex((row) => row.some((cell) => cell.trim() !== ""));
  if (firstReal === -1) throw new XlsxError(`sheet "${sheetName}" is empty`);

  const headers = (table[firstReal] as string[]).map((h) => h.trim());
  const rows = table.slice(firstReal + 1).filter((row) => row.some((cell) => cell.trim() !== ""));

  return { sheetName, headers, rows };
}
