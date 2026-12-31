/**
 * Workbook import, tested against the real .xlsx that
 * spvs-xlsx-audit-workbook produces -- not a hand-built fixture, so this
 * breaks if the two tools ever drift apart.
 *
 * Runs in jsdom because the reader uses DOMParser and DecompressionStream,
 * the same APIs it will use in the browser.
 */

import { beforeAll, describe, expect, it } from "vitest";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parseStandard } from "../app/data/parse";
import { readSheet, XlsxError, columnIndexFromRef } from "../app/data/xlsx";
import { importWorkbook } from "../app/layers/workbook";
import { scoreControls } from "../app/layers/scoring";
import type { Standard } from "../app/data/types";

const WORKBOOK = resolve("../../spvs-xlsx-audit-workbook/SPVS_2.0_Audit_Workbook.xlsx");

// That workbook belongs to a different tool, and each tool is proposed in
// its own pull request, so a branch carrying only this tool does not have
// it on disk. The three checks that read it are skipped there rather than
// failed -- but NOT replaced with a local fixture, because catching drift
// against the real file is the entire point of them. Wherever both tools
// are checked out, which includes main and any full clone, they run.
const HAVE_WORKBOOK = existsSync(WORKBOOK);

function bytes(path: string): ArrayBuffer {
  const b = readFileSync(path);
  return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer;
}

let standard: Standard;
beforeAll(() => {
  standard = parseStandard(
    readFileSync(resolve("data/OWASP_SPVS_2.0_-en_Requirements.csv"), "utf8"),
  );
});

describe("column references", () => {
  it("decodes single and multi-letter columns", () => {
    expect(columnIndexFromRef("A1")).toBe(0);
    expect(columnIndexFromRef("S292")).toBe(18);
    expect(columnIndexFromRef("AA1")).toBe(26);
    expect(columnIndexFromRef("BC12")).toBe(54);
  });
});

describe("reading the real audit workbook", () => {
  it.skipIf(!HAVE_WORKBOOK)("finds the Controls sheet and its headers", async () => {
    const sheet = await readSheet(bytes(WORKBOOK), "Controls");
    expect(sheet.headers.slice(0, 3)).toEqual(["Req ID", "Requirement Name", "Requirement"]);
    // The audit columns this importer depends on.
    for (const h of ["Status", "Owner", "Evidence / Link", "Notes", "Last Reviewed"]) {
      expect(sheet.headers, h).toContain(h);
    }
    expect(sheet.rows).toHaveLength(291);
  });

  it.skipIf(!HAVE_WORKBOOK)("names the available sheets when asked for one that is missing", async () => {
    await expect(readSheet(bytes(WORKBOOK), "Nope")).rejects.toThrow(/no sheet named "Nope"/);
    await expect(readSheet(bytes(WORKBOOK), "Nope")).rejects.toThrow(/Instructions, Controls, Dashboard/);
  });

  it("rejects a file that is not a zip at all", async () => {
    const notZip = new TextEncoder().encode("req_id,req_name\nV1.1.1,x").buffer;
    await expect(readSheet(notZip as ArrayBuffer, "Controls")).rejects.toThrow(XlsxError);
    await expect(readSheet(notZip as ArrayBuffer, "Controls")).rejects.toThrow(/not a readable \.xlsx/);
  });

  it("rejects a cell reference whose column is beyond Excel's own limit", async () => {
    const { buildRawSheetWorkbook } = await import("./helpers/build-workbook");
    // 20 leading column letters: columnIndexFromRef returns ~8e26, far past
    // both Excel's real ceiling (column XFD, 16384) and Array's max length.
    // Padding `row` out to that index is what used to hang the tab.
    const data = buildRawSheetWorkbook(`<row r="1"><c r="AAAAAAAAAAAAAAAAAAAA1"><v>x</v></c></row>`);
    await expect(readSheet(data, "Controls")).rejects.toThrow(XlsxError);
    await expect(readSheet(data, "Controls")).rejects.toThrow(/out-of-range column/);
  });
});

