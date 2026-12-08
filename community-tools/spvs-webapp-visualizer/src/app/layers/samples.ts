/**
 * Synthetic peer layers for the peer-overlay view.
 *
 * **This is invented data, not SPVS content.** Every layer carries
 * `sample: true`, which the UI renders as a "Sample data" flag on the row
 * and which every export repeats. Five are shipped because the peer
 * median is hidden below five, and a feature that cannot be seen cannot
 * be reviewed.
 *
 * Generated deterministically from the control list so the same peer has
 * the same profile on every load, and so this file stays small rather
 * than hard-coding 291 entries five times.
 */

import { standard } from "../lib/standard";
import type { Layer, LayerEntry, Status } from "./types";

interface PeerProfile {
  name: string;
  /** Rough share of controls met, per level, 0-1. */
  strength: [number, number, number];
  seed: number;
}

const PROFILES: PeerProfile[] = [
  { name: "Peer A — platform team", strength: [0.82, 0.41, 0.12], seed: 17 },
  { name: "Peer B — regulated fintech", strength: [0.94, 0.67, 0.38], seed: 29 },
  { name: "Peer C — early-stage startup", strength: [0.38, 0.11, 0.03], seed: 41 },
  { name: "Peer D — enterprise, mid-programme", strength: [0.71, 0.52, 0.21], seed: 53 },
  { name: "Peer E — open-source project", strength: [0.56, 0.27, 0.09], seed: 67 },
];

/** Deterministic 0-1 from an id and a seed. No Math.random: positions and
 *  profiles must be identical on every load. */
function hashUnit(id: string, seed: number): number {
  let h = seed;
  for (let i = 0; i < id.length; i++) h = (h * 31 + id.charCodeAt(i)) >>> 0;
  return (h % 10000) / 10000;
}

function buildPeer(profile: PeerProfile, index: number): Layer {
  const entries: Record<string, LayerEntry> = Object.create(null) as Record<string, LayerEntry>;

  for (const c of standard.controls) {
    const r = hashUnit(c.id, profile.seed);
    const met = profile.strength[c.level - 1] ?? 0;
    let status: Status;
    if (r < met) status = "met";
    else if (r < met + 0.12) status = "partial";
    else if (r < met + 0.17) status = "not_applicable";
    else status = "not_met";

    entries[c.id] = { status, note: "", evidence: [], owner: "", reviewed: null };
  }

  return {
    schema: 1,
    spvsVersion: standard.version,
    id: `sample-peer-${index + 1}`,
    name: profile.name,
    type: "peer",
    team: profile.name,
    date: "2026-01-01",
    sample: true,
    source: "sample",
    entries,
  };
}

export const SAMPLE_PEERS: Layer[] = PROFILES.map(buildPeer);
