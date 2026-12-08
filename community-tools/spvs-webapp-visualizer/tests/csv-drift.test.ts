/**
 * The bundled CSV must stay byte-identical to the canonical file.
 *
 * The app ships its own copy so the built page is self-contained, which
 * means the copy can drift from the standard with nothing to notice.
 * This is that notice.
 */

import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const bundled = fileURLToPath(new URL("../data/OWASP_SPVS_2.0_-en_Requirements.csv", import.meta.url));
const canonical = fileURLToPath(new URL("../../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv", import.meta.url));

describe("bundled CSV provenance", () => {
  it("is byte-identical to 2.0/OWASP_SPVS_2.0_-en_Requirements.csv", () => {
    expect(readFileSync(bundled)).toEqual(readFileSync(canonical));
  });

  it("records the source commit in SOURCE.txt", () => {
    const source = readFileSync(fileURLToPath(new URL("../data/SOURCE.txt", import.meta.url)), "utf8");
    expect(source).toMatch(/source commit [0-9a-f]{40}/);
  });
});
