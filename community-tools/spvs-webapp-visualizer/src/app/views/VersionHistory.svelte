<script lang="ts">
  /** View 19: what each SPVS version contributed, and old ID to new ID. */
  import { standard } from "../lib/standard";
  import { versionRows } from "../lib/viewdata";
  import ChartFrame from "../components/ChartFrame.svelte";

  const rows = versionRows(standard);
  const max = Math.max(...rows.map((r) => r.total));
  const renamed = standard.controls.filter((c) => c.sourceReqId && c.sourceReqId !== c.id);
  const newIn20 = standard.controls.filter((c) => c.sourceReqId === null);
</script>

<ChartFrame
  title="Controls by source version"
  subtitle="Where each of the {standard.controls.length} controls came from"
  note="A control is only described as new when its source_version is 2.0. The {newIn20.length} controls with no source ID are exactly those, so nothing here is guessed."
  legend={standard.stages.map((s, i) => ({ key: s.id, label: s.shortName, color: `var(--level-${(i % 3) + 1})` }))}
>
  {#snippet chart()}
    <div class="bars">
      {#each rows as r (r.version)}
        <div class="row">
          <span class="ver">{r.version}{r.version === "2.0" ? " (new)" : ""}</span>
          <div class="stack" style:width="{(r.total / max) * 100}%">
            {#each standard.stages as s, i (s.id)}
              {@const n = r.byStage.get(s.id) ?? 0}
              {#if n > 0}
                <span class="seg" style:flex={n} style:background="var(--level-{(i % 3) + 1})"
                      title="{s.shortName}: {n}">{n >= 6 ? n : ""}</span>
              {/if}
            {/each}
          </div>
          <span class="total">{r.total}</span>
        </div>
      {/each}
    </div>

    <h4 class="sub-h">Controls renumbered since their source version</h4>
    <div class="table-scroll">
      <table class="data-table">
        <thead><tr><th>Was</th><th>Now</th><th>Requirement</th><th>From</th></tr></thead>
        <tbody>
          {#each renamed as c (c.id)}
            <tr><td class="mono">{c.sourceReqId}</td><td class="mono">{c.id}</td><td>{c.name}</td><td>{c.sourceVersion}</td></tr>
          {/each}
        </tbody>
      </table>
    </div>
    <p class="muted">{renamed.length} renumbered · {newIn20.length} with no source ID (introduced in 2.0)</p>
  {/snippet}

  {#snippet table()}
    <table class="data-table">
      <thead><tr><th>Version</th>{#each standard.stages as s (s.id)}<th>{s.shortName}</th>{/each}<th>Total</th></tr></thead>
      <tbody>
        {#each rows as r (r.version)}
          <tr><td>{r.version}</td>{#each standard.stages as s (s.id)}<td>{r.byStage.get(s.id) ?? 0}</td>{/each}<td>{r.total}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .bars { display: flex; flex-direction: column; gap: var(--space-2); }
  .row { display: grid; grid-template-columns: 5.5rem 1fr 3rem; align-items: center; gap: var(--space-2); }
  .ver { font-size: var(--text-sm); font-weight: 600; }
  .stack { display: flex; height: 26px; border-radius: var(--radius-sm); overflow: hidden; min-width: 2px; }
  .seg { display: flex; align-items: center; justify-content: center; font-size: var(--text-xs); color: #fff; font-weight: 600; }
  .total { font-size: var(--text-sm); text-align: right; font-variant-numeric: tabular-nums; }
  .sub-h { margin: var(--space-5) 0 var(--space-2); font-size: var(--text-sm); }
  .table-scroll { max-height: 34vh; overflow: auto; border: 1px solid var(--border); border-radius: var(--radius); }
  .muted { margin: var(--space-2) 0 0; font-size: var(--text-xs); color: var(--text-muted); }
  .mono { font-family: var(--font-mono); font-size: var(--text-xs); }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th, .data-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); }
  .data-table thead th { position: sticky; top: 0; background: var(--surface); }
</style>
