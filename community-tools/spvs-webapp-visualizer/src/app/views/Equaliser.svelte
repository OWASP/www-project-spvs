<script lang="ts">
  /** View 11: band scores per stage, flagging work on L2/L3 over L1 gaps. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { bandsByStage, formatPercent } from "../layers/scoring";
  import ChartFrame from "../components/ChartFrame.svelte";

  const layer = $derived(layerStore.current);
  const rows = $derived(bandsByStage(standard, layer));
</script>

<ChartFrame
  title="Level equaliser"
  subtitle={layer ? "Band score per level within each stage" : "Controls per level within each stage — upload a workbook to see scores"}
  note="Band scores count only controls introduced at that level, not cumulative. A stage flagged below has a higher band scoring above a lower one."
  legend={[1, 2, 3].map((l) => ({ key: String(l), label: `Level ${l}`, color: `var(--level-${l})` }))}
>
  {#snippet chart()}
    <div class="eq">
      {#each rows as row (row.stageId)}
        <div class="stage">
          <div class="stage-head">
            <span class="stage-name">{row.shortName}</span>
            {#if row.inverted}<span class="flag">L1 gaps remain</span>{/if}
          </div>
          <div class="bars">
            {#each row.bands as b (b.level)}
              {@const pct = layer ? (b.score.completion ?? 0) * 100 : 100}
              <div class="bar-col">
                <div class="track">
                  <div class="fill" style:height="{pct}%" style:background="var(--level-{b.level})"></div>
                </div>
                <span class="bar-label">L{b.level}</span>
                <span class="bar-value">{layer ? formatPercent(b.score.completion) : b.score.total}</span>
              </div>
            {/each}
          </div>
        </div>
      {/each}
    </div>
  {/snippet}

  {#snippet table()}
    <table class="data-table">
      <thead><tr><th>Stage</th><th>L1</th><th>L2</th><th>L3</th><th>Flag</th></tr></thead>
      <tbody>
        {#each rows as row (row.stageId)}
          <tr>
            <td>{row.shortName}</td>
            {#each row.bands as b (b.level)}
              <td>{layer ? formatPercent(b.score.completion) : b.score.total}</td>
            {/each}
            <td>{row.inverted ? "L1 gaps remain" : ""}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .eq { display: flex; flex-wrap: wrap; gap: var(--space-5); }
  .stage { flex: 1 1 8rem; min-width: 7rem; }
  .stage-head { display: flex; flex-direction: column; gap: 2px; margin-bottom: var(--space-2); min-height: 2.6rem; }
  .stage-name { font-size: var(--text-sm); font-weight: 600; }
  .flag { font-size: var(--text-xs); color: var(--status-partial); font-weight: 600; }
  .bars { display: flex; gap: var(--space-2); align-items: flex-end; }
  .bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 2px; }
  .track { width: 100%; height: 120px; display: flex; align-items: flex-end; background: var(--surface-2); border-radius: var(--radius-sm); overflow: hidden; }
  .fill { width: 100%; transition: height var(--motion) var(--ease); }
  .bar-label { font-size: var(--text-xs); color: var(--text-muted); }
  .bar-value { font-size: var(--text-xs); font-variant-numeric: tabular-nums; }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th, .data-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); }
</style>
