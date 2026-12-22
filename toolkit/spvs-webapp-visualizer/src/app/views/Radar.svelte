<script lang="ts">
  /** View 10: five stage axes, cumulative polygons for L1, L1-2, L1-3. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { scoreControls, formatPercent } from "../layers/scoring";
  import type { Level } from "../data/types";
  import ChartFrame from "../components/ChartFrame.svelte";

  const SIZE = 420, CX = SIZE / 2, CY = SIZE / 2, R = SIZE / 2 - 58;
  const layer = $derived(layerStore.current);

  const axes = $derived(standard.stages.map((s, i) => {
    const angle = -Math.PI / 2 + (i / standard.stages.length) * Math.PI * 2;
    return { id: s.id, label: s.shortName, angle,
             x: CX + Math.cos(angle) * R, y: CY + Math.sin(angle) * R,
             lx: CX + Math.cos(angle) * (R + 26), ly: CY + Math.sin(angle) * (R + 26) };
  }));

  const series = $derived(([1, 2, 3] as Level[]).map((level) => ({
    level,
    points: standard.stages.map((s, i) => {
      const controls = standard.controls.filter((c) => c.stageId === s.id && c.level <= level);
      const score = scoreControls(controls, layer);
      // Without a layer the chart shows how much of each stage each
      // cumulative band covers -- the shape of the standard itself.
      const value = layer ? score.completion ?? 0 : controls.length / s.controlIds.length;
      const angle = -Math.PI / 2 + (i / standard.stages.length) * Math.PI * 2;
      return { x: CX + Math.cos(angle) * R * value, y: CY + Math.sin(angle) * R * value, value, score };
    }),
  })));

  const poly = (pts: { x: number; y: number }[]) => pts.map((p) => `${p.x},${p.y}`).join(" ");
</script>

<ChartFrame
  title={layer ? "Completion by stage, cumulative" : "Share of each stage covered by each cumulative level"}
  subtitle={layer ? "Each ring is a target level: L1, L1-L2, L1-L3" : "Upload a workbook to replace coverage with completion"}
  note={layer ? "" : "With no assessment loaded this shows the standard's own shape: what fraction of each stage you take on by targeting each level."}
  legend={[1, 2, 3].map((l) => ({ key: String(l), label: l === 1 ? "L1" : `L1-L${l}`, color: `var(--level-${l})` }))}
>
  {#snippet chart()}
    <div class="radar-wrap">
      <svg viewBox="0 0 {SIZE} {SIZE}" role="img" aria-label="Radar of stage coverage by cumulative maturity level">
        {#each [0.25, 0.5, 0.75, 1] as ring (ring)}
          <circle cx={CX} cy={CY} r={R * ring} class="ring" />
        {/each}
        {#each axes as a (a.id)}
          <line x1={CX} y1={CY} x2={a.x} y2={a.y} class="spoke" />
          <text x={a.lx} y={a.ly} class="axis-label" text-anchor="middle" dominant-baseline="middle">{a.label}</text>
        {/each}
        {#each series as s (s.level)}
          <polygon points={poly(s.points)} fill="var(--level-{s.level})" fill-opacity="0.18"
                   stroke="var(--level-{s.level})" stroke-width="2" />
        {/each}
      </svg>
      <table class="side-table">
        <caption class="sr-only">The same numbers as the radar</caption>
        <thead><tr><th>Stage</th><th>L1</th><th>L1-L2</th><th>L1-L3</th></tr></thead>
        <tbody>
          {#each standard.stages as s, i (s.id)}
            <tr>
              <td>{s.shortName}</td>
              {#each series as ser (ser.level)}
                <td>{layer ? formatPercent(ser.points[i]!.score.completion) : `${Math.round(ser.points[i]!.value * 100)}%`}</td>
              {/each}
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/snippet}
</ChartFrame>

<style>
  .radar-wrap { display: flex; flex-wrap: wrap; gap: var(--space-5); align-items: flex-start; }
  svg { flex: 1 1 320px; max-width: 460px; height: auto; }
  .ring { fill: none; stroke: var(--border); }
  .spoke { stroke: var(--border); }
  .axis-label { font-size: 12px; fill: var(--text); font-weight: 600; }
  .side-table { flex: 1 1 18rem; border-collapse: collapse; font-size: var(--text-sm); }
  .side-table th, .side-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); font-variant-numeric: tabular-nums; }
</style>
