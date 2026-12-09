/**
 * Scoring. Pure functions over a Standard and an optional Layer.
 *
 * Two rules from the brief are load-bearing and easy to get wrong:
 *
 *  - If nothing is applicable, completion is **null**, rendered "N/A".
 *    Not 0% (reads as total failure) and not 100% (reads as done).
 *  - Assessed coverage is always reported beside completion, so an
 *    unfinished assessment is not mistaken for a failing one. A team that
 *    has looked at 10 of 85 controls and met all 10 is not at 12%.
 *
 * There is deliberately no "highest level reached" number anywhere.
 */

import type { Control, Level, Standard } from "../data/types";
import { STATUS_META, type Layer, type Status } from "./types";

export interface Score {
  /** Points / applicable, or null when nothing is applicable. */
  completion: number | null;
  /** Controls carrying a real judgement / applicable controls, or null. */
  coverage: number | null;
  points: number;
  applicable: number;
  assessed: number;
  total: number;
  counts: Record<Status, number>;
}

export function statusOf(layer: Layer | null, controlId: string): Status {
  if (!layer) return "not_assessed";
  return layer.entries[controlId]?.status ?? "not_assessed";
}

function emptyCounts(): Record<Status, number> {
  return {
    met: 0, compensating: 0, partial: 0, not_met: 0, not_applicable: 0, not_assessed: 0,
  };
}

/** Score an arbitrary set of controls. */
export function scoreControls(controls: readonly Control[], layer: Layer | null): Score {
  const counts = emptyCounts();
  let points = 0;
  let applicable = 0;
  let assessed = 0;

  for (const c of controls) {
    const status = statusOf(layer, c.id);
    const meta = STATUS_META[status];
    counts[status]++;
    if (meta.applicable) {
      applicable++;
      points += meta.points;
      if (meta.assessed) assessed++;
    }
  }

  return {
    // Null, not zero: "no applicable controls" is a different statement
    // from "none of them are met", and the UI must not conflate them.
    completion: applicable === 0 ? null : points / applicable,
    coverage: applicable === 0 ? null : assessed / applicable,
    points,
    applicable,
    assessed,
    total: controls.length,
    counts,
  };
}

/** Controls at or below `level` -- the cumulative band. */
export function cumulative(standard: Standard, level: Level): Control[] {
  return standard.controls.filter((c) => c.level <= level);
}

/** Controls introduced exactly at `level` -- the band itself. */
export function band(standard: Standard, level: Level): Control[] {
  return standard.controls.filter((c) => c.level === level);
}

export function scoreStage(standard: Standard, stageId: string, layer: Layer | null, upTo?: Level): Score {
  return scoreControls(
    standard.controls.filter((c) => c.stageId === stageId && (upTo === undefined || c.level <= upTo)),
    layer,
  );
}

export function scoreSubCategory(standard: Standard, subId: string, layer: Layer | null): Score {
  return scoreControls(standard.controls.filter((c) => c.subId === subId), layer);
}

/** "62%" or "N/A". Never 0% or 100% for an empty set. */
export function formatPercent(value: number | null): string {
  if (value === null) return "N/A";
  return `${Math.round(value * 100)}%`;
}

/** "41 of 85" / "none applicable". */
export function formatCoverage(score: Score): string {
  if (score.applicable === 0) return "none applicable";
  return `${score.assessed} of ${score.applicable} assessed`;
}
