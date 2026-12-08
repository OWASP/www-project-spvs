<script lang="ts">
  /** View 6: tags as nodes, edges weighted by shared controls. */
  import { standard } from "../lib/standard";
  import { tagGraph } from "../lib/viewdata";
  import ChartFrame from "../components/ChartFrame.svelte";

  const SIZE = 620;
  const C = SIZE / 2;
  const { nodes, edges } = tagGraph(standard);
  let threshold = $state(8);
  let expanded = $state<string | null>(null);

  // Deterministic radial placement, not a force simulation: the brief
  // requires the same item in the same place on every load, and a force
  // layout settles differently each run.
  const placed = nodes.map((n, i) => {
    const angle = -Math.PI / 2 + (i / nodes.length) * Math.PI * 2;
    const r = C - 70;
    return {
      ...n,
      x: C + Math.cos(angle) * r,
      y: C + Math.sin(angle) * r,
      lx: C + Math.cos(angle) * (r + 22),
      ly: C + Math.sin(angle) * (r + 22),
    };
  });
  const byId = new Map(placed.map((p) => [p.id, p]));
  const maxCount = Math.max(...nodes.map((n) => n.count));

  const shown = $derived(edges.filter((e) => e.weight >= threshold));
  const expandedControls = $derived(
    expanded === null ? [] : standard.controls.filter((c) => c.tags.includes(expanded as string)),
  );

  const legend = [
    { key: "tag", label: "Tag (circle size = control count)", color: "var(--level-2)" },
    { key: "selected", label: "Selected tag", color: "var(--accent)" },
  ];
</script>

<ChartFrame
  title="Tag constellation"
  subtitle="{nodes.length} tags · {shown.length} of {edges.length} co-occurrences shown"
  note="Edges join tags that appear on the same control. Weak edges are hidden by default and all 291 controls are never drawn at once — select a tag to list its controls."
  {legend}
>
  {#snippet chart()}
    <div class="vrow">
      <label for="thr" class="vmuted">Minimum shared controls</label>
      <input id="thr" type="range" min="2" max="40" bind:value={threshold} />
      <span class="vmono">{threshold}</span>
    </div>
    <svg viewBox="0 0 {SIZE} {SIZE}" role="img" aria-label="Tag co-occurrence network">
      {#each shown as e (e.a + e.b)}
        {@const a = byId.get(e.a)}
        {@const b = byId.get(e.b)}
        {#if a && b}
          <line
            x1={a.x} y1={a.y} x2={b.x} y2={b.y}
            class="edge"
            class:hot={expanded === e.a || expanded === e.b}
            stroke-width={Math.min(6, e.weight / 8)}
          />
        {/if}
      {/each}
      {#each placed as n (n.id)}
        <circle
          cx={n.x} cy={n.y}
          r={6 + (n.count / maxCount) * 16}
          class="node"
          class:on={expanded === n.id}
          onclick={() => (expanded = expanded === n.id ? null : n.id)}
          role="presentation"
        >
          <title>{n.id}: {n.count} controls</title>
        </circle>
        <text x={n.lx} y={n.ly} class="tlabel" text-anchor={n.lx > C ? "start" : "end"} dominant-baseline="middle"
          >{n.id}</text
        >
      {/each}
    </svg>
    {#if expanded}
      <div class="panel">
        <h4>{expanded} <span class="vmuted">{expandedControls.length} controls</span></h4>
        <ul>
          {#each expandedControls as c (c.id)}
            <li><span class="vmono">{c.id}</span> {c.name}</li>
          {/each}
        </ul>
      </div>
    {/if}
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Tag</th><th class="num">Controls</th></tr></thead>
      <tbody>
        {#each nodes as n (n.id)}<tr><td>{n.id}</td><td class="num">{n.count}</td></tr>{/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  svg { display: block; margin: 0 auto; max-width: 100%; height: auto; }
  .edge { stroke: var(--border-strong); stroke-opacity: 0.5; }
  .edge.hot { stroke: var(--accent); stroke-opacity: 0.9; }
  .node { fill: var(--level-2); cursor: pointer; }
  .node.on { fill: var(--accent); }
  .tlabel { font-size: 10px; fill: var(--text-muted); }
  .panel { margin-top: var(--space-4); padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
  .panel h4 { margin: 0 0 var(--space-2); font-size: var(--text-sm); }
  .panel ul { list-style: none; margin: 0; padding: 0; max-height: 28vh; overflow: auto; font-size: var(--text-xs); }
  .panel li { padding: 2px 0; }
</style>
