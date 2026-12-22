<script lang="ts">
  /**
   * View 1, the home view: every control in the standard at once.
   *
   * Five wedges sized by control count, three level bands (L1 innermost),
   * one dot per control. Colour is the control's level until a layer is
   * loaded, and its status once one is -- so uploading a workbook turns
   * the same picture into "where are we".
   *
   * Renders with the standard alone; a layer is purely additive.
   */
  import { standard } from "../../lib/standard";
  import { layerStore } from "../../layers/store.svelte";
  import { STATUS_META, STATUSES, type Status } from "../../layers/types";
  import { scoreControls, statusOf, formatPercent, formatCoverage } from "../../layers/scoring";
  import { computeWebLayout } from "./layout";

  let size = $state(720);
  let asTable = $state(false);
  let hovered = $state<string | null>(null);

  const layer = $derived(layerStore.current);
  const layout = $derived(computeWebLayout(standard, size));
  const score = $derived(scoreControls(standard.controls, layer));

  function colorFor(controlId: string, level: number): string {
    if (!layer) return `var(--level-${level})`;
    return `var(${STATUS_META[statusOf(layer, controlId)].colorVar})`;
  }

  const hoveredControl = $derived(hovered ? standard.byId.get(hovered) ?? null : null);

  /** Legend entries change meaning when a layer is loaded. */
  const legend = $derived(
    layer
      ? STATUSES.map((s) => ({
          key: s,
          label: STATUS_META[s].label,
          color: `var(${STATUS_META[s].colorVar})`,
          glyph: STATUS_META[s].glyph,
          count: score.counts[s],
        }))
      : [1, 2, 3].map((l) => ({
          key: String(l),
          label: `Level ${l}`,
          color: `var(--level-${l})`,
          glyph: undefined as string | undefined,
          count: standard.controls.filter((c) => c.level === l).length,
        })),
  );

  function onResize(node: HTMLDivElement) {
    const ro = new ResizeObserver((entries) => {
      const w = entries[0]?.contentRect.width ?? 720;
      // Square, bounded so it stays usable on a phone and does not
      // sprawl on a wide monitor.
      size = Math.max(300, Math.min(w, 760));
    });
    ro.observe(node);
    return { destroy: () => ro.disconnect() };
  }
</script>

