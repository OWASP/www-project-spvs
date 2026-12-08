/**
 * The counts the brief specifies, asserted against the bundled CSV.
 *
 * These are not redundant with the parser's own tests. They are a tripwire
 * on the *data*: if a future requirements CSV changes the shape of the
 * standard, this fails loudly instead of the app quietly rendering a
 * different picture and every chart still looking plausible.
 */

import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { parseStandard } from "../src/data/parse";
import { matchesNistId } from "../src/data/ids";

const csv = readFileSync(
  fileURLToPath(new URL("../data/OWASP_SPVS_2.0_-en_Requirements.csv", import.meta.url)),
  "utf8",
);
const std = parseStandard(csv);

describe("shape of the standard", () => {
  it("has 291 controls", () => {
    expect(std.controls).toHaveLength(291);
  });

  it("has 5 stages and 48 sub-categories", () => {
    expect(std.stages.map((s) => s.id)).toEqual(["V1", "V2", "V3", "V4", "V5"]);
    expect(std.subCategories).toHaveLength(48);
  });

  // The brief's table, verbatim.
  it.each([
    ["V1", "Plan", 28, 28, 8, 64],
    ["V2", "Develop", 13, 25, 1, 39],
    ["V3", "Integrate (CI*)", 32, 49, 20, 101],
    ["V4", "Release (CD*)", 7, 22, 13, 42],
    ["V5", "Operate", 5, 22, 18, 45],
  ])("%s %s has %i/%i/%i controls by level, %i total", (id, name, l1, l2, l3, total) => {
    const stage = std.stages.find((s) => s.id === id);
    expect(stage?.name).toBe(name);
    const inStage = std.controls.filter((c) => c.stageId === id);
    expect(inStage.filter((c) => c.level === 1)).toHaveLength(l1 as number);
    expect(inStage.filter((c) => c.level === 2)).toHaveLength(l2 as number);
    expect(inStage.filter((c) => c.level === 3)).toHaveLength(l3 as number);
    expect(inStage).toHaveLength(total as number);
  });

  it("totals 85 / 146 / 60 by level", () => {
    expect(std.controls.filter((c) => c.level === 1)).toHaveLength(85);
    expect(std.controls.filter((c) => c.level === 2)).toHaveLength(146);
    expect(std.controls.filter((c) => c.level === 3)).toHaveLength(60);
  });

  it("gives every control exactly one level", () => {
    // parseStandard throws on 0 or 2+, so reaching here already proves it;
    // this pins the resulting values to the legal set.
    expect(new Set(std.controls.map((c) => c.level))).toEqual(new Set([1, 2, 3]));
  });
});

describe("framework mappings", () => {
  it("leaves 81 controls unmapped to CICD, 71 to SSDF, 0 to 800-53", () => {
    expect(std.controls.filter((c) => c.cicd.length === 0)).toHaveLength(81);
    expect(std.controls.filter((c) => c.ssdf.length === 0)).toHaveLength(71);
    expect(std.controls.filter((c) => c.nist80053.length === 0)).toHaveLength(0);
  });

  it("matches SA-15 to exactly V1.1.1, V1.1.2, V1.1.9, V4.3.1", () => {
    const hits = std.controls
      .filter((c) => c.nist80053.some((id) => matchesNistId(id, "SA-15")))
      .map((c) => c.id);
    expect(hits).toEqual(["V1.1.1", "V1.1.2", "V1.1.9", "V4.3.1"]);
  });

  it("does not confuse CM-10 with CM-10(1)", () => {
    // SA-15 happens to give the same answer with or without enhancement
    // matching, so it does not actually exercise the rule. CM-10 does:
    // both the base and the enhancement appear in this file.
    const base = std.controls.filter((c) => c.nist80053.some((id) => matchesNistId(id, "CM-10")));
    const enh = std.controls.filter((c) => c.nist80053.some((id) => matchesNistId(id, "CM-10(1)")));
    expect(base.length).toBeGreaterThan(0);
    expect(enh.length).toBeGreaterThan(0);
    expect(base.map((c) => c.id)).not.toEqual(enh.map((c) => c.id));

    const widened = std.controls.filter((c) =>
      c.nist80053.some((id) => matchesNistId(id, "CM-10", true)),
    );
    expect(widened.length).toBeGreaterThan(base.length);
  });

  it("uses all ten CICD risks", () => {
    expect(std.cicd).toEqual([
      "CICD-SEC-1", "CICD-SEC-2", "CICD-SEC-3", "CICD-SEC-4", "CICD-SEC-5",
      "CICD-SEC-6", "CICD-SEC-7", "CICD-SEC-8", "CICD-SEC-9", "CICD-SEC-10",
    ]);
  });
});

describe("naming and provenance", () => {
  it("keeps Credential Hygiene distinguishable as V2.5 and V3.4", () => {
    const dupes = std.subCategories.filter((s) => s.name === "Credential Hygiene");
    expect(dupes.map((s) => s.id)).toEqual(["V2.5", "V3.4"]);
  });

  it("shortens only the footnoted stage names for charts", () => {
    expect(std.stages.map((s) => s.shortName)).toEqual([
      "Plan", "Develop", "Integrate", "Release", "Operate",
    ]);
  });

  it("gives a null sourceReqId to exactly the 2.0 controls", () => {
    const noSource = std.controls.filter((c) => c.sourceReqId === null).map((c) => c.id);
    const v20 = std.controls.filter((c) => c.sourceVersion === "2.0").map((c) => c.id);
    expect(noSource).toHaveLength(13);
    // These coincide, which is what makes view 19's "do not call it new
    // unless source_version is 2.0" rule satisfiable from this data.
    expect(noSource).toEqual(v20);
  });

  it("sorts controls numerically per segment", () => {
    const v31 = std.controls.filter((c) => c.subId === "V3.1").map((c) => c.id);
    expect(v31.slice(0, 3)).toEqual(["V3.1.1", "V3.1.2", "V3.1.3"]);
    expect(v31[v31.length - 1]).toBe("V3.1.13");
  });

  it("carries the scenario starting-point controls cited in the brief", () => {
    for (const id of ["V2.6.1", "V2.6.3", "V3.3.3", "V3.13.2", "V5.4.1"]) {
      expect(std.byId.get(id), id).toBeDefined();
    }
  });
});
