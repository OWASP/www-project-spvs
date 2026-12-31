/**
 * Builds a synthetic .xlsx in memory, for import tests.
 *
 * Writes STORED (uncompressed) zip entries, which keeps the helper small
 * and also exercises the reader's method-0 path. The deflate path is
 * covered by the tests that read the real committed workbook.
 */

const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let i = 0; i < 256; i++) {
    let c = i;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    t[i] = c >>> 0;
  }
  return t;
})();

function crc32(bytes: Uint8Array): number {
  let c = 0xffffffff;
  for (const b of bytes) c = (CRC_TABLE[(c ^ b) & 0xff] as number) ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

interface Part {
  name: string;
  bytes: Uint8Array;
}

function zip(parts: Part[]): ArrayBuffer {
  const chunks: Uint8Array[] = [];
  const central: Uint8Array[] = [];
  let offset = 0;

  for (const part of parts) {
    const nameBytes = new TextEncoder().encode(part.name);
    const crc = crc32(part.bytes);
    const size = part.bytes.length;

    const local = new Uint8Array(30 + nameBytes.length);
    const lv = new DataView(local.buffer);
    lv.setUint32(0, 0x04034b50, true);
    lv.setUint16(4, 20, true); // version needed
    lv.setUint16(6, 0, true); // flags
    lv.setUint16(8, 0, true); // method: stored
    lv.setUint32(14, crc, true);
    lv.setUint32(18, size, true);
    lv.setUint32(22, size, true);
    lv.setUint16(26, nameBytes.length, true);
    local.set(nameBytes, 30);

    chunks.push(local, part.bytes);

    const cd = new Uint8Array(46 + nameBytes.length);
    const cv = new DataView(cd.buffer);
    cv.setUint32(0, 0x02014b50, true);
    cv.setUint16(4, 20, true);
    cv.setUint16(6, 20, true);
    cv.setUint16(8, 0, true);
    cv.setUint16(10, 0, true);
    cv.setUint32(16, crc, true);
    cv.setUint32(20, size, true);
    cv.setUint32(24, size, true);
    cv.setUint16(28, nameBytes.length, true);
    cv.setUint32(42, offset, true);
    cd.set(nameBytes, 46);
    central.push(cd);

    offset += local.length + size;
  }

  const cdOffset = offset;
  const cdSize = central.reduce((n, c) => n + c.length, 0);
  const eocd = new Uint8Array(22);
  const ev = new DataView(eocd.buffer);
  ev.setUint32(0, 0x06054b50, true);
  ev.setUint16(8, parts.length, true);
  ev.setUint16(10, parts.length, true);
  ev.setUint32(12, cdSize, true);
  ev.setUint32(16, cdOffset, true);

  const all = [...chunks, ...central, eocd];
  const total = all.reduce((n, c) => n + c.length, 0);
  const out = new Uint8Array(total);
  let p = 0;
  for (const c of all) {
    out.set(c, p);
    p += c.length;
  }
  return out.buffer;
}

/**
 * Build a minimal workbook with one hand-written sheet XML, for tests that
 * need to control a cell's raw `r` reference directly (buildWorkbook always
 * computes it from the column loop, so it cannot express a malformed one).
 */
export function buildRawSheetWorkbook(sheetInnerXml: string): ArrayBuffer {
  const enc = (s: string): Uint8Array => new TextEncoder().encode(s);
  return zip([
    {
      name: "xl/workbook.xml",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">` +
          `<sheets><sheet name="Controls" sheetId="1" r:id="rId1"/></sheets></workbook>`,
      ),
    },
    {
      name: "xl/_rels/workbook.xml.rels",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">` +
          `<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`,
      ),
    },
    {
      name: "xl/worksheets/sheet1.xml",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">` +
          `<sheetData>${sheetInnerXml}</sheetData></worksheet>`,
      ),
    },
  ]);
}

const xmlEscape = (s: string): string =>
  s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");

/** Column index -> "A", "B", ... "AA". */
function colRef(i: number): string {
  let s = "";
  let n = i + 1;
  while (n > 0) {
    const r = (n - 1) % 26;
    s = String.fromCharCode(65 + r) + s;
    n = Math.floor((n - r) / 26);
  }
  return s;
}

/** Row tuples are [reqId, status, evidence?, notes?, owner?, reviewed?]. */
export type WorkbookRow = [string, string, string?, string?, string?, string?];

/**
 * Build a workbook whose Controls sheet mirrors the real generator's
 * 19 columns, so the importer is exercised against the same shape.
 */
export async function buildWorkbook(
  rows: WorkbookRow[],
  options: { reqName?: string; sheetName?: string } = {},
): Promise<ArrayBuffer> {
  const sheetName = options.sheetName ?? "Controls";
  const headers = [
    "Req ID", "Requirement Name", "Requirement", "Stage", "Sub-Category",
    "Maturity Level", "Tags", "NIST 800-53", "NIST SSDF", "OWASP CI/CD Top 10",
    "Category ID", "Sub-Category ID", "Source Version", "Source Req ID",
    "Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed",
  ];

  const cell = (ref: string, text: string): string =>
    text === "" ? "" : `<c r="${ref}" t="inlineStr"><is><t>${xmlEscape(text)}</t></is></c>`;

  const xmlRows: string[] = [
    `<row r="1">${headers.map((h, i) => cell(`${colRef(i)}1`, h)).join("")}</row>`,
  ];

  rows.forEach(([reqId, status, evidence = "", notes = "", owner = "", reviewed = ""], i) => {
    const r = i + 2;
    const values: string[] = new Array(headers.length).fill("");
    values[0] = reqId;
    values[1] = options.reqName ?? "Name";
    values[14] = status;
    values[15] = owner;
    values[16] = evidence;
    values[17] = notes;
    values[18] = reviewed;
    xmlRows.push(`<row r="${r}">${values.map((v, c) => cell(`${colRef(c)}${r}`, v)).join("")}</row>`);
  });

  const enc = (s: string): Uint8Array => new TextEncoder().encode(s);

  return zip([
    {
      name: "xl/workbook.xml",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><workbook xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">` +
          `<sheets><sheet name="${xmlEscape(sheetName)}" sheetId="1" r:id="rId1"/></sheets></workbook>`,
      ),
    },
    {
      name: "xl/_rels/workbook.xml.rels",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">` +
          `<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`,
      ),
    },
    {
      name: "xl/worksheets/sheet1.xml",
      bytes: enc(
        `<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">` +
          `<sheetData>${xmlRows.join("")}</sheetData></worksheet>`,
      ),
    },
  ]);
}