describe("importWorkbook", () => {
  it.skipIf(!HAVE_WORKBOOK)("imports a blank workbook as entirely not-assessed", async () => {
    const { layer, unknownIds, assessedCount } = await importWorkbook(bytes(WORKBOOK), standard);
    expect(unknownIds).toEqual([]);
    // The committed workbook ships with blank audit columns.
    expect(assessedCount).toBe(0);
    const score = scoreControls(standard.controls, layer);
    expect(score.completion).toBe(0);
    expect(score.coverage).toBe(0);
    expect(score.applicable).toBe(291);
  });

  it("refuses a file over the size cap before parsing it", async () => {
    const big = new ArrayBuffer(3 * 1024 * 1024);
    await expect(importWorkbook(big, standard)).rejects.toThrow(/the limit is 2 MB/);
  });

  it("maps every status in the workbook's dropdown", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([
      ["V1.1.1", "Implemented"],
      ["V1.1.2", "N/A - Compensating Control"],
      ["V1.1.3", "In Progress"],
      ["V1.1.4", "Not Started"],
      ["V1.1.5", "Not Applicable"],
      ["V1.1.6", ""],
    ]);
    const { layer, unknownStatuses } = await importWorkbook(data, standard);
    expect(unknownStatuses).toEqual([]);
    expect(layer.entries["V1.1.1"]?.status).toBe("met");
    expect(layer.entries["V1.1.2"]?.status).toBe("compensating");
    expect(layer.entries["V1.1.3"]?.status).toBe("partial");
    expect(layer.entries["V1.1.4"]?.status).toBe("not_met");
    expect(layer.entries["V1.1.5"]?.status).toBe("not_applicable");
    expect(layer.entries["V1.1.6"]?.status).toBe("not_assessed");
  });

  it("scores a compensating control as met, not as excluded", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([
      ["V1.1.1", "Implemented"],
      ["V1.1.2", "N/A - Compensating Control"],
    ]);
    const { layer } = await importWorkbook(data, standard);
    const two = standard.controls.filter((c) => c.id === "V1.1.1" || c.id === "V1.1.2");
    const score = scoreControls(two, layer);
    // Both count, both score 1: a team meeting the intent a different way
    // is not penalised, and is not excluded from the denominator either.
    expect(score.applicable).toBe(2);
    expect(score.points).toBe(2);
    expect(score.completion).toBe(1);
  });

  it("reports unknown req_ids instead of dropping them", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([
      ["V1.1.1", "Implemented"],
      ["V9.9.9", "Implemented"],
    ]);
    const { layer, unknownIds } = await importWorkbook(data, standard);
    expect(unknownIds).toEqual(["V9.9.9"]);
    expect(Object.keys(layer.entries)).toEqual(["V1.1.1"]);
  });

  it("reports unrecognised status values with a count", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([
      ["V1.1.1", "Mostly done"],
      ["V1.1.2", "Mostly done"],
      ["V1.1.3", "Who knows"],
    ]);
    const { unknownStatuses } = await importWorkbook(data, standard);
    expect(unknownStatuses).toEqual([
      { value: "Mostly done", count: 2 },
      { value: "Who knows", count: 1 },
    ]);
  });

  it("treats a Status cell of \"__proto__\" as unrecognised, not as a lookup into Object.prototype", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([["V1.1.1", "__proto__"]]);
    const { layer, unknownStatuses } = await importWorkbook(data, standard);
    expect(unknownStatuses).toEqual([{ value: "__proto__", count: 1 }]);
    expect(layer.entries["V1.1.1"]).toBeUndefined();
  });

  it("keeps only http and https evidence links", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([
      ["V1.1.1", "Implemented", "https://example.com/run/1 javascript:alert(1)"],
    ]);
    const { layer, rejectedLinks } = await importWorkbook(data, standard);
    expect(layer.entries["V1.1.1"]?.evidence).toEqual(["https://example.com/run/1"]);
    expect(rejectedLinks).toBe(1);
  });

  it("preserves non-URL evidence in the note rather than losing it", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([["V1.1.1", "Implemented", "JIRA SEC-1042"]]);
    const { layer } = await importWorkbook(data, standard);
    expect(layer.entries["V1.1.1"]?.evidence).toEqual([]);
    expect(layer.entries["V1.1.1"]?.note).toContain("JIRA SEC-1042");
  });

  it("never lets a workbook override control definitions", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    // A tampered workbook claiming different requirement text.
    const data = await buildWorkbook([["V1.1.1", "Implemented"]], { reqName: "TAMPERED" });
    const { layer } = await importWorkbook(data, standard);
    expect(Object.keys(layer.entries)).toEqual(["V1.1.1"]);
    // The layer carries no control text at all, so there is nothing to override.
    expect(JSON.stringify(layer)).not.toContain("TAMPERED");
    expect(standard.byId.get("V1.1.1")?.name).toBe("Documented Software Pipeline");
  });

  it("builds entries with a null prototype", async () => {
    const { buildWorkbook } = await import("./helpers/build-workbook");
    const data = await buildWorkbook([["V1.1.1", "Implemented"]]);
    const { layer } = await importWorkbook(data, standard);
    expect(Object.getPrototypeOf(layer.entries)).toBeNull();
  });
});