<div class="chart-frame">
  <div class="chart-head">
    <div>
      <h3 class="chart-title">
        {layer ? "Control web — assessment status" : "Control web — the standard by level"}
      </h3>
      <p class="chart-sub">
        {#if layer}
          {formatPercent(score.completion)} complete · {formatCoverage(score)}
        {:else}
          291 controls · 5 stages · 3 maturity levels · L1 innermost
        {/if}
      </p>
    </div>
    <button class="btn btn-sm" type="button" onclick={() => (asTable = !asTable)}>
      {asTable ? "View as chart" : "View as table"}
    </button>
  </div>

  {#if asTable}
    <div class="table-wrap">
      <table class="data-table">
        <caption class="sr-only">Every SPVS control, with stage, sub-category, level and status</caption>
        <thead>
          <tr><th scope="col">Req ID</th><th scope="col">Requirement</th><th scope="col">Stage</th><th scope="col">Level</th><th scope="col">Status</th></tr>
        </thead>
        <tbody>
          {#each standard.controls as c (c.id)}
            {@const s = statusOf(layer, c.id)}
            <tr>
              <td class="mono">{c.id}</td>
              <td>{c.name}</td>
              <td>{standard.stages.find((st) => st.id === c.stageId)?.shortName}</td>
              <td>{c.level}</td>
              <td><span class="glyph" style:color={`var(${STATUS_META[s].colorVar})`}>{STATUS_META[s].glyph}</span> {STATUS_META[s].label}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {:else}
    <div class="chart-body" use:onResize>
      <svg
        viewBox="0 0 {size} {size}"
        width={size}
        height={size}
        role="img"
        aria-label="Control web: {standard.controls.length} SPVS controls arranged in five stage wedges and three maturity level rings"
      >
        <!-- sub-category separators, drawn under the dots -->
        {#each layout.dividers as d, i (i)}
          <line x1={d.x1} y1={d.y1} x2={d.x2} y2={d.y2} class="divider" />
        {/each}

        <!-- level band guides -->
        {#each layout.bands as b (b.level)}
          <circle cx={layout.cx} cy={layout.cy} r={b.outer} class="band-guide" />
        {/each}

        {#each layout.dots as dot (dot.id)}
          <circle
            cx={dot.cx}
            cy={dot.cy}
            r={hovered === dot.id ? dot.r * 1.9 : dot.r}
            fill={colorFor(dot.id, dot.level)}
            class="dot"
            class:dimmed={hovered !== null && hovered !== dot.id}
            onmouseenter={() => (hovered = dot.id)}
            onmouseleave={() => (hovered = null)}
            role="presentation"
          />
        {/each}

        {#each layout.wedges as w (w.stageId)}
          <text
            x={w.labelX}
            y={w.labelY}
            class="wedge-label"
            text-anchor={w.anchor}
            font-size={w.fontSize}
            dominant-baseline="middle"
          >{w.label} <tspan class="wedge-count">{w.count}</tspan></text>
        {/each}

        <text x={layout.cx} y={layout.cy - 8} class="hub-main" text-anchor="middle">
          {layer ? formatPercent(score.completion) : standard.controls.length}
        </text>
        <text x={layout.cx} y={layout.cy + 12} class="hub-sub" text-anchor="middle">
          {layer ? "complete" : "controls"}
        </text>
      </svg>

      <div class="hover-card" aria-live="polite">
        {#if hoveredControl}
          <strong class="mono">{hoveredControl.id}</strong>
          <span>{hoveredControl.name}</span>
          <span class="hover-meta">
            Level {hoveredControl.level}
            {#if layer}· {STATUS_META[statusOf(layer, hoveredControl.id)].label}{/if}
          </span>
        {:else}
          <span class="hover-empty">Hover a control to see it</span>
        {/if}
      </div>
    </div>
  {/if}

  <ul class="legend">
    {#each legend as item (item.key)}
      <li>
        <span class="swatch" style:background={item.color}></span>
        {#if item.glyph}<span class="legend-glyph" style:color={item.color}>{item.glyph}</span>{/if}
        {item.label} <span class="legend-count">{item.count}</span>
      </li>
    {/each}
  </ul>
</div>

<style>
  .chart-frame {
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    background: var(--surface);
    padding: var(--space-4);
  }
  .chart-head {
    display: flex;
    align-items: flex-start;
    gap: var(--space-3);
    margin-bottom: var(--space-3);
  }
  .chart-title { margin: 0; font-size: var(--text-base); }
  .chart-sub { margin: 2px 0 0; font-size: var(--text-sm); color: var(--text-muted); }
  .chart-head .btn { margin-left: auto; }

  .chart-body { display: flex; flex-direction: column; align-items: center; gap: var(--space-3); }
  svg { max-width: 100%; height: auto; }

  .divider { stroke: var(--border); stroke-width: 1; }
  .band-guide { fill: none; stroke: var(--border); stroke-width: 1; opacity: 0.5; }

  .dot {
    cursor: pointer;
    transition: r var(--motion-fast) var(--ease), opacity var(--motion-fast) var(--ease);
  }
  /* Non-matches dim rather than disappear, so positions stay stable. */
  .dot.dimmed { opacity: 0.25; }

  .wedge-label { fill: var(--text); font-weight: 600; }
  .wedge-count { fill: var(--text-muted); font-weight: 400; }
  .hub-main { font-size: 26px; font-weight: 700; fill: var(--text); }
  .hub-sub { font-size: 11px; fill: var(--text-muted); text-transform: uppercase; letter-spacing: 0.06em; }

  .hover-card {
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    gap: var(--space-2);
    min-height: var(--tap-min);
    width: 100%;
    padding: var(--space-2) var(--space-3);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    background: var(--surface-2);
    font-size: var(--text-sm);
  }
  .hover-meta, .hover-empty { color: var(--text-muted); font-size: var(--text-xs); }

  .legend {
    display: flex;
    flex-wrap: wrap;
    gap: var(--space-2) var(--space-4);
    margin: var(--space-4) 0 0;
    padding: 0;
    list-style: none;
    font-size: var(--text-xs);
    color: var(--text-muted);
  }
  .legend li { display: flex; align-items: center; gap: var(--space-2); }
  .swatch { width: 11px; height: 11px; border-radius: 3px; display: inline-block; }
  .legend-glyph { font-weight: 700; }
  .legend-count { font-variant-numeric: tabular-nums; opacity: 0.75; }

  .table-wrap { max-height: 60vh; overflow: auto; border: 1px solid var(--border); border-radius: var(--radius); }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th, .data-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); }
  .data-table thead th { position: sticky; top: 0; background: var(--surface); }
  .mono { font-family: var(--font-mono); font-size: var(--text-xs); }
  .glyph { font-weight: 700; }
</style>
