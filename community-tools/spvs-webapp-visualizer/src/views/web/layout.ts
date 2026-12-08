/**
 * Deterministic layout for the control web. Pure maths, no DOM.
 *
 * Five wedges sized by control count, three concentric level bands (L1
 * innermost, because L1 is the foundation), one dot per control ordered
 * by ID within its band.
 *
 * The hard requirement is that **no two dots overlap at any size**. A
 * single row per band cannot hold 49 controls in V3's wedge on a phone,
 * so each band lays its dots out in as many rows as it needs, computed
 * from the arc length actually available. That keeps positions a pure
 * function of (control set, size) -- the same control lands in the same
 * place on every load, which is what makes the view readable twice.
 */

import type { Control, Level, Standard } from "../../data/types";

export interface Dot {
  id: string;
  cx: number;
  cy: number;
  r: number;
  level: Level;
  stageId: string;
  subId: string;
}

export interface Wedge {
  stageId: string;
  label: string;
  startAngle: number;
  endAngle: number;
  midAngle: number;
  count: number;
  /** Where to put the wedge's label. */
  labelX: number;
  labelY: number;
  /** SVG text-anchor the label should use. */
  anchor: "start" | "middle" | "end";
  /** Font size the label is laid out for, so measurement matches render. */
  fontSize: number;
}

