/**
 * The control web's layout contract.
 *
 * "No dots overlap at 390px or 1440px" is the view's stated done
 * condition, so it is asserted rather than eyeballed -- and at a range of
 * sizes between, since a phone in landscape is neither.
 */

import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { parseStandard } from "../src/data/parse";
import { computeWebLayout, minimumSeparation } from "../src/views/web/layout";

const std = parseStandard(readFileSync(resolve("data/OWASP_SPVS_2.0_-en_Requirements.csv"), "utf8"));

describe("control web layout", () => {
  it.each([320, 390, 600, 900, 1200, 1440])("places all 291 dots without overlap at %ipx", (size) => {
    const layout = computeWebLayout(std, size);
    expect(layout.dots).toHaveLength(291);
    // Positive separation means no two circles intersect.
    expect(minimumSeparation(layout.dots)).toBeGreaterThan(0);
  });

  it("keeps every dot inside the canvas", () => {
    const layout = computeWebLayout(std, 390);
    for (const d of layout.dots) {
      expect(d.cx - d.r).toBeGreaterThanOrEqual(0);
      expect(d.cy - d.r).toBeGreaterThanOrEqual(0);
      expect(d.cx + d.r).toBeLessThanOrEqual(390);
      expect(d.cy + d.r).toBeLessThanOrEqual(390);
    }
  });

  it("is deterministic: the same control lands in the same place", () => {
    const a = computeWebLayout(std, 900);
    const b = computeWebLayout(std, 900);
    expect(a.dots).toEqual(b.dots);
  });

  it("orders L1 innermost, since L1 is the foundation", () => {
    const layout = computeWebLayout(std, 900);
    const [l1, l2, l3] = layout.bands;
    expect(l1!.outer).toBeLessThanOrEqual(l2!.inner);
    expect(l2!.outer).toBeLessThanOrEqual(l3!.inner);
  });

  it("sizes wedges by control count", () => {
    const layout = computeWebLayout(std, 900);
    const v3 = layout.wedges.find((w) => w.stageId === "V3");
    const v2 = layout.wedges.find((w) => w.stageId === "V2");
    // V3 has 101 controls, V2 has 39, so V3's wedge must be wider.
    expect(v3!.endAngle - v3!.startAngle).toBeGreaterThan(v2!.endAngle - v2!.startAngle);
    expect(layout.wedges).toHaveLength(5);
  });

  it("draws a divider between sub-categories, but not after the last", () => {
    const layout = computeWebLayout(std, 900);
    // 48 sub-categories across 5 stages => 48 - 5 internal boundaries.
    expect(layout.dividers).toHaveLength(43);
  });
});

describe("dot sizing", () => {
  it("gives every dot the same radius", () => {
    // Varying size would read as an encoding the chart does not have.
    // A band holding a single control must not render it enormous.
    const layout = computeWebLayout(std, 900);
    const radii = new Set(layout.dots.map((d) => d.r));
    expect(radii.size).toBe(1);
  });

  it("keeps dots visible but not bubble-sized across the range", () => {
    for (const size of [390, 900, 1440]) {
      const r = computeWebLayout(std, size).dots[0]!.r;
      expect(r, `${size}px`).toBeGreaterThan(1);
      expect(r, `${size}px`).toBeLessThan(size * 0.02);
    }
  });
});

describe("stage labels", () => {
  it.each([320, 390, 900, 1440])("keeps every label inside the canvas at %ipx", (size) => {
    const layout = computeWebLayout(std, size);
    for (const w of layout.wedges) {
      const text = `${w.label} ${w.count}`;
      const width = text.length * w.fontSize * 0.58;
      const left = w.anchor === "end" ? w.labelX - width : w.anchor === "middle" ? w.labelX - width / 2 : w.labelX;
      const right = left + width;
      expect(left, `${w.label} left`).toBeGreaterThanOrEqual(0);
      expect(right, `${w.label} right`).toBeLessThanOrEqual(size);
    }
  });
});
