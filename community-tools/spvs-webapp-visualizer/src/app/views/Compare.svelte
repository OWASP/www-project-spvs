<script lang="ts">
  /**
   * Scope diff: what changes between two target levels.
   *
   * With no layer loaded it still answers a real question about the
   * standard itself -- comparing the standard against itself rather than
   * against a team.
   */
  import { standard } from "../lib/standard";
  import type { Level } from "../data/types";
  import ChartFrame from "../components/ChartFrame.svelte";

  let a = $state<Level>(1);
  let b = $state<Level>(2);
  const added = $derived(standard.controls.filter((c) => c.level > a && c.level <= b));
  const removed = $derived(standard.controls.filter((c) => c.level > b && c.level <= a));

  const legend = [
    { key: "added", label: "Added at this target", color: "var(--status-met)", glyph: "+" },
    { key: "removed", label: "Dropped at this target", color: "var(--status-not-met)", glyph: "−" },
  ];
</script>

<ChartFrame
  title="Scope diff"
  subtitle="What changes between a target of L{a} and L{b}"
  note="Compares which controls each target level brings into scope. Load assessments to diff them against each other."
  {legend}
>
  {#snippet chart()}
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
  {/snippet}
</ChartFrame>

<style>
  .diff-summary { display: flex; gap: var(--space-3); margin-bottom: var(--space-4); }
  .box { flex: 1; padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
  .box strong { display: block; font-size: var(--text-xl); font-variant-numeric: tabular-nums; }
  .box span { font-size: var(--text-xs); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
  .added { color: var(--status-met); font-weight: 650; }
  .removed { color: var(--status-not-met); font-weight: 650; }
</style>
