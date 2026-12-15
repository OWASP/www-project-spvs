/**
 * Ordering and splitting helpers for SPVS identifiers. Pure functions.
 */

/**
 * Compare dotted IDs segment by segment, numerically.
 *
 * This is load-bearing, not cosmetic: V3.1 runs to V3.1.13, so a plain
 * string compare puts V3.1.10 between V3.1.1 and V3.1.2 and every "next
 * control" arrow, every ordered dot in a chart, and every exported table
 * comes out wrong.
 *
 * Non-numeric segments fall back to a locale compare, so "V3" sorts
 * against "V3a" sensibly if the standard ever grows one.
 */
export function compareIds(a: string, b: string): number {
  const as = a.split(".");
  const bs = b.split(".");
  const len = Math.min(as.length, bs.length);

  for (let i = 0; i < len; i++) {
    const x = as[i] ?? "";
    const y = bs[i] ?? "";
    // Strip a leading "V" so "V3" compares as 3 against a bare "3".
    const nx = Number(x.replace(/^V/i, ""));
    const ny = Number(y.replace(/^V/i, ""));
    if (Number.isFinite(nx) && Number.isFinite(ny)) {
      if (nx !== ny) return nx - ny;
    } else if (x !== y) {
      return x.localeCompare(y);
    }
  }
  // "V3.1" sorts before "V3.1.1".
  return as.length - bs.length;
}

/**
 * Split a semicolon-separated CSV cell into a clean, de-duplicated list,
 * preserving first-seen order.
 *
 * Used for `tags` and all three framework mappings, which share this
 * format. De-duplication matters because a repeated mapping would
 * otherwise double-count a control in any view that sums by mapped value.
 */
export function splitMulti(value: string | undefined | null): string[] {
  if (!value) return [];
  const out: string[] = [];
  const seen = new Set<string>();
  for (const part of value.split(";")) {
    const trimmed = part.trim();
    if (!trimmed || seen.has(trimmed)) continue;
    seen.add(trimmed);
    out.push(trimmed);
  }
  return out;
}

/** "V3.13.2" -> "V3". */
export function stageIdOf(controlId: string): string {
  return controlId.split(".")[0] ?? controlId;
}

/** "V3.13.2" -> "V3.13". */
export function subIdOf(controlId: string): string {
  const parts = controlId.split(".");
  return parts.length >= 2 ? `${parts[0]}.${parts[1]}` : controlId;
}

/**
 * Does `candidate` match `query` as an 800-53 identifier?
 *
 * Exact by default: `CM-10` must not match `CM-10(1)`, because they are
 * different controls and 44 of the enhancements in this CSV have their
 * base ID present separately too. With `includeEnhancements`, a base ID
 * also matches its own enhancements -- but an enhancement query stays
 * exact, since `CM-10(1)` can never mean `CM-10`.
 */
export function matchesNistId(
  candidate: string,
  query: string,
  includeEnhancements = false,
): boolean {
  if (candidate === query) return true;
  if (!includeEnhancements) return false;
  if (query.includes("(")) return false;
  return candidate.startsWith(`${query}(`);
}

/** The base control of an 800-53 ID: `CM-10(1)` -> `CM-10`. */
export function nistBaseId(id: string): string {
  const paren = id.indexOf("(");
  return paren === -1 ? id : id.slice(0, paren);
}