export interface SubDivider {
  angle: number;
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface WebLayout {
  size: number;
  cx: number;
  cy: number;
  dots: Dot[];
  wedges: Wedge[];
  dividers: SubDivider[];
  /** Inner and outer radius of each level band, for the ring guides. */
  bands: { level: Level; inner: number; outer: number }[];
}

/** Gap between wedges, in radians, so stages read as separate. */
const WEDGE_GAP = 0.035;
/** Fraction of the radius left empty in the middle, for the legend/title. */
const HOLE = 0.26;

export function computeWebLayout(standard: Standard, size: number): WebLayout {
  const cx = size / 2;
  const cy = size / 2;
  // Leave room for the wedge labels outside the rings.
  const outerRadius = size / 2 - Math.max(34, size * 0.115);
  const innerRadius = outerRadius * HOLE;
  const bandSpan = (outerRadius - innerRadius) / 3;

  const bands = ([1, 2, 3] as Level[]).map((level) => ({
    level,
    inner: innerRadius + (level - 1) * bandSpan,
    outer: innerRadius + level * bandSpan,
  }));

  const total = standard.controls.length;
  const dots: Dot[] = [];
  const groups: { controls: Control[]; box: BandBox }[] = [];
  const wedges: Wedge[] = [];
  const dividers: SubDivider[] = [];

  // Start at 12 o'clock and go clockwise, so Plan reads first.
  let angle = -Math.PI / 2;

  for (const stage of standard.stages) {
    const share = stage.controlIds.length / total;
    const span = share * Math.PI * 2;
    const start = angle + WEDGE_GAP / 2;
    const end = angle + span - WEDGE_GAP / 2;
    const mid = (start + end) / 2;

    // Labels sit outside the rings. Their x is clamped so a long label on
    // the left or right edge cannot run off the canvas -- "Release 42"
    // anchored at the far left would otherwise be drawn at a negative x
    // and simply disappear.
    const labelRadius = outerRadius + Math.max(12, size * 0.03);
    const fontSize = Math.max(10, Math.min(13, size * 0.017));
    const text = `${stage.shortName} ${stage.controlIds.length}`;
    const approxWidth = text.length * fontSize * 0.58;
    const cosMid = Math.cos(mid);
    const anchor: "start" | "middle" | "end" = cosMid > 0.3 ? "start" : cosMid < -0.3 ? "end" : "middle";

    let labelX = cx + cosMid * labelRadius;
    const pad = 2;
    if (anchor === "end") labelX = Math.max(labelX, approxWidth + pad);
    else if (anchor === "start") labelX = Math.min(labelX, size - approxWidth - pad);
    else labelX = Math.min(Math.max(labelX, approxWidth / 2 + pad), size - approxWidth / 2 - pad);

    wedges.push({
      stageId: stage.id,
      label: stage.shortName,
      startAngle: start,
      endAngle: end,
      midAngle: mid,
      count: stage.controlIds.length,
      labelX,
      labelY: cy + Math.sin(mid) * labelRadius,
      anchor,
      fontSize,
    });

    // Thin arcs between sub-categories, placed by cumulative share of the
    // wedge so they line up with the dots they separate.
    const stageControls = standard.controls.filter((c) => c.stageId === stage.id);
    let seen = 0;
    for (const subId of stage.subCategoryIds) {
      const count = stageControls.filter((c) => c.subId === subId).length;
      seen += count;
      if (seen >= stageControls.length) break;
      const a = start + ((end - start) * seen) / stageControls.length;
      dividers.push({
        angle: a,
        x1: cx + Math.cos(a) * innerRadius,
        y1: cy + Math.sin(a) * innerRadius,
        x2: cx + Math.cos(a) * outerRadius,
        y2: cy + Math.sin(a) * outerRadius,
      });
    }

    for (const band of bands) {
      const inBand = stageControls
        .filter((c) => c.level === band.level)
        .sort((a, b) => compareControlOrder(a, b));
      if (inBand.length === 0) continue;
      groups.push({ controls: inBand, box: { cx, cy, start, end, inner: band.inner, outer: band.outer } });
    }

    angle += span;
  }

  // Every dot is the same size. Radius is derived from the tightest group
  // in the whole chart, not per group: a band holding one control would
  // otherwise render it enormous, and varying size reads as an encoding
  // that does not exist. Capped so a sparse chart does not look like
  // bubbles.
  const fitted = groups.map((g) => fitBand(g.controls.length, g.box));
  const radius = Math.min(size * 0.009 + 2.2, ...fitted.map((f) => f.radius));

  groups.forEach((g, i) => {
    const plan = fitted[i] as BandFit;
    placeBand(g.controls, g.box, plan, radius).forEach((d) => dots.push(d));
  });

  return { size, cx, cy, dots, wedges, dividers, bands };
}

/** Controls are already globally ID-sorted; keep that order within a band. */
function compareControlOrder(a: Control, b: Control): number {
  return a.id < b.id ? -1 : a.id > b.id ? 1 : 0;
}

interface BandBox {
  cx: number;
  cy: number;
  start: number;
  end: number;
  inner: number;
  outer: number;
}

interface BandFit {
  rows: number;
  perRow: number;
  /** Largest dot radius this band could take without crowding. */
  radius: number;
}

/**
 * How many rows this band needs, and the biggest dot it could hold.
 *
 * Rows are added until the dots fit along the arc without touching. The
 * innermost row is the tightest, so it sets the spacing.
 */
function fitBand(n: number, box: BandBox): BandFit {
  const bandHeight = box.outer - box.inner;
  let best: BandFit = { rows: 1, perRow: n, radius: 0 };

  for (let rows = 1; rows <= 6; rows++) {
    const perRow = Math.ceil(n / rows);
    const rowHeight = bandHeight / rows;
    const tightestRadius = box.inner + rowHeight / 2;
    const alongArc = ((box.end - box.start) * tightestRadius) / (perRow + 1);
    const radius = Math.min(alongArc, rowHeight) * 0.38;
    if (radius > best.radius) best = { rows, perRow, radius };
  }
  return best;
}

/** Place one band's controls, at the chart-wide uniform radius. */
function placeBand(controls: Control[], box: BandBox, fit: BandFit, radius: number): Dot[] {
  const { cx, cy, start, end, inner, outer } = box;
  const rowHeight = (outer - inner) / fit.rows;
  const n = controls.length;
  const dots: Dot[] = [];

  controls.forEach((control, i) => {
    const row = Math.floor(i / fit.perRow);
    const col = i % fit.perRow;
    const countInRow = Math.min(fit.perRow, n - row * fit.perRow);
    const r = inner + rowHeight * (row + 0.5);
    // Centre each row's run within the wedge so a short row is not
    // bunched against one edge.
    const step = (end - start) / (countInRow + 1);
    const a = start + step * (col + 1);
    dots.push({
      id: control.id,
      cx: cx + Math.cos(a) * r,
      cy: cy + Math.sin(a) * r,
      r: radius,
      level: control.level,
      stageId: control.stageId,
      subId: control.subId,
    });
  });

  return dots;
}

/** Smallest gap between any two dots. Used by the no-overlap test. */
export function minimumSeparation(dots: readonly Dot[]): number {
  let min = Infinity;
  for (let i = 0; i < dots.length; i++) {
    const a = dots[i] as Dot;
    for (let j = i + 1; j < dots.length; j++) {
      const b = dots[j] as Dot;
      const gap = Math.hypot(a.cx - b.cx, a.cy - b.cy) - (a.r + b.r);
      if (gap < min) min = gap;
    }
  }
  return min;
}
