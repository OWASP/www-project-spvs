/**
 * A small, strict RFC 4180 CSV reader.
 *
 * Hand-written rather than pulled from npm because this is the one piece
 * of parsing the whole app has to be right about, and the format is
 * small enough to test exhaustively (see tests/csv.test.ts): quoted
 * commas, embedded newlines, doubled quotes, CRLF, BOM, trailing
 * newline, empty trailing field.
 *
 * It is deliberately not configurable. The standard ships one dialect;
 * options would only create ways to misread it.
 */

/**
 * Split CSV text into rows of raw string cells.
 *
 * Strips a UTF-8 BOM if present. The bundled file has none today, but a
 * round-trip through Excel adds one and would otherwise turn the first
 * header into "﻿category_id", silently breaking every lookup.
 */
export function parseCsv(text: string): string[][] {
  const src = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;

  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let inQuotes = false;
  let fieldWasQuoted = false;

  const endField = (): void => {
    row.push(field);
    field = "";
    fieldWasQuoted = false;
  };
  const endRow = (): void => {
    endField();
    rows.push(row);
    row = [];
  };

  for (let i = 0; i < src.length; i++) {
    const ch = src[i] as string;

    if (inQuotes) {
      if (ch === '"') {
        // A doubled quote inside a quoted field is one literal quote.
        if (src[i + 1] === '"') {
          field += '"';
          i++;
        } else {
          inQuotes = false;
        }
      } else {
        field += ch;
      }
      continue;
    }

    if (ch === '"' && field === "" && !fieldWasQuoted) {
      inQuotes = true;
      fieldWasQuoted = true;
    } else if (ch === ",") {
      endField();
    } else if (ch === "\n") {
      endRow();
    } else if (ch === "\r") {
      // CRLF: the \n does the work. A lone \r is also a row break.
      if (src[i + 1] === "\n") i++;
      endRow();
    } else {
      field += ch;
    }
  }

  // A file ending without a newline still has a final row; one ending
  // with a newline does not have a trailing empty row.
  if (field !== "" || row.length > 0) endRow();

  return rows;
}

/**
 * Parse CSV text into objects keyed by header name.
 *
 * Rows with a different cell count than the header are a signal the file
 * is malformed, so they are reported rather than padded or truncated.
 */
export function parseCsvObjects(text: string): {
  rows: Record<string, string>[];
  headers: string[];
  malformed: { row: number; cells: number }[];
} {
  const table = parseCsv(text);
  if (table.length === 0) return { rows: [], headers: [], malformed: [] };

  const headers = (table[0] as string[]).map((h) => h.trim());
  const rows: Record<string, string>[] = [];
  const malformed: { row: number; cells: number }[] = [];

  for (let r = 1; r < table.length; r++) {
    const cells = table[r] as string[];
    // Skip a blank line rather than reporting it as malformed.
    if (cells.length === 1 && cells[0] === "") continue;
    if (cells.length !== headers.length) {
      malformed.push({ row: r + 1, cells: cells.length });
      continue;
    }
    const obj: Record<string, string> = Object.create(null) as Record<string, string>;
    headers.forEach((h, i) => {
      obj[h] = cells[i] ?? "";
    });
    rows.push(obj);
  }

  return { rows, headers, malformed };
}
