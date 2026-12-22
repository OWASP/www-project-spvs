/**
 * Import an assessment from the spvs-xlsx-audit-workbook .xlsx.
 *
 * This is the main way a team gets their position into the visualizer:
 * fill in the workbook, drop it here, see where you are.
 *
 * The workbook is treated as untrusted input. Only the audit columns are
 * read -- Status, Owner, Evidence / Link, Notes, Last Reviewed -- keyed
 * by Req ID. Control text, level and mappings always come from the
 * bundled CSV, so an older workbook cannot bring stale requirement
 * wording along with it, and a req_id the standard does not know is
 * reported rather than silently dropped.
 */

import { readSheet, XlsxError } from "../data/xlsx";
import type { Standard } from "../data/types";
import { emptyEntry, type ImportReport, type Layer, type LayerEntry, type Status } from "./types";

/** Refuse before reading: a real workbook is well under this. */
export const MAX_UPLOAD_BYTES = 2 * 1024 * 1024;

const SHEET = "Controls";

/**
 * The workbook's Status dropdown, mapped to this tool's vocabulary.
 *
 * "N/A - Compensating Control" is not "Not Applicable": the workbook's
 * README defines it as meeting the intent a different way, so it maps to
 * `compensating`, which scores as met. Collapsing the two would discard
 * exactly the distinction the auditor took the trouble to record.
 */
const STATUS_MAP: Record<string, Status> = {
  "implemented": "met",
  "n/a - compensating control": "compensating",
  "in progress": "partial",
  "not started": "not_met",
  "not applicable": "not_applicable",
  "": "not_assessed",
};

/** Column headers we need, as written by the workbook generator. */
const COL = {
  reqId: "Req ID",
  status: "Status",
  owner: "Owner",
  evidence: "Evidence / Link",
  notes: "Notes",
  reviewed: "Last Reviewed",
} as const;

/** Only http/https survive. A stored javascript: URL is the one way a
 *  spreadsheet could turn into script once rendered as a link. */
function safeLinks(raw: string): { links: string[]; rejected: number } {
  const links: string[] = [];
  let rejected = 0;
  // One cell can hold several links separated by spaces, commas or
  // semicolons; anything that is not a URL at all is kept out of `links`
  // but is preserved in the note, so no evidence is lost silently.
  for (const candidate of raw.split(/[\s,;]+/).filter(Boolean)) {
    try {
      const url = new URL(candidate);
      if (url.protocol === "http:" || url.protocol === "https:") links.push(url.href);
      else rejected++;
    } catch {
      // Not a URL (a ticket reference, a doc name) -- not a rejected
      // link, just not a link. It stays in the note.
    }
  }
  return { links, rejected };
}

/** Excel serial date -> ISO day. Day 1 is 1900-01-01, with the 1900 leap bug. */
function excelSerialToIso(serial: number): string | null {
  if (!Number.isFinite(serial) || serial <= 0) return null;
  const ms = Math.round((serial - 25569) * 86400 * 1000);
  const d = new Date(ms);
  return Number.isNaN(d.getTime()) ? null : (d.toISOString().slice(0, 10) as string);
}

function readDate(raw: string): string | null {
  const text = raw.trim();
  if (!text) return null;
  // The workbook writes dates as text ("2026-11-18"), but a user who
  // retypes the cell gets a real Excel date, which arrives as a serial.
  if (/^\d+(\.\d+)?$/.test(text)) return excelSerialToIso(Number(text));
  const d = new Date(text);
  return Number.isNaN(d.getTime()) ? null : (d.toISOString().slice(0, 10) as string);
}

/**
 * Parse an uploaded workbook into a layer.
 *
 * @throws XlsxError if the file is not a readable workbook, or is one
 *         without the columns this tool needs.
 */
export async function importWorkbook(
  data: ArrayBuffer,
  standard: Standard,
  options: { name?: string; team?: string } = {},
): Promise<ImportReport> {
  if (data.byteLength > MAX_UPLOAD_BYTES) {
    throw new XlsxError(
      `that file is ${(data.byteLength / 1048576).toFixed(1)} MB; the limit is ${MAX_UPLOAD_BYTES / 1048576} MB`,
    );
  }

  const sheet = await readSheet(data, SHEET);

  const index = (header: string): number => sheet.headers.indexOf(header);
  const idCol = index(COL.reqId);
  const statusCol = index(COL.status);
  if (idCol === -1 || statusCol === -1) {
    throw new XlsxError(
      `the "${SHEET}" sheet needs "${COL.reqId}" and "${COL.status}" columns. ` +
        `Found: ${sheet.headers.filter(Boolean).join(", ") || "no headers"}`,
    );
  }
  const ownerCol = index(COL.owner);
  const evidenceCol = index(COL.evidence);
  const notesCol = index(COL.notes);
  const reviewedCol = index(COL.reviewed);

  const cell = (row: string[], col: number): string => (col === -1 ? "" : (row[col] ?? "").trim());

  const entries: Record<string, LayerEntry> = Object.create(null) as Record<string, LayerEntry>;
  const unknownIds: string[] = [];
  const unknownStatusCounts = new Map<string, number>();
  let rejectedLinks = 0;
  let assessedCount = 0;

  for (const row of sheet.rows) {
    const reqId = cell(row, idCol);
    if (!reqId) continue;

    if (!standard.byId.has(reqId)) {
      // Reported, not dropped: the user needs to know their workbook and
      // this tool's standard disagree, rather than seeing a quietly
      // smaller assessment.
      unknownIds.push(reqId);
      continue;
    }

    const rawStatus = cell(row, statusCol);
    const key = rawStatus.toLowerCase();
    // A plain object literal's "__proto__" is its own prototype, not
    // undefined, so a Status cell of literally "__proto__" would otherwise
    // read back an object instead of falling into the unknown-status path.
    const status = Object.prototype.hasOwnProperty.call(STATUS_MAP, key) ? STATUS_MAP[key] : undefined;
    if (status === undefined) {
      unknownStatusCounts.set(rawStatus, (unknownStatusCounts.get(rawStatus) ?? 0) + 1);
      continue;
    }

    const note = cell(row, notesCol);
    const evidenceRaw = cell(row, evidenceCol);
    const { links, rejected } = safeLinks(evidenceRaw);
    rejectedLinks += rejected;

    const entry: LayerEntry = {
      ...emptyEntry(),
      status,
      note,
      evidence: links,
      owner: cell(row, ownerCol),
      reviewed: readDate(cell(row, reviewedCol)),
    };
    // Evidence that was not a URL still matters as evidence, so keep it
    // alongside the note rather than discarding it.
    if (evidenceRaw && links.length === 0) {
      entry.note = note ? `${note}\n\nEvidence: ${evidenceRaw}` : `Evidence: ${evidenceRaw}`;
    }

    entries[reqId] = entry;
    if (status !== "not_assessed") assessedCount++;
  }

  const layer: Layer = {
    schema: 1,
    spvsVersion: standard.version,
    id: crypto.randomUUID(),
    name: options.name ?? "Imported workbook",
    type: "assessment",
    team: options.team ?? "",
    date: new Date().toISOString().slice(0, 10) as string,
    source: "workbook",
    entries,
  };

  return {
    layer,
    unknownIds,
    unknownStatuses: [...unknownStatusCounts.entries()]
      .map(([value, count]) => ({ value, count }))
      .sort((a, b) => b.count - a.count),
    rejectedLinks,
    assessedCount,
  };
}
