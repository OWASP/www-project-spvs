<script lang="ts">
  /** View 12: ATT&CK-Navigator-style grid. One column per stage. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { STATUS_META } from "../layers/types";
  import { statusOf, scoreControls, formatPercent } from "../layers/scoring";
  import ChartFrame from "../components/ChartFrame.svelte";

  const layer = $derived(layerStore.current);
  const legend = $derived(Object.entries(STATUS_META).map(([k, m]) => ({ key: k, label: m.label, color: `var(${m.colorVar})`, glyph: m.glyph })));
</script>

<ChartFrame
  title="Control matrix"
  subtitle={layer ? `${formatPercent(scoreControls(standard.controls, layer).completion)} complete across all ${standard.controls.length} controls` : `All ${standard.controls.length} controls by stage and sub-category`}
  note="Every cell is a control. Upload a workbook to colour them by status; in-place editing arrives with the detail panel."
  legend={layer ? legend : [1, 2, 3].map((l) => ({ key: String(l), label: `Level ${l}`, color: `var(--level-${l})` }))}
>
  {#snippet chart()}
    <div class="matrix">
      {#each standard.stages as stage (stage.id)}
        <div class="col">
          <h4 class="col-h">{stage.shortName}<span class="vmuted"> {stage.controlIds.length}</span></h4>
          {#each stage.subCategoryIds as subId (subId)}
            {@const sub = standard.subCategories.find((s) => s.id === subId)}
            <div class="group">
              <div class="group-h" title={sub?.name}><span class="vmono">{subId}</span> {sub?.name}</div>
              {#each sub?.controlIds ?? [] as cid (cid)}
                {@const c = standard.byId.get(cid)}
                {#if c}
                  {@const s = statusOf(layer, c.id)}
                  <div class="cell" title="{c.id} — {c.name}"
                       style:border-left-color={layer ? `var(${STATUS_META[s].colorVar})` : `var(--level-${c.level})`}>
                    <span class="vmono">{c.id}</span>
                    <span class="cell-name">{c.name}</span>
                    {#if layer}<span class="cell-glyph" style:color={`var(${STATUS_META[s].colorVar})`}>{STATUS_META[s].glyph}</span>{/if}
                  </div>
                {/if}
              {/each}
            </div>
          {/each}
        </div>
      {/each}
    </div>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Req ID</th><th>Stage</th><th>Sub-category</th><th>Requirement</th><th>Level</th><th>Status</th></tr></thead>
      <tbody>
        {#each standard.controls as c (c.id)}
          <tr><td class="vmono">{c.id}</td><td>{standard.stages.find((s) => s.id === c.stageId)?.shortName}</td>
          <td>{c.subId}</td><td>{c.name}</td><td>{c.level}</td><td>{STATUS_META[statusOf(layer, c.id)].label}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .matrix { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: var(--space-2); max-height: 64vh; overflow: auto; }
  @media (max-width: 900px) { .matrix { grid-template-columns: 1fr; max-height: none; } }
  .col-h { position: sticky; top: 0; z-index: 1; margin: 0 0 var(--space-2); padding: var(--space-2); background: var(--surface-2); border-radius: var(--radius-sm); font-size: var(--text-sm); }
  .group { margin-bottom: var(--space-3); }
  .group-h { font-size: var(--text-xs); color: var(--text-muted); margin-bottom: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cell { display: flex; align-items: baseline; gap: var(--space-1); padding: 3px 5px; margin-bottom: 2px; border-left: 3px solid var(--border); border-radius: var(--radius-sm); background: var(--surface-2); font-size: var(--text-xs); }
  .cell-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .cell-glyph { margin-left: auto; font-weight: 700; }
</style>
