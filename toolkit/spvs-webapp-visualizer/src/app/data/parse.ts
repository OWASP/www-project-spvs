/**
 * Turn the SPVS requirements CSV into a `Standard`. Pure: no DOM, no
 * fetch, no globals. Give it text, get the model or a CsvError.
 *
 * Nothing in the UI may hardcode control content -- every name, level and
 * mapping in the app comes from here, so uploading a newer CSV with the
 * same columns needs no code change.
 */

import { compareIds, splitMulti, stageIdOf, subIdOf } from "./ids";
import { CsvError, type Control, type Level, type Stage, type Standard, type SubCategory } from "./types";
import { parseCsvObjects } from "./csv";

/** Column names exactly as published. */
const COL = {
  categoryId: "category_id",
  categoryName: "category_name",
  subId: "sub-category_id",
  subName: "sub-category_name",
  reqId: "req_id",
  reqName: "req_name",
  reqDescription: "req_description",
  level1: "level 1",
  level2: "level 2",
  level3: "level 3",
  tags: "tags",
  sourceVersion: "source_version",
  sourceReqId: "source_req_id",
  nist: "NIST 800-53 (Rev. 5, Release 5.2.0)",
  ssdf: "NIST SSDF (SP 800-218 v1.1)",
  cicd: "OWASP_CICD_Top10",
} as const;

const REQUIRED_COLUMNS: string[] = Object.values(COL);

/**
 * Chart-friendly short labels. The published names carry footnote
 * markers -- "Integrate (CI*)" -- which are correct in a detail panel and
 * unreadable on an axis.
 */
const SHORT_NAMES: Record<string, string> = {
  "Integrate (CI*)": "Integrate",
  "Release (CD*)": "Release",
};

function shortName(full: string): string {
  return SHORT_NAMES[full] ?? full;
}

/** Which of the three level columns is marked, failing loudly on 0 or 2+. */
function readLevel(row: Record<string, string>, rowNumber: number, reqId: string): Level {
  const marked: Level[] = [];
  if (row[COL.level1]?.trim().toUpperCase() === "X") marked.push(1);
  if (row[COL.level2]?.trim().toUpperCase() === "X") marked.push(2);
  if (row[COL.level3]?.trim().toUpperCase() === "X") marked.push(3);

  if (marked.length !== 1) {
    // Guessing here would silently move controls between maturity bands
    // and quietly change every score in the app.
    throw new CsvError(
      `${reqId} has ${marked.length} level columns marked (${marked.join(", ") || "none"}); exactly one is required`,
      rowNumber,
    );
  }
  return marked[0] as Level;
}

function sortedUnique(values: Iterable<string>, comparator?: (a: string, b: string) => number): string[] {
  return [...new Set(values)].sort(comparator ?? ((a, b) => a.localeCompare(b)));
}

/**
 * Parse CSV text into the full model.
 *
 * @param text raw file contents, with or without a BOM
 * @param version the standard version these rows describe, for display
 */
