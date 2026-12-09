/**
 * The active assessment layer, and its persistence.
 *
 * Design rule for the whole app: **the standard is always loaded, a layer
 * never has to be.** Every view renders the 291 controls by default and
 * treats a layer as an overlay. There is no empty state to get past.
 *
 * Assessment data lives only in this browser. It is never put in the URL
 * (URLs leak into chat logs, history and referrer headers) and never
 * sent anywhere -- the page's CSP permits no network destination at all.
 */

import { isStatus, type Layer } from "./types";

const STORAGE_KEY = "spvs_viz_layer_v1";

export interface StorageWarning {
  message: string;
  kind: "quota" | "unavailable" | "corrupt";
}

class LayerStore {
  /** The active layer, or null when only the standard is loaded. */
  current = $state<Layer | null>(null);
  /** Shown as a banner when persistence fails, rather than failing silently. */
  warning = $state<StorageWarning | null>(null);

  load(): void {
    let raw: string | null = null;
    try {
      raw = localStorage.getItem(STORAGE_KEY);
    } catch {
      // Opening the file directly can give the page an opaque origin with
      // no storage at all. Say so when the user actually saves something,
      // not on a cold start with nothing to lose.
      return;
    }
    if (!raw) return;

    try {
      const parsed: unknown = JSON.parse(raw);
      this.current = reviveLayer(parsed);
    } catch {
      this.warning = {
        kind: "corrupt",
        message: "Saved assessment data could not be read, so this session started from the standard only.",
      };
    }
  }

  set(layer: Layer | null): void {
    this.current = layer;
    this.persist();
  }

  clear(): void {
    this.current = null;
    this.warning = null;
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      /* nothing to remove */
    }
  }

  private persist(): void {
    try {
      if (this.current === null) localStorage.removeItem(STORAGE_KEY);
      else localStorage.setItem(STORAGE_KEY, JSON.stringify(this.current));
      this.warning = null;
    } catch (err) {
      const quota = err instanceof DOMException && (err.name === "QuotaExceededError" || err.code === 22);
      this.warning = quota
        ? { kind: "quota", message: "Browser storage is full, so changes are no longer being saved. Export to keep this assessment." }
        : {
            kind: "unavailable",
            message:
              "This browser is not saving changes (storage is unavailable, which is common when opening a file " +
              "directly from disk). Your assessment is held in memory for this tab only.",
          };
    }
  }
}

/**
 * Validate anything read back from storage.
 *
 * Stored data gets the same treatment as an upload: it may have been
 * written by an older version or edited by hand.
 */
function reviveLayer(value: unknown): Layer | null {
  if (!value || typeof value !== "object") return null;
  const v = value as Record<string, unknown>;
  if (v["schema"] !== 1 || typeof v["entries"] !== "object" || v["entries"] === null) return null;

  const entries: Layer["entries"] = Object.create(null) as Layer["entries"];
  for (const [id, raw] of Object.entries(v["entries"] as Record<string, unknown>)) {
    // Prototype-polluting keys are dropped outright.
    if (id === "__proto__" || id === "constructor" || id === "prototype") continue;
    if (!raw || typeof raw !== "object") continue;
    const e = raw as Record<string, unknown>;
    entries[id] = {
      // A string that merely isn't one of the known Status literals (e.g.
      // "__proto__", or just stale data from an older version) must not
      // reach scoring, which indexes STATUS_META and counts by status.
      status: isStatus(e["status"]) ? e["status"] : "not_assessed",
      note: typeof e["note"] === "string" ? e["note"] : "",
      evidence: Array.isArray(e["evidence"]) ? e["evidence"].filter((x): x is string => typeof x === "string") : [],
      owner: typeof e["owner"] === "string" ? e["owner"] : "",
      reviewed: typeof e["reviewed"] === "string" ? e["reviewed"] : null,
    };
  }

  return {
    schema: 1,
    spvsVersion: typeof v["spvsVersion"] === "string" ? v["spvsVersion"] : "2.0",
    id: typeof v["id"] === "string" ? v["id"] : crypto.randomUUID(),
    name: typeof v["name"] === "string" ? v["name"] : "Assessment",
    type: v["type"] === "target" || v["type"] === "peer" ? v["type"] : "assessment",
    team: typeof v["team"] === "string" ? v["team"] : "",
    date: typeof v["date"] === "string" ? v["date"] : new Date().toISOString().slice(0, 10),
    source: v["source"] === "workbook" || v["source"] === "json" || v["source"] === "sample" ? v["source"] : "manual",
    entries,
  };
}

export const layerStore = new LayerStore();
