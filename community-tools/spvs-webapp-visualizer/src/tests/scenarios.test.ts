/**
 * Scenarios are this tool's own illustrations, not SPVS content, so the
 * one thing that must never slip is a citation to a control that does
 * not exist. The brief makes that a build gate; this is the gate.
 */

import { describe, expect, it } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";
import { parseStandard } from "../app/data/parse";
import { planPhases, orderControls } from "../app/layers/roadmap";

const std = parseStandard(readFileSync(resolve("data/OWASP_SPVS_2.0_-en_Requirements.csv"), "utf8"));

const DIR = resolve("data/scenarios");
const files = readdirSync(DIR).filter((f) => f.endsWith(".json"));

interface Cite { id: string; effect: string; why: string }
interface Step { stageId: string; action: string; controls: Cite[] }
interface Scenario { id: string; title: string; status: string; steps: Step[] }

const scenarios = files.map((f) => JSON.parse(readFileSync(resolve(DIR, f), "utf8")) as Scenario);

describe("attack scenarios", () => {
  it("ships three drafts", () => {
    expect(scenarios).toHaveLength(3);
  });

  it.each(scenarios.map((s) => [s.id, s] as const))("%s cites only control IDs that exist", (_id, s) => {
    for (const step of s.steps) {
      for (const cite of step.controls) {
        expect(std.byId.get(cite.id), `${s.id} cites ${cite.id}`).toBeDefined();
      }
    }
  });

  it.each(scenarios.map((s) => [s.id, s] as const))("%s uses only real stage IDs", (_id, s) => {
    const stages = new Set(std.stages.map((x) => x.id));
    for (const step of s.steps) expect(stages.has(step.stageId), step.stageId).toBe(true);
  });

  it.each(scenarios.map((s) => [s.id, s] as const))("%s is labelled draft until reviewed", (_id, s) => {
    // The UI shows "Draft, needs review" off this field. Flipping it is a
    // deliberate act, so the test pins it.
    expect(s.status).toBe("draft");
  });

  it.each(scenarios.map((s) => [s.id, s] as const))("%s gives every citation an effect and a reason", (_id, s) => {
    for (const step of s.steps) {
      expect(step.action.length).toBeGreaterThan(20);
      expect(step.controls.length).toBeGreaterThan(0);
      for (const cite of step.controls) {
        expect(["prevent", "detect", "limit"]).toContain(cite.effect);
        expect(cite.why.length, `${cite.id} why`).toBeGreaterThan(20);
      }
    }
  });
});

describe("roadmap ordering", () => {
  it("orders by level, then stage, then id", () => {
    const ordered = orderControls(std.controls, std);
    for (let i = 1; i < ordered.length; i++) {
      const a = ordered[i - 1]!;
      const b = ordered[i]!;
      expect(a.level).toBeLessThanOrEqual(b.level);
      if (a.level === b.level) {
        const ra = std.stages.findIndex((s) => s.id === a.stageId);
        const rb = std.stages.findIndex((s) => s.id === b.stageId);
        expect(ra).toBeLessThanOrEqual(rb);
      }
    }
  });

  it("puts every control in exactly one phase", () => {
    const phases = planPhases(std.controls, std, 4);
    const ids = phases.flatMap((p) => p.controls.map((c) => c.id));
    expect(ids).toHaveLength(std.controls.length);
    expect(new Set(ids).size).toBe(std.controls.length);
  });

  it("leaves no phase empty when there is work to spread", () => {
    const phases = planPhases(std.controls, std, 4);
    for (const p of phases) expect(p.controls.length, p.name).toBeGreaterThan(0);
  });

  it("keeps a sub-category's controls at one level in one phase", () => {
    // Splitting "Credential Hygiene L1" across two quarters means standing
    // the same work up twice.
    const phases = planPhases(std.controls, std, 4);
    const seen = new Map<string, string>();
    for (const p of phases) {
      for (const c of p.controls) {
        const key = `${c.subId}:${c.level}`;
        const existing = seen.get(key);
        if (existing !== undefined) expect(existing, key).toBe(p.name);
        else seen.set(key, p.name);
      }
    }
  });

  it("handles an empty gap list without inventing phases", () => {
    const phases = planPhases([], std, 4);
    expect(phases).toHaveLength(4);
    expect(phases.every((p) => p.controls.length === 0)).toBe(true);
  });
});
