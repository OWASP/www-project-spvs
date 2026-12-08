<script lang="ts">
  /**
   * The wrapper every chart sits in: title, subtitle, legend and a
   * "view as table" toggle, which the brief requires of every view.
   *
   * Holding this in one place is what stops twenty views from each
   * inventing their own header, and guarantees that a chart a reader
   * cannot interpret always has a table they can.
   */
  import type { Snippet } from "svelte";

  interface LegendItem {
    key: string;
    label: string;
    color: string;
    /** Non-colour encoding (the status glyph), so the legend itself survives greyscale and colour-blindness. */
    glyph?: string;
    count?: number;
  }

  let {
    title,
    subtitle = "",
    legend = [],
    note = "",
    chart,
    table,
  }: {
    title: string;
    subtitle?: string;
    legend?: LegendItem[];
    /** Shown under the legend, for caveats the reader needs at a glance. */
    note?: string;
    chart: Snippet;
    table?: Snippet;
  } = $props();

  let asTable = $state(false);
</script>

<section class="chart-frame">
  <header class="chart-head">
    <div class="chart-heading">
      <h3 class="chart-title">{title}</h3>
      {#if subtitle}<p class="chart-sub">{subtitle}</p>{/if}
    </div>
    {#if table}
      <button class="btn btn-sm" type="button" onclick={() => (asTable = !asTable)}>
        {asTable ? "View as chart" : "View as table"}
      </button>
    {/if}
  </header>

  {#if asTable && table}
    <div class="table-wrap">{@render table()}</div>
  {:else}
    {@render chart()}
  {/if}

  {#if legend.length}
    <ul class="legend">
      {#each legend as item (item.key)}
        <li>
          <span class="swatch" style:background={item.color}></span>
          {#if item.glyph}<span class="legend-glyph" style:color={item.color}>{item.glyph}</span>{/if}
          {item.label}
          {#if item.count !== undefined}<span class="legend-count">{item.count}</span>{/if}
        </li>
      {/each}
    </ul>
  {/if}

  {#if note}<p class="chart-note">{note}</p>{/if}
</section>

<style>
  /* The explorer's card treatment: a lifted panel over the textured
     page, not a flat block. */
  .chart-frame {
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    background: var(--surface);
    box-shadow: 0 16px 40px -18px var(--shadow);
    padding: var(--space-4);
  }
  .chart-head { display: flex; align-items: flex-start; gap: var(--space-3); margin-bottom: var(--space-3); }
  .chart-heading { min-width: 0; }
  .chart-title { margin: 0; font-size: var(--text-base); }
  .chart-sub { margin: 2px 0 0; font-size: var(--text-sm); color: var(--text-muted); }
  .chart-head .btn { margin-left: auto; flex: none; }

  .legend {
    display: flex; flex-wrap: wrap; gap: var(--space-2) var(--space-4);
    margin: var(--space-4) 0 0; padding: 0; list-style: none;
    font-size: var(--text-xs); color: var(--text-muted);
  }
  .legend li { display: flex; align-items: center; gap: var(--space-2); }
  .swatch { width: 11px; height: 11px; border-radius: 3px; display: inline-block; flex: none; }
  .legend-glyph { font-weight: 700; }
  .legend-count { font-variant-numeric: tabular-nums; opacity: 0.75; }

  .chart-note { margin: var(--space-3) 0 0; font-size: var(--text-xs); color: var(--text-muted); }
  .table-wrap { max-height: 60vh; overflow: auto; border: 1px solid var(--border); border-radius: var(--radius); }
</style>
