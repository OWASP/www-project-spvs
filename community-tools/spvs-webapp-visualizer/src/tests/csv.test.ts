/**
 * Tests for the hand-written CSV reader and the ID helpers.
 *
 * The reader is hand-written specifically to avoid a dependency, which
 * only holds up if it is tested harder than a library would be. Every
 * RFC 4180 corner is covered here, plus the ones that bite in practice:
 * BOM, CRLF, a quote inside an unquoted field, a trailing empty cell.
 */

import { describe, expect, it } from "vitest";
import { parseCsv, parseCsvObjects } from "../app/data/csv";
import { compareIds, matchesNistId, nistBaseId, splitMulti, stageIdOf, subIdOf } from "../app/data/ids";
import { parseStandard } from "../app/data/parse";
import { CsvError } from "../app/data/types";

describe("parseCsv", () => {
  it("reads plain rows", () => {
    expect(parseCsv("a,b\n1,2")).toEqual([["a", "b"], ["1", "2"]]);
  });

  it("keeps commas inside quotes", () => {
    expect(parseCsv('a,b\n"x, y",z')).toEqual([["a", "b"], ["x, y", "z"]]);
  });

  it("keeps newlines inside quotes", () => {
    expect(parseCsv('a\n"line1\nline2"')).toEqual([["a"], ["line1\nline2"]]);
  });

  it("unescapes doubled quotes", () => {
    expect(parseCsv('a\n"he said ""hi"""')).toEqual([["a"], ['he said "hi"']]);
  });

  it("handles CRLF", () => {
    expect(parseCsv("a,b\r\n1,2\r\n")).toEqual([["a", "b"], ["1", "2"]]);
  });

  it("handles a lone CR as a row break", () => {
    expect(parseCsv("a,b\r1,2")).toEqual([["a", "b"], ["1", "2"]]);
  });

  it("strips a UTF-8 BOM", () => {
    // Without this the first header becomes "﻿category_id" and every
    // column lookup silently misses.
    expect(parseCsv("﻿a,b\n1,2")[0]).toEqual(["a", "b"]);
  });

  it("does not invent a trailing row for a trailing newline", () => {
    expect(parseCsv("a,b\n1,2\n")).toHaveLength(2);
  });

  it("keeps a trailing empty field", () => {
    expect(parseCsv("a,b,c\n1,2,")).toEqual([["a", "b", "c"], ["1", "2", ""]]);
  });

  it("keeps an empty quoted field distinct from nothing", () => {
    expect(parseCsv('a,b\n"",x')).toEqual([["a", "b"], ["", "x"]]);
  });

  it("treats a bare quote mid-field as literal", () => {
    expect(parseCsv('a\n5" pipe')).toEqual([["a"], ['5" pipe']]);
  });

  it("returns nothing for empty input", () => {
    expect(parseCsv("")).toEqual([]);
  });
});

describe("parseCsvObjects", () => {
  it("keys cells by header", () => {
    const { rows } = parseCsvObjects("a,b\n1,2");
    expect(rows[0]).toEqual({ a: "1", b: "2" });
  });

  it("reports rows whose width differs from the header", () => {
    const { rows, malformed } = parseCsvObjects("a,b\n1,2\n3\n4,5");
    expect(rows).toHaveLength(2);
    expect(malformed).toEqual([{ row: 3, cells: 1 }]);
  });

  it("skips blank lines without reporting them", () => {
    const { rows, malformed } = parseCsvObjects("a,b\n1,2\n\n3,4\n");
    expect(rows).toHaveLength(2);
    expect(malformed).toEqual([]);
  });

  it("builds null-prototype rows so a __proto__ column cannot pollute", () => {
    const { rows } = parseCsvObjects("__proto__,a\npolluted,1");
    expect(Object.getPrototypeOf(rows[0] as object)).toBeNull();
    expect(({} as Record<string, unknown>)["polluted"]).toBeUndefined();
  });
});

describe("compareIds", () => {
  it("orders numerically per segment, not lexically", () => {
    const sorted = ["V3.1.10", "V3.1.2", "V3.1.1"].sort(compareIds);
    expect(sorted).toEqual(["V3.1.1", "V3.1.2", "V3.1.10"]);
  });

  it("orders a parent before its children", () => {
    expect(["V3.1.1", "V3.1"].sort(compareIds)).toEqual(["V3.1", "V3.1.1"]);
  });

  it("orders stages", () => {
    expect(["V10", "V2", "V1"].sort(compareIds)).toEqual(["V1", "V2", "V10"]);
  });
});

