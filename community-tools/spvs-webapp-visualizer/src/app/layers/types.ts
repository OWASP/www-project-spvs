/**
 * Assessment layers: JSON overlaid on the controls.
 *
 * A layer never contains control text -- only a status, note and evidence
 * per req_id. Control definitions always come from the bundled CSV, so an
 * old workbook cannot resurrect stale requirement wording.
 */

export const STATUSES = [
  "met",
  "compensating",
  "partial",
  "not_met",
  "not_applicable",
  "not_assessed",
] as const;

export type Status = (typeof STATUSES)[number];

export function isStatus(v: unknown): v is Status {
  return typeof v === "string" && (STATUSES as readonly string[]).includes(v);
}

export interface StatusMeta {
  label: string;
  /** Non-colour encoding, so charts survive greyscale and colour-blindness. */
  glyph: string;
  /** CSS custom property holding this status's colour. */
  colorVar: string;
  /** Points toward completion. */
  points: number;
  /** Whether the control counts in the denominator at all. */
  applicable: boolean;
  /** Whether the user has expressed a judgement about this control. */
  assessed: boolean;
}

/**
 * The scoring table.
 *
 * `compensating` is the workbook's "N/A - Compensating Control", which
 * its README defines as meeting the intent a different way. That is a met
 * control, so it scores 1 and stays in the denominator -- scoring it as
 * not-applicable would let a team that met fifty controls via
 * compensating measures look unassessed rather than complete. It keeps
 * its own glyph so the nuance survives on screen and in exports.
 */
export const STATUS_META: Record<Status, StatusMeta> = {
  met: { label: "Met", glyph: "●", colorVar: "--status-met", points: 1, applicable: true, assessed: true },
  compensating: {
    label: "Met (compensating)",
    glyph: "◆",
    colorVar: "--status-compensating",
    points: 1,
    applicable: true,
    assessed: true,
  },
  partial: { label: "Partial", glyph: "◐", colorVar: "--status-partial", points: 0.5, applicable: true, assessed: true },
  not_met: { label: "Not met", glyph: "✕", colorVar: "--status-not-met", points: 0, applicable: true, assessed: true },
  not_applicable: {
    label: "Not applicable",
    glyph: "—",
    colorVar: "--status-not-applicable",
    points: 0,
    applicable: false,
    assessed: true,
  },
  not_assessed: {
    label: "Not assessed",
    glyph: "○",
    colorVar: "--status-not-assessed",
    points: 0,
    applicable: true,
    assessed: false,
  },
};

export interface LayerEntry {
  status: Status;
  note: string;
  /** http/https only; validated on the way in. */
  evidence: string[];
  owner: string;
  /** ISO date string, or null. */
  reviewed: string | null;
}

export type LayerType = "assessment" | "target" | "peer";

export interface Layer {
  schema: 1;
  spvsVersion: string;
  id: string;
  name: string;
  type: LayerType;
  team: string;
  date: string;
  /** Marks synthetic data so the UI and every export can say so. */
  sample?: boolean;
  /** Where this came from, for the UI to show provenance. */
  source?: "workbook" | "json" | "sample" | "manual";
  /** Missing req_id means not_assessed. */
  entries: Record<string, LayerEntry>;
}

export function emptyEntry(): LayerEntry {
  return { status: "not_assessed", note: "", evidence: [], owner: "", reviewed: null };
}

/** Result of importing a file: the layer, plus anything we refused. */
export interface ImportReport {
  layer: Layer;
  /** req_ids in the file that are not in the loaded standard. */
  unknownIds: string[];
  /** Status strings we did not recognise, with how many rows used each. */
  unknownStatuses: { value: string; count: number }[];
  /** Evidence links dropped for not being http/https. */
  rejectedLinks: number;
  /** Rows counted as carrying a real judgement. */
  assessedCount: number;
}
