/**
 * The shape of the standard, after parsing. Nothing here touches the DOM.
 *
 * Everything is keyed by ID rather than name, because names are not
 * unique: "Credential Hygiene" is the name of both V2.5 and V3.4. Any UI
 * that shows a sub-category name must show its ID alongside.
 */

export type Level = 1 | 2 | 3;

export const LEVELS: readonly Level[] = [1, 2, 3] as const;

/** One requirement from the CSV. */
export interface Control {
  /** `req_id`, e.g. "V3.13.2". Unique across the standard. */
  id: string;
  /** `category_id`, e.g. "V3". */
  stageId: string;
  /** `sub-category_id`, e.g. "V3.13". */
  subId: string;
  name: string;
  description: string;
  /**
   * The single level column marked "X". This is the *minimum* level at
   * which the control applies; levels are cumulative, so a target of L2
   * includes every L1 and L2 control.
   */
  level: Level;
  tags: string[];
  sourceVersion: string;
  /** Null for the 13 controls introduced in 2.0, which have no predecessor. */
  sourceReqId: string | null;
  /** Exact 800-53 IDs. `CM-10(1)` is a different control from `CM-10`. */
  nist80053: string[];
  ssdf: string[];
  /** e.g. "CICD-SEC-6". */
  cicd: string[];
}

export interface SubCategory {
  id: string;
  name: string;
  stageId: string;
  controlIds: string[];
}

export interface Stage {
  id: string;
  /** Full name as published, e.g. "Integrate (CI*)". Use in detail panels. */
  name: string;
  /** Short label for charts, e.g. "Integrate". */
  shortName: string;
  subCategoryIds: string[];
  controlIds: string[];
}

/** The whole parsed standard, with lookups built once. */
export interface Standard {
  version: string;
  controls: Control[];
  byId: ReadonlyMap<string, Control>;
  stages: Stage[];
  subCategories: SubCategory[];
  /** Sorted, de-duplicated vocabularies, for filter menus. */
  tags: string[];
  nist80053: string[];
  ssdf: string[];
  cicd: string[];
  sourceVersions: string[];
}

/** Raised when the CSV violates an invariant we refuse to guess around. */
export class CsvError extends Error {
  constructor(
    message: string,
    /** Row numbers are 1-based and count the header, matching a spreadsheet. */
    readonly row?: number,
  ) {
    super(row === undefined ? message : `row ${row}: ${message}`);
    this.name = "CsvError";
  }
}
