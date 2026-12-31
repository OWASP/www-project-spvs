/**
 * localStorage persistence: reviveLayer() treats stored data as untrusted,
 * same as an upload (see store.svelte.ts). This file exercises that
 * boundary through the public layerStore API, since reviveLayer itself is
 * not exported.
 */

import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { layerStore } from "../app/layers/store.svelte";

const STORAGE_KEY = "spvs_viz_layer_v1";

beforeEach(() => {
  localStorage.clear();
});

afterEach(() => {
  localStorage.clear();
});

describe("layerStore.load", () => {
  it("revives a well-formed layer", () => {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        schema: 1,
        spvsVersion: "2.0",
        id: "abc",
        name: "Test",
        type: "assessment",
        team: "",
        date: "2026-01-01",
        source: "manual",
        entries: { "V1.1.1": { status: "met", note: "", evidence: [], owner: "", reviewed: null } },
      }),
    );
    layerStore.load();
    expect(layerStore.current?.entries["V1.1.1"]?.status).toBe("met");
  });

  it("drops __proto__/constructor/prototype entry keys", () => {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        schema: 1,
        spvsVersion: "2.0",
        id: "abc",
        name: "Test",
        type: "assessment",
        team: "",
        date: "2026-01-01",
        entries: { "__proto__": { status: "met", note: "", evidence: [], owner: "", reviewed: null } },
      }),
    );
    layerStore.load();
    expect(Object.keys(layerStore.current?.entries ?? {})).toHaveLength(0);
  });

  it("falls back to not_assessed for a status that is a string but not a known Status", () => {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        schema: 1,
        spvsVersion: "2.0",
        id: "abc",
        name: "Test",
        type: "assessment",
        team: "",
        date: "2026-01-01",
        entries: { "V1.1.1": { status: "__proto__", note: "", evidence: [], owner: "", reviewed: null } },
      }),
    );
    layerStore.load();
    expect(layerStore.current?.entries["V1.1.1"]?.status).toBe("not_assessed");
  });
});
