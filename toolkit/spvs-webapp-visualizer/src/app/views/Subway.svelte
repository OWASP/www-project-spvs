<script lang="ts">
  /** View 3: the pipeline as one line, sub-categories as stops. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { subCategoryRows } from "../lib/viewdata";
  import { formatPercent } from "../layers/scoring";
  import ChartFrame from "../components/ChartFrame.svelte";

  let open = $state<string | null>(null);
  const layer = $derived(layerStore.current);
  const rows = $derived(subCategoryRows(standard, layer));
  const maxStop = $derived(Math.max(...rows.map((r) => r.total)));
  const dotSize = (n: number) => 12 + (n / maxStop) * 18;
</script>

<ChartFrame
  title="Pipeline map"
  subtitle="{standard.subCategories.length} stops across {standard.stages.length} stages. Stop size is control count{layer ? '; the ring is completion' : ''}."
  legend={standard.stages.map((s, i) => ({ key: s.id, label: s.shortName, color: `var(--level-${(i % 3) + 1})` }))}
>
  {#snippet chart()}
    <div class="line">
      {#each standard.stages as stage, si (stage.id)}
        <div class="stage-seg">
          <div class="stage-label" style:color="var(--level-{(si % 3) + 1})">{stage.shortName}</div>
          <div class="stops">
            {#each stage.subCategoryIds as subId (subId)}
              {@const r = rows.find((x) => x.sub.id === subId)!}
              {@const pct = layer ? (r.score.completion ?? 0) * 100 : 0}
              <button class="stop" type="button" onclick={() => (open = open === subId ? null : subId)}
                      aria-expanded={open === subId} title="{r.sub.id} {r.sub.name} — {r.total} controls">
                <span class="dot" style:width="{dotSize(r.total)}px" style:height="{dotSize(r.total)}px"
                      style:background="var(--level-{(si % 3) + 1})"
                      style:box-shadow={layer ? `0 0 0 3px color-mix(in srgb, var(--status-met) ${pct}%, var(--surface-2))` : "none"}></span>
                <span class="stop-id vmono">{r.sub.id}</span>
              </button>
            {/each}
          </div>
        </div>
      {/each}
    </div>

    {#if open}
      {@const r = rows.find((x) => x.sub.id === open)!}
      <div class="detail">
        <h4><span class="vmono">{r.sub.id}</span> {r.sub.name} <span class="vmuted">{r.total} controls{layer ? ` · ${formatPercent(r.score.completion)}` : ""}</span></h4>
        <ul class="controls">
          {#each r.sub.controlIds as cid (cid)}
            {@const c = standard.byId.get(cid)}
            {#if c}<li><span class="vmono">{c.id}</span> {c.name} <span class="vmuted">L{c.level}</span></li>{/if}
          {/each}
        </ul>
      </div>
    {:else}
      <p class="vmuted hint">Select a stop to list its controls.</p>
    {/if}
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Stop</th><th>Sub-category</th><th>Stage</th><th class="num">Controls</th>{#if layer}<th class="num">Complete</th>{/if}</tr></thead>
      <tbody>
        {#each rows as r (r.sub.id)}
          <tr><td class="vmono">{r.sub.id}</td><td>{r.sub.name}</td><td>{r.stageShort}</td><td class="num">{r.total}</td>
          {#if layer}<td class="num">{formatPercent(r.score.completion)}</td>{/if}</tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .line { display: flex; flex-direction: column; gap: var(--space-4); }
  .stage-seg { border-left: 3px solid var(--border); padding-left: var(--space-3); }
  .stage-label { font-size: var(--text-sm); font-weight: 650; margin-bottom: var(--space-2); }
  .stops { display: flex; flex-wrap: wrap; gap: var(--space-3) var(--space-4); }
  .stop { display: flex; flex-direction: column; align-items: center; gap: 4px; min-height: var(--tap-min); border: none; background: none; cursor: pointer; padding: 2px; }
  .dot { border-radius: 50%; display: block; }
  .stop-id { color: var(--text-muted); }
  .stop[aria-expanded="true"] .stop-id { color: var(--accent); font-weight: 700; }
  .detail { margin-top: var(--space-5); padding: var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
  .detail h4 { margin: 0 0 var(--space-2); font-size: var(--text-sm); }
  .controls { list-style: none; margin: 0; padding: 0; font-size: var(--text-sm); max-height: 30vh; overflow: auto; }
  .controls li { padding: var(--space-1) 0; }
  .hint { margin-top: var(--space-4); font-size: var(--text-sm); }
</style>
