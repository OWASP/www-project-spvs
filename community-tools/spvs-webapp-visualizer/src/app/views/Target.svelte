<script lang="ts">
  /** View 15: what a target level commits you to, and what is not met. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { gapControls } from "../lib/viewdata";
  import { scoreControls, formatPercent, formatCoverage, statusOf } from "../layers/scoring";
  import { STATUS_META, STATUSES } from "../layers/types";
  import type { Level } from "../data/types";
  import ChartFrame from "../components/ChartFrame.svelte";

  let target = $state<Level>(1);
  const layer = $derived(layerStore.current);
  const inScope = $derived(standard.controls.filter((c) => c.level <= target));
  const score = $derived(scoreControls(inScope, layer));
  const gaps = $derived(gapControls(standard, layer, target));

  const byStage = $derived(
    standard.stages.map((s) => {
      const scoped = inScope.filter((c) => c.stageId === s.id);
      return {
        stage: s,
        scoped,
        gaps: gaps.filter((c) => c.stageId === s.id),
        score: scoreControls(scoped, layer),
      };
    }),
  );

  // The per-stage bar and the gaps table both colour by status once a
  // layer loads; before that the bar is just "in scope", one colour.
  const legend = $derived(
    layer
      ? STATUSES.map((s) => ({ key: s, label: STATUS_META[s].label, color: `var(${STATUS_META[s].colorVar})`, glyph: STATUS_META[s].glyph }))
      : [{ key: "scope", label: `In scope at L${target}`, color: `var(--level-${target})` }],
  );
</script>

<ChartFrame
  title="Current vs target"
  subtitle={layer
    ? `Target L${target}: ${inScope.length} controls in scope · ${formatPercent(score.completion)} complete · ${formatCoverage(score)}`
    : `Target L${target} puts ${inScope.length} of ${standard.controls.length} controls in scope`}
  note={layer ? "" : "With no assessment loaded this shows what each target commits you to. Upload a workbook to turn in-scope into not-met."}
  {legend}
>
  {#snippet chart()}
    <div class="vrow">
      <span class="vmuted">Target level</span>
      {#each [1, 2, 3] as l (l)}
        <button class="vchip" class:on={target === l} type="button" onclick={() => (target = l as Level)}>
          L{l}<span class="vmuted">{standard.controls.filter((c) => c.level <= l).length}</span>
        </button>
      {/each}
    </div>

    <div class="stages">
      {#each byStage as row (row.stage.id)}
        <div class="stage">
          <div class="stage-h">
            <strong>{row.stage.shortName}</strong>
            <span class="vmuted">{layer ? `${row.gaps.length} outstanding of ${row.scoped.length}` : `${row.scoped.length} in scope`}</span>
          </div>
          <div class="vbar-track">
            <div class="vbar-fill" style:width="{layer ? (row.score.completion ?? 0) * 100 : 100}%"
                 style:background={layer ? "var(--status-met)" : "var(--level-" + target + ")"}></div>
          </div>
        </div>
      {/each}
    </div>

    <h4 class="sub-h">
      {layer ? `${gaps.length} control${gaps.length === 1 ? "" : "s"} not met at L${target}` : `All ${inScope.length} controls in scope at L${target}`}
    </h4>
    <div class="vscroll">
      <table class="vtable">
        <thead><tr><th>Req ID</th><th>Requirement</th><th>Stage</th><th class="num">Level</th><th>Status</th></tr></thead>
        <tbody>
          {#each (layer ? gaps : inScope) as c (c.id)}
            {@const s = statusOf(layer, c.id)}
            <tr>
              <td class="vmono">{c.id}</td>
              <td>{c.name}</td>
              <td>{standard.stages.find((x) => x.id === c.stageId)?.shortName}</td>
              <td class="num">{c.level}</td>
              <td><span style:color={`var(${STATUS_META[s].colorVar})`}>{STATUS_META[s].glyph}</span> {STATUS_META[s].label}</td>
            </tr>
          {/each}
        </tbody>
      </table>
    </div>
  {/snippet}
</ChartFrame>

<style>
  .stages { display: flex; flex-direction: column; gap: var(--space-3); margin-bottom: var(--space-5); }
  .stage-h { display: flex; justify-content: space-between; gap: var(--space-2); font-size: var(--text-sm); margin-bottom: 4px; }
  .sub-h { margin: 0 0 var(--space-2); font-size: var(--text-sm); }
</style>
