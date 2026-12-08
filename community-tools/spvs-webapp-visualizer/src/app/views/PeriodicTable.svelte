<script lang="ts">
  /** View 4: 291 tiles grouped by stage and sub-category. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { STATUS_META } from "../layers/types";
  import { statusOf } from "../layers/scoring";
  import ChartFrame from "../components/ChartFrame.svelte";

  const layer = $derived(layerStore.current);
  const legend = $derived(
    layer
      ? Object.entries(STATUS_META).map(([k, m]) => ({ key: k, label: m.label, color: `var(${m.colorVar})`, glyph: m.glyph }))
      : [1, 2, 3].map((l) => ({ key: String(l), label: `Level ${l}`, color: `var(--level-${l})` })),
  );
  function tint(id: string, level: number): string {
    if (!layer) return `var(--level-${level})`;
    return `var(${STATUS_META[statusOf(layer, id)].colorVar})`;
  }
  function ink(id: string, level: number): string {
    if (!layer) return `var(--level-${level}-ink)`;
    return statusOf(layer, id) === "not_assessed" ? "var(--text)" : "#fff";
  }
</script>

<ChartFrame
  title={layer ? "Every control, coloured by status" : "Every control, coloured by level"}
  subtitle="{standard.controls.length} controls grouped by stage, then sub-category"
  {legend}
>
  {#snippet chart()}
    <div class="stages">
      {#each standard.stages as stage (stage.id)}
        <section class="stage">
          <h4 class="stage-name">{stage.name} <span class="muted">{stage.controlIds.length}</span></h4>
          {#each stage.subCategoryIds as subId (subId)}
            {@const sub = standard.subCategories.find((s) => s.id === subId)}
            <div class="sub">
              <div class="sub-name"><span class="mono">{subId}</span> {sub?.name}</div>
              <div class="tiles">
                {#each sub?.controlIds ?? [] as cid (cid)}
                  {@const c = standard.byId.get(cid)}
                  {#if c}
                    <span class="tile" style:background={tint(c.id, c.level)} style:color={ink(c.id, c.level)}
                          title="{c.id} — {c.name} (Level {c.level})">{c.id.replace(/^V/, "")}</span>
                  {/if}
                {/each}
              </div>
            </div>
          {/each}
        </section>
      {/each}
    </div>
  {/snippet}

  {#snippet table()}
    <table class="data-table">
      <thead><tr><th>Req ID</th><th>Requirement</th><th>Sub-category</th><th>Level</th></tr></thead>
      <tbody>
        {#each standard.controls as c (c.id)}
          <tr><td class="mono">{c.id}</td><td>{c.name}</td><td>{c.subId}</td><td>{c.level}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .stages { display: flex; flex-direction: column; gap: var(--space-5); }
  .stage-name { margin: 0 0 var(--space-2); font-size: var(--text-sm); }
  .muted { color: var(--text-muted); font-weight: 400; }
  .sub { margin-bottom: var(--space-3); }
  .sub-name { font-size: var(--text-xs); color: var(--text-muted); margin-bottom: var(--space-1); }
  .tiles { display: flex; flex-wrap: wrap; gap: 3px; }
  .tile {
    display: inline-flex; align-items: center; justify-content: center;
    min-width: 3.1rem; padding: 3px 5px; border-radius: var(--radius-sm);
    font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600;
  }
  .mono { font-family: var(--font-mono); }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th, .data-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); }
  .data-table thead th { position: sticky; top: 0; background: var(--surface); }
</style>
