<script lang="ts">
  /** View 7: which stages address which external risks or practices. */
  import { sankey, sankeyLinkHorizontal } from "@plotly/d3-sankey";
  import { standard } from "../lib/standard";
  import ChartFrame from "../components/ChartFrame.svelte";

  type Field = "cicd" | "ssdf" | "nist80053";
  const FIELDS: { id: Field; label: string }[] = [
    { id: "cicd", label: "OWASP CI/CD Top 10" },
    { id: "ssdf", label: "NIST SSDF" },
    { id: "nist80053", label: "NIST 800-53 family" },
  ];
  let field = $state<Field>("cicd");
  const W = 820;
  const H = 520;
  /** Room on each side for the node labels. */
  const LABEL_PAD = 108;

  /** 800-53 has 122 distinct ids; grouping by family keeps this readable. */
  const rightKey = (v: string): string => (field === "nist80053" ? (v.split("-")[0] as string) : v);

  const graph = $derived.by(() => {
    const rights = new Set<string>();
    const flows = new Map<string, number>();
    let unmapped = 0;
    for (const c of standard.controls) {
      const targets = [...new Set(c[field].map(rightKey))];
      if (targets.length === 0) {
        flows.set(c.stageId + " Unmapped", (flows.get(c.stageId + " Unmapped") ?? 0) + 1);
        unmapped++;
        continue;
      }
      // A control mapped to two targets counts in both. Said on screen.
      for (const t of targets) {
        rights.add(t);
        const key = c.stageId + " " + t;
        flows.set(key, (flows.get(key) ?? 0) + 1);
      }
    }
    const rightIds = [...rights].sort();
    if (unmapped > 0) rightIds.push("Unmapped");
    const nodes = [
      ...standard.stages.map((s) => ({ name: s.shortName, id: s.id, side: "L" as const })),
      ...rightIds.map((r) => ({ name: r, id: r, side: "R" as const })),
    ];
    const index = new Map(nodes.map((n, i) => [n.id, i]));
    const links = [...flows.entries()].map(([k, value]) => {
      const parts = k.split(" ");
      return { source: index.get(parts[0] as string) as number, target: index.get(parts[1] as string) as number, value };
    });
    return { nodes, links, unmapped };
  });

  const laid = $derived.by(() => {
    const gen = sankey<{ name: string; id: string; side: "L" | "R" }, { value: number }>()
      .nodeWidth(14)
      .nodePadding(graph.nodes.length > 30 ? 4 : 10)
      // Inset so the node labels, which sit outside the bars, have room.
      // At [1, W-1] they were drawn at a negative x and clipped away.
      .extent([
        [LABEL_PAD, 10],
        [W - LABEL_PAD, H - 10],
      ]);
    return gen({ nodes: graph.nodes.map((d) => ({ ...d })), links: graph.links.map((d) => ({ ...d })) });
  });

  const path = sankeyLinkHorizontal();
  let hovered = $state<number | null>(null);

  const legend = $derived([
    { key: "mapped", label: "Stage / mapped target", color: "var(--level-1)" },
    ...(graph.unmapped > 0 ? [{ key: "unmapped", label: "Unmapped", color: "var(--status-not-applicable)" }] : []),
  ]);
</script>

<ChartFrame
  title="Stages to {FIELDS.find((f) => f.id === field)!.label}"
  subtitle="Ribbon width is the number of controls"
  note="A control mapped to two targets is counted in both, so ribbon totals exceed {standard.controls
    .length}. Controls with no published mapping flow to Unmapped — {graph.unmapped} of them here."
  {legend}
>
  {#snippet chart()}
    <div class="vrow">
      {#each FIELDS as f (f.id)}
        <button class="btn btn-sm" class:on={field === f.id} type="button" onclick={() => (field = f.id)}>
          {f.label}
        </button>
      {/each}
    </div>
    <svg viewBox="0 0 {W} {H}" role="img" aria-label="Sankey from pipeline stages to external framework">
      {#each laid.links as l, i (i)}
        <path
          d={path(l) ?? ""}
          class="link"
          class:dim={hovered !== null && hovered !== i}
          stroke-width={Math.max(1, l.width ?? 1)}
          onmouseenter={() => (hovered = i)}
          onmouseleave={() => (hovered = null)}
          role="presentation"
        >
          <title>{(l.source as { name: string }).name} to {(l.target as { name: string }).name}: {l.value} controls</title>
        </path>
      {/each}
      {#each laid.nodes as n (n.id)}
        <rect
          x={n.x0}
          y={n.y0}
          width={(n.x1 ?? 0) - (n.x0 ?? 0)}
          height={Math.max(1, (n.y1 ?? 0) - (n.y0 ?? 0))}
          class="node"
          class:unmapped={n.id === "Unmapped"}
        />
        <text
          x={n.side === "L" ? (n.x0 ?? 0) - 6 : (n.x1 ?? 0) + 6}
          y={((n.y0 ?? 0) + (n.y1 ?? 0)) / 2}
          text-anchor={n.side === "L" ? "end" : "start"}
          dominant-baseline="middle"
          class="nlabel">{n.name}</text
        >
      {/each}
    </svg>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Stage</th><th>Target</th><th class="num">Controls</th></tr></thead>
      <tbody>
        {#each laid.links as l, i (i)}
          <tr>
            <td>{(l.source as { name: string }).name}</td>
            <td>{(l.target as { name: string }).name}</td>
            <td class="num">{l.value}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  svg { width: 100%; height: auto; }
  .link { fill: none; stroke: var(--accent); stroke-opacity: 0.28; transition: stroke-opacity var(--motion-fast) var(--ease); }
  .link:hover { stroke-opacity: 0.6; }
  .link.dim { stroke-opacity: 0.08; }
  .node { fill: var(--level-1); }
  .node.unmapped { fill: var(--status-not-applicable); }
  .nlabel { font-size: 10px; fill: var(--text); }
</style>
