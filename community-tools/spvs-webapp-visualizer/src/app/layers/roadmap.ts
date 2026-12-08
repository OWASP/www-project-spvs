/**
 * Roadmap ordering. Pure, so it can be unit tested without a DOM.
 *
 * The ordering is this tool's default, **not SPVS guidance** -- the
 * standard defines no sequence between controls. Every view that shows it
 * says so on screen.
 *
 * The rule, in priority order:
 *   1. Level. L1 is the foundation, so it goes first.
 *   2. Pipeline stage, in Plan to Operate order.
 *   3. Req ID, numerically per segment.
 *
 * A sub-category's controls at one level are kept in the same phase:
 * splitting "Credential Hygiene L1" across two quarters means standing
 * the same work up twice.
 */

import { compareIds } from "../data/ids";
import type { Control, Standard } from "../data/types";

export interface Phase {
  name: string;
  controls: Control[];
}

/** Order controls by the default rule above. */
export function orderControls(controls: readonly Control[], standard: Standard): Control[] {
  const stageRank = new Map(standard.stages.map((s, i) => [s.id, i]));
  return [...controls].sort((a, b) => {
    if (a.level !== b.level) return a.level - b.level;
    const sa = stageRank.get(a.stageId) ?? 99;
    const sb = stageRank.get(b.stageId) ?? 99;
    if (sa !== sb) return sa - sb;
    return compareIds(a.id, b.id);
  });
}

/**
 * Split ordered controls into balanced phases.
 *
 * Groups of (sub-category, level) are kept whole, so a phase can run a
 * little over or under its share rather than cutting a group in half.
 */
export function planPhases(controls: readonly Control[], standard: Standard, phaseCount: number): Phase[] {
  const count = Math.max(1, Math.min(12, Math.floor(phaseCount) || 1));
  const ordered = orderControls(controls, standard);

  // Keep a sub-category's controls at one level together.
  const groups: Control[][] = [];
  let current: Control[] = [];
  let key = "";
  for (const c of ordered) {
    const k = `${c.subId}:${c.level}`;
    if (k !== key && current.length > 0) {
      groups.push(current);
      current = [];
    }
    key = k;
    current.push(c);
  }
  if (current.length > 0) groups.push(current);

  const phases: Phase[] = Array.from({ length: count }, (_, i) => ({ name: `Phase ${i + 1}`, controls: [] }));
  if (ordered.length === 0) return phases;

  const perPhase = ordered.length / count;
  let phaseIndex = 0;
  for (const group of groups) {
    const target = phases[phaseIndex] as Phase;
    // Move on once this phase is at or past its share, but never leave a
    // later phase with nothing to do while groups remain.
    const remainingPhases = count - phaseIndex - 1;
    const remainingGroups = groups.length - groups.indexOf(group);
    if (target.controls.length >= perPhase && remainingPhases > 0 && remainingGroups > remainingPhases) {
      phaseIndex++;
    }
    (phases[phaseIndex] as Phase).controls.push(...group);
  }

  return phases;
}