describe("splitMulti", () => {
  it("splits, trims and drops empties", () => {
    expect(splitMulti("a; b ;;c")).toEqual(["a", "b", "c"]);
  });
  it("de-duplicates, preserving first-seen order", () => {
    // A repeated mapping would otherwise double-count a control in any
    // view that sums by mapped value.
    expect(splitMulti("b; a; b")).toEqual(["b", "a"]);
  });
  it("returns an empty list for blank or missing input", () => {
    expect(splitMulti("")).toEqual([]);
    expect(splitMulti(null)).toEqual([]);
  });
});

describe("800-53 identifier matching", () => {
  it("is exact by default", () => {
    expect(matchesNistId("CM-10", "CM-10")).toBe(true);
    expect(matchesNistId("CM-10(1)", "CM-10")).toBe(false);
  });
  it("widens a base query to its enhancements when asked", () => {
    expect(matchesNistId("CM-10(1)", "CM-10", true)).toBe(true);
  });
  it("never widens an enhancement query", () => {
    // CM-10(1) can only ever mean itself.
    expect(matchesNistId("CM-10", "CM-10(1)", true)).toBe(false);
  });
  it("does not match a different control sharing a prefix", () => {
    expect(matchesNistId("CM-100", "CM-10", true)).toBe(false);
  });
  it("extracts the base id", () => {
    expect(nistBaseId("CM-10(1)")).toBe("CM-10");
    expect(nistBaseId("CM-10")).toBe("CM-10");
  });
});

describe("id derivation", () => {
  it("derives stage and sub-category", () => {
    expect(stageIdOf("V3.13.2")).toBe("V3");
    expect(subIdOf("V3.13.2")).toBe("V3.13");
  });
});

describe("parseStandard failure modes", () => {
  const header =
    "category_id,category_name,sub-category_id,sub-category_name,req_id,req_name,req_description," +
    "level 1,level 2,level 3,tags,source_version,source_req_id," +
    '"NIST 800-53 (Rev. 5, Release 5.2.0)","NIST SSDF (SP 800-218 v1.1)",OWASP_CICD_Top10';
  const row = (over: Partial<Record<string, string>> = {}): string => {
    const base: Record<string, string> = {
      category_id: "V1", category_name: "Plan", sub: "V1.1", subName: "Sub",
      req_id: "V1.1.1", req_name: "Name", desc: "Desc",
      l1: "X", l2: "", l3: "", tags: "governance", sv: "1.0", sr: "V1.1.1",
      nist: "SA-15", ssdf: "PO.3.1", cicd: "",
    };
    const v = { ...base, ...over };
    return [v.category_id, v.category_name, v.sub, v.subName, v.req_id, v.req_name, v.desc,
      v.l1, v.l2, v.l3, v.tags, v.sv, v.sr, v.nist, v.ssdf, v.cicd].join(",");
  };

  it("rejects a file missing a required column", () => {
    expect(() => parseStandard("req_id,req_name\nV1.1.1,x")).toThrow(CsvError);
    expect(() => parseStandard("req_id,req_name\nV1.1.1,x")).toThrow(/missing required column/);
  });

  it("rejects a control with no level marked", () => {
    expect(() => parseStandard(`${header}\n${row({ l1: "" })}`)).toThrow(/0 level columns marked/);
  });

  it("rejects a control with two levels marked", () => {
    expect(() => parseStandard(`${header}\n${row({ l1: "X", l2: "X" })}`)).toThrow(/2 level columns/);
  });

  it("names the offending row and control", () => {
    expect(() => parseStandard(`${header}\n${row({ l1: "" })}`)).toThrow(/row 2: V1\.1\.1/);
  });

  it("rejects duplicate req_ids", () => {
    expect(() => parseStandard(`${header}\n${row()}\n${row()}`)).toThrow(/duplicate req_id/);
  });

  it("rejects a header with no rows", () => {
    expect(() => parseStandard(header)).toThrow(/no controls/);
  });

  it("accepts a well-formed minimal file", () => {
    const std = parseStandard(`${header}\n${row()}`);
    expect(std.controls).toHaveLength(1);
    expect(std.controls[0]?.level).toBe(1);
    expect(std.stages[0]?.shortName).toBe("Plan");
  });
});
