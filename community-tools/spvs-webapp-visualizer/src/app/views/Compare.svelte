<script lang="ts">
  /**
   * Views 13, 14 and 17 share one shape: compare scoped sets of controls
   * across stages. Which columns appear depends on `mode`.
   *
   * With no layer loaded, all three still answer a real question about
   * the standard itself rather than showing an empty state.
   */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { scoreControls, formatPercent, formatCoverage } from "../layers/scoring";
  import { SAMPLE_PEERS } from "../layers/samples";
  import type { Level } from "../data/types";
  import type { Layer } from "../layers/types";
  import ChartFrame from "../components/ChartFrame.svelte";

  let { mode }: { mode: "diff" | "teams" | "peers" } = $props();

  const layer = $derived(layerStore.current);

  // --- diff: compare two target scopes -----------------------------------
  let a = $state<Level>(1);
  let b = $state<Level>(2);
  const added = $derived(standard.controls.filter((c) => c.level > a && c.level <= b));
  const removed = $derived(standard.controls.filter((c) => c.level > b && c.level <= a));

  // --- teams / peers: one row per layer ----------------------------------
  const rows = $derived.by(() => {
    const layers: Layer[] = mode === "peers" ? [...SAMPLE_PEERS] : [];
    if (layer) layers.unshift(layer);
    return layers.map((l) => ({
      layer: l,
      overall: scoreControls(standard.controls, l),
      byStage: standard.stages.map((s) => scoreControls(standard.controls.filter((c) => c.stageId === s.id), l)),
    }));
  });

  /** Median across peers, hidden below five, as the brief requires. */
  const median = $derived.by(() => {
    if (mode !== "peers") return null;
    const peers = rows.filter((r) => r.layer.sample);
    if (peers.length < 5) return null;
    return standard.stages.map((_, i) => {
      const vals = peers.map((p) => p.byStage[i]!.completion ?? 0).sort((x, y) => x - y);
      const mid = Math.floor(vals.length / 2);
      return vals.length % 2 ? (vals[mid] as number) : ((vals[mid - 1] as number) + (vals[mid] as number)) / 2;
    });
  });

  const titles = {
    diff: "Scope diff",
    teams: "Team comparison",
    peers: "Peer overlay",
  } as const;

  // Only the diff table colours anything (the added/dropped text), so
  // only that mode gets a legend -- teams and peers have nothing to key.
  const diffLegend = [
    { key: "added", label: "Added at this target", color: "var(--status-met)", glyph: "+" },
    { key: "removed", label: "Dropped at this target", color: "var(--status-not-met)", glyph: "−" },
  ];
</script>

<ChartFrame
  title={titles[mode]}
  subtitle={mode === "diff"
    ? `What changes between a target of L${a} and L${b}`
    : rows.length === 0
      ? "Upload a workbook to compare"
      : `${rows.length} assessment${rows.length === 1 ? "" : "s"}, by stage`}
  note={mode === "peers"
    ? "Peer layers shipped with this tool are synthetic sample data, labelled on every row and in every export. The median is hidden below five peers."
    : mode === "teams"
      ? "Teams are not ranked. Completion is shown beside assessed coverage so an unfinished assessment is not read as a failing one."
      : "Compares which controls each target level brings into scope. Load assessments to diff them against each other."}
  legend={mode === "diff" ? diffLegend : []}
>
  {#snippet chart()}
    {#if mode === "diff"}
      <div class="vrow">
        <span class="vmuted">From</span>
        {#each [1, 2, 3] as l (l)}
          <button class="vchip" class:on={a === l} type="button" onclick={() => (a = l as Level)}>L{l}</button>
        {/each}
        <span class="vmuted">to</span>
        {#each [1, 2, 3] as l (l)}
          <button class="vchip" class:on={b === l} type="button" onclick={() => (b = l as Level)}>L{l}</button>
        {/each}
      </div>
      <div class="diff-summary">
        <div class="box"><strong>{added.length}</strong><span>controls added</span></div>
        <div class="box"><strong>{removed.length}</strong><span>controls dropped</span></div>
        <div class="box"><strong>{standard.controls.filter((c) => c.level <= Math.min(a, b)).length}</strong><span>unchanged</span></div>
      </div>
      <div class="vscroll">
        <table class="vtable">
          <thead><tr><th>Change</th><th>Req ID</th><th>Requirement</th><th>Stage</th><th class="num">Level</th></tr></thead>
          <tbody>
            {#each added as c (c.id)}
              <tr><td class="added">added</td><td class="vmono">{c.id}</td><td>{c.name}</td>
              <td>{standard.stages.find((s) => s.id === c.stageId)?.shortName}</td><td class="num">{c.level}</td></tr>
            {/each}
            {#each removed as c (c.id)}
              <tr><td class="removed">dropped</td><td class="vmono">{c.id}</td><td>{c.name}</td>
              <td>{standard.stages.find((s) => s.id === c.stageId)?.shortName}</td><td class="num">{c.level}</td></tr>
            {/each}
          </tbody>
        </table>
      </div>
    {:else if rows.length === 0}
      <p class="vmuted">
        No assessment loaded. Upload a filled-in audit workbook and it appears here as a row.
      </p>
    {:else}
      <div class="vscroll">
        <table class="vtable">
          <thead>
            <tr>
              <th>Assessment</th>
              {#each standard.stages as s (s.id)}<th class="num">{s.shortName}</th>{/each}
              <th class="num">Overall</th>
              <th>Coverage</th>
            </tr>
          </thead>
          <tbody>
            {#each rows as r (r.layer.id)}
              <tr>
                <td>
                  {r.layer.name}
                  {#if r.layer.sample}<span class="sample-flag">Sample data</span>{/if}
                </td>
                {#each r.byStage as s, i (i)}<td class="num">{formatPercent(s.completion)}</td>{/each}
                <td class="num"><strong>{formatPercent(r.overall.completion)}</strong></td>
                <td class="vmuted">{formatCoverage(r.overall)}</td>
              </tr>
            {/each}
            {#if median}
              <tr class="median">
                <td>Peer median</td>
                {#each median as m, i (i)}<td class="num">{formatPercent(m)}</td>{/each}
                <td class="num"></td><td></td>
              </tr>
            {/if}
          </tbody>
        </table>
      </div>
      {#if mode === "peers" && !median}
        <p class="vmuted">Median hidden: it needs at least five peer assessments.</p>
      {/if}
    {/if}
  {/snippet}
</ChartFrame>

<style>
  .diff-summary { display: flex; gap: var(--space-3); margin-bottom: var(--space-4); }
  .box { flex: 1; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
  .box strong { display: block; font-size: var(--text-xl); font-variant-numeric: tabular-nums; }
  .box span { font-size: var(--text-xs); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
  .added { color: var(--status-met); font-weight: 650; }
  .removed { color: var(--status-not-met); font-weight: 650; }
  .median td { font-weight: 650; border-top: 2px solid var(--border-strong); }
</style>
