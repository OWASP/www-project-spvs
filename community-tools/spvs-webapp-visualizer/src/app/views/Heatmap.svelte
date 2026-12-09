<script lang="ts">
  /** View 5: where the standard is dense or thin. 48 sub-categories x 3 levels. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { subCategoryRows } from "../lib/viewdata";
  import { formatPercent } from "../layers/scoring";
  import ChartFrame from "../components/ChartFrame.svelte";

  let sortBy = $state<"id" | "count">("id");
  const layer = $derived(layerStore.current);
  const rows = $derived(
    sortBy === "id"
      ? subCategoryRows(standard, layer)
      : [...subCategoryRows(standard, layer)].sort((a, b) => b.total - a.total),
  );
  const max = $derived(Math.max(...rows.map((r) => Math.max(r.byLevel[1].length, r.byLevel[2].length, r.byLevel[3].length))));
  function shade(n: number): string {
    if (n === 0) return "var(--surface-2)";
    return `color-mix(in srgb, var(--accent) ${Math.round((n / max) * 85) + 15}%, transparent)`;
  }
</script>

<ChartFrame
  title="Control density by sub-category and level"
  subtitle="{rows.length} sub-categories. Darker means more controls at that level."
  note="Counts are the standard's own shape, not your progress. A dense cell is where the standard asks for most work, which is not the same as where you are furthest behind."
  legend={[1, 2, 3].map((l) => ({ key: String(l), label: `Level ${l}`, color: `var(--level-${l})`, count: standard.controls.filter((c) => c.level === l).length }))}
>
  {#snippet chart()}
    <div class="sort-row">
      <span class="muted">Sort</span>
      <button class="btn btn-sm" class:on={sortBy === "id"} type="button" onclick={() => (sortBy = "id")}>By ID</button>
      <button class="btn btn-sm" class:on={sortBy === "count"} type="button" onclick={() => (sortBy = "count")}>By count</button>
    </div>
    <div class="grid-wrap">
      <div class="grid" role="table" aria-label="Control count by sub-category and level">
        <div class="hrow" role="row">
          <span role="columnheader">Sub-category</span>
          <span role="columnheader" class="num">L1</span>
          <span role="columnheader" class="num">L2</span>
          <span role="columnheader" class="num">L3</span>
          <span role="columnheader" class="num">All</span>
          {#if layer}<span role="columnheader" class="num">Done</span>{/if}
        </div>
        {#each rows as r (r.sub.id)}
          <div class="row" role="row">
            <span class="name" role="cell"><span class="mono">{r.sub.id}</span> {r.sub.name}</span>
            {#each [1, 2, 3] as l (l)}
              <span class="cell num" role="cell" style:background={shade(r.byLevel[l as 1 | 2 | 3].length)}>
                {r.byLevel[l as 1 | 2 | 3].length || ""}
              </span>
            {/each}
            <span class="num total" role="cell">{r.total}</span>
            {#if layer}<span class="num" role="cell">{formatPercent(r.score.completion)}</span>{/if}
          </div>
        {/each}
      </div>
    </div>
  {/snippet}

  {#snippet table()}
    <table class="data-table">
      <thead><tr><th>Sub-category</th><th>Stage</th><th>L1</th><th>L2</th><th>L3</th><th>Total</th></tr></thead>
      <tbody>
        {#each rows as r (r.sub.id)}
          <tr><td class="mono">{r.sub.id}</td><td>{r.stageShort}</td>
          <td>{r.byLevel[1].length}</td><td>{r.byLevel[2].length}</td><td>{r.byLevel[3].length}</td><td>{r.total}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .sort-row { display: flex; align-items: center; gap: var(--space-2); margin-bottom: var(--space-3); font-size: var(--text-xs); }
  .muted { color: var(--text-muted); }
  .btn.on { border-color: var(--accent); color: var(--accent); }
  .grid-wrap { max-height: 62vh; overflow: auto; border: 1px solid var(--border); border-radius: var(--radius); }
  .grid { display: grid; font-size: var(--text-sm); }
  .hrow, .row { display: grid; grid-template-columns: minmax(12rem, 1fr) repeat(4, 3.2rem) auto; align-items: stretch; }
  .hrow { position: sticky; top: 0; background: var(--surface); border-bottom: 1px solid var(--border); font-size: var(--text-xs); color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
  .hrow span, .row span { padding: var(--space-2); border-bottom: 1px solid var(--border); }
  .num { text-align: center; font-variant-numeric: tabular-nums; }
  .cell { display: flex; align-items: center; justify-content: center; }
  .total { font-weight: 600; }
  .name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .mono { font-family: var(--font-mono); font-size: var(--text-xs); color: var(--text-muted); }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th, .data-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); }
  .data-table thead th { position: sticky; top: 0; background: var(--surface); }
</style>
