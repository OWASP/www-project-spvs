/**
 * Scenarios are this tool's own illustrations, not SPVS content, so the
 * one thing that must never slip is a citation to a control that does
 * not exist. The brief makes that a build gate; this is the gate.
 */

import { describe, expect, it } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import { resolve } from "node:path";
import { parseStandard } from "../app/data/parse";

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
