<script lang="ts">
  /** View 2: stage, sub-category, control. Click to zoom, centre to go back. */
  import { hierarchy, partition } from "d3-hierarchy";
  import { arc } from "d3-shape";
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { STATUS_META } from "../layers/types";
  import { statusOf } from "../layers/scoring";
  import ChartFrame from "../components/ChartFrame.svelte";

  const SIZE = 560, R = SIZE / 2;
  const layer = $derived(layerStore.current);
  let focus = $state<string>("root");

  interface N { name: string; id: string; kind: "root" | "stage" | "sub" | "control"; level?: number; children?: N[] }

  const tree: N = {
    name: `SPVS ${standard.version}`, id: "root", kind: "root",
    children: standard.stages.map((s) => ({
      name: s.shortName, id: s.id, kind: "stage" as const,
      children: s.subCategoryIds.map((subId) => {
        const sub = standard.subCategories.find((x) => x.id === subId)!;
        return {
          name: sub.name, id: sub.id, kind: "sub" as const,
          children: sub.controlIds.map((cid) => {
            const c = standard.byId.get(cid)!;
            return { name: c.name, id: c.id, kind: "control" as const, level: c.level };
          }),
        };
      }),
    })),
  };

  const root = partition<N>().size([2 * Math.PI, R])(
    hierarchy(tree).sum((d) => (d.children ? 0 : 1)).sort((a, b) => (a.data.id < b.data.id ? -1 : 1)),
  );
  const all = root.descendants().filter((d) => d.depth > 0);

  const focusNode = $derived(root.descendants().find((d) => d.data.id === focus) ?? root);
  const visible = $derived(all.filter((d) => d.ancestors().some((a) => a.data.id === focus) && d.depth > focusNode.depth && d.depth <= focusNode.depth + 2));

  const a = arc<(typeof all)[number]>()
    .startAngle((d) => d.x0).endAngle((d) => d.x1)
    .innerRadius((d) => d.y0).outerRadius((d) => d.y1 - 1).padAngle(0.002);

  function rescale(d: (typeof all)[number]) {
    const f = focusNode;
    const span = f.x1 - f.x0 || 2 * Math.PI;
    const depthSpan = Math.max(1, 3 - f.depth);
    return {
      x0: ((d.x0 - f.x0) / span) * 2 * Math.PI,
      x1: ((d.x1 - f.x0) / span) * 2 * Math.PI,
      y0: ((d.depth - f.depth - 1) / depthSpan) * (R - 40) + 40,
      y1: ((d.depth - f.depth) / depthSpan) * (R - 40) + 40,
      data: d.data, depth: d.depth,
    } as unknown as (typeof all)[number];
  }

  function fill(d: { data: N }): string {
    if (d.data.kind === "control") {
      if (layer) return `var(${STATUS_META[statusOf(layer, d.data.id)].colorVar})`;
      return `var(--level-${d.data.level ?? 1})`;
    }
    const i = standard.stages.findIndex((s) => d.data.id.startsWith(s.id));
    return `var(--level-${(Math.max(0, i) % 3) + 1})`;
  }

  const crumbs = $derived(focusNode.ancestors().reverse().map((d) => ({ id: d.data.id, name: d.data.name })));
</script>

<ChartFrame
  title="Sunburst"
  subtitle="Stage, then sub-category, then control. Click a ring to zoom in."
  legend={layer
    ? Object.entries(STATUS_META).map(([k, m]) => ({ key: k, label: m.label, color: `var(${m.colorVar})`, glyph: m.glyph }))
    : [1, 2, 3].map((l) => ({ key: String(l), label: `Level ${l}`, color: `var(--level-${l})` }))}
>
  {#snippet chart()}
    <nav class="crumbs" aria-label="Breadcrumb">
      {#each crumbs as c, i (c.id)}
        {#if i > 0}<span class="sep">/</span>{/if}
        <button class="crumb" type="button" onclick={() => (focus = c.id)}>{c.name}</button>
      {/each}
    </nav>
    <svg viewBox="{-R} {-R} {SIZE} {SIZE}" role="img" aria-label="Sunburst of the standard's hierarchy">
      {#each visible as d (d.data.id)}
        {@const s = rescale(d)}
        <path d={a(s) ?? ""} fill={fill(d)} class="seg" class:clickable={d.data.kind !== "control"}
              onclick={() => { if (d.data.kind !== "control") focus = d.data.id; }}
              role="presentation">
          <title>{d.data.id} — {d.data.name}</title>
        </path>
      {/each}
      <circle r="38" class="hub" onclick={() => (focus = focusNode.parent?.data.id ?? "root")} role="presentation" />
      <text text-anchor="middle" dy="-2" class="hub-t">{focusNode.value ?? 0}</text>
      <text text-anchor="middle" dy="14" class="hub-s">controls</text>
    </svg>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Stage</th><th>Sub-category</th><th class="num">Controls</th></tr></thead>
      <tbody>
        {#each standard.subCategories as s (s.id)}
          <tr><td>{standard.stages.find((x) => x.id === s.stageId)?.shortName}</td>
          <td><span class="vmono">{s.id}</span> {s.name}</td><td class="num">{s.controlIds.length}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  svg { display: block; margin: 0 auto; max-width: 100%; height: auto; }
  .seg { stroke: var(--surface); stroke-width: 0.5; }
  .seg.clickable { cursor: pointer; }
  .seg:hover { opacity: 0.8; }
  .hub { fill: var(--surface); stroke: var(--border); cursor: pointer; }
  .hub-t { font-size: 18px; font-weight: 700; fill: var(--text); }
  .hub-s { font-size: 9px; fill: var(--text-muted); text-transform: uppercase; letter-spacing: 0.06em; }
  .crumbs { display: flex; flex-wrap: wrap; gap: var(--space-1); align-items: center; margin-bottom: var(--space-3); font-size: var(--text-sm); }
  .crumb { border: none; background: none; color: var(--accent); cursor: pointer; font: inherit; padding: 2px 4px; }
  .sep { color: var(--text-muted); }
</style>