export function parseStandard(text: string, version = "2.0"): Standard {
  const { rows, headers, malformed } = parseCsvObjects(text);

  const missing = REQUIRED_COLUMNS.filter((c) => !headers.includes(c));
  if (missing.length > 0) {
    // The mapping headers are version-stamped ("Rev. 5, Release 5.2.0"),
    // so a future revision can rename one. Say which, rather than
    // rendering a column of blanks.
    throw new CsvError(`missing required column(s): ${missing.join(", ")}`);
  }
  if (malformed.length > 0) {
    const where = malformed.slice(0, 5).map((m) => `row ${m.row} has ${m.cells} cells`).join("; ");
    throw new CsvError(`${malformed.length} malformed row(s): ${where}`);
  }
  if (rows.length === 0) throw new CsvError("file contains a header but no controls");

  const controls: Control[] = [];
  const seen = new Set<string>();

  rows.forEach((row, index) => {
    const rowNumber = index + 2; // 1-based, counting the header
    const id = (row[COL.reqId] ?? "").trim();
    if (!id) throw new CsvError("blank req_id", rowNumber);
    if (seen.has(id)) throw new CsvError(`duplicate req_id ${id}`, rowNumber);
    seen.add(id);

    const sourceReqId = (row[COL.sourceReqId] ?? "").trim();

    controls.push({
      id,
      // Prefer the explicit columns, but fall back to deriving from the
      // req_id so a file with a blank category_id still loads.
      stageId: (row[COL.categoryId] ?? "").trim() || stageIdOf(id),
      subId: (row[COL.subId] ?? "").trim() || subIdOf(id),
      name: (row[COL.reqName] ?? "").trim(),
      description: (row[COL.reqDescription] ?? "").trim(),
      level: readLevel(row, rowNumber, id),
      tags: splitMulti(row[COL.tags]),
      sourceVersion: (row[COL.sourceVersion] ?? "").trim(),
      sourceReqId: sourceReqId || null,
      nist80053: splitMulti(row[COL.nist]),
      ssdf: splitMulti(row[COL.ssdf]),
      cicd: splitMulti(row[COL.cicd]),
    });
  });

  controls.sort((a, b) => compareIds(a.id, b.id));

  // --- group into sub-categories and stages -------------------------------
  const stageNames = new Map<string, string>();
  const subNames = new Map<string, string>();
  for (const row of rows) {
    const sid = (row[COL.categoryId] ?? "").trim();
    const subId = (row[COL.subId] ?? "").trim();
    if (sid && !stageNames.has(sid)) stageNames.set(sid, (row[COL.categoryName] ?? "").trim());
    if (subId && !subNames.has(subId)) subNames.set(subId, (row[COL.subName] ?? "").trim());
  }

  const subMap = new Map<string, SubCategory>();
  const stageMap = new Map<string, Stage>();

  for (const c of controls) {
    let sub = subMap.get(c.subId);
    if (!sub) {
      sub = { id: c.subId, name: subNames.get(c.subId) ?? c.subId, stageId: c.stageId, controlIds: [] };
      subMap.set(c.subId, sub);
    }
    sub.controlIds.push(c.id);

    let stage = stageMap.get(c.stageId);
    if (!stage) {
      const full = stageNames.get(c.stageId) ?? c.stageId;
      stage = { id: c.stageId, name: full, shortName: shortName(full), subCategoryIds: [], controlIds: [] };
      stageMap.set(c.stageId, stage);
    }
    stage.controlIds.push(c.id);
    if (!stage.subCategoryIds.includes(c.subId)) stage.subCategoryIds.push(c.subId);
  }

  const stages = [...stageMap.values()].sort((a, b) => compareIds(a.id, b.id));
  for (const s of stages) s.subCategoryIds.sort(compareIds);
  const subCategories = [...subMap.values()].sort((a, b) => compareIds(a.id, b.id));

  return {
    version,
    controls,
    byId: new Map(controls.map((c) => [c.id, c])),
    stages,
    subCategories,
    tags: sortedUnique(controls.flatMap((c) => c.tags)),
    nist80053: sortedUnique(controls.flatMap((c) => c.nist80053)),
    ssdf: sortedUnique(controls.flatMap((c) => c.ssdf)),
    // CICD-SEC-10 must sort after CICD-SEC-9, not after CICD-SEC-1.
    cicd: sortedUnique(
      controls.flatMap((c) => c.cicd),
      (a, b) => Number(a.split("-").pop()) - Number(b.split("-").pop()),
    ),
    sourceVersions: sortedUnique(
      controls.map((c) => c.sourceVersion).filter(Boolean),
      (a, b) => compareIds(a, b),
    ),
  };
}

/** Controls that apply at a cumulative target level (L2 includes L1). */
export function controlsUpToLevel(standard: Standard, level: Level): Control[] {
  return standard.controls.filter((c) => c.level <= level);
}

/** Controls introduced exactly at a level, for band scoring. */
export function controlsAtLevel(standard: Standard, level: Level): Control[] {
  return standard.controls.filter((c) => c.level === level);
}
