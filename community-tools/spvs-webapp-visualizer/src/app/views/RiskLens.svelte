<script lang="ts">
  /** View 8: what addresses a CI/CD Top 10 risk, and how covered it is. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { controlsWithMapping } from "../lib/viewdata";
  import { scoreControls, formatPercent, formatCoverage, statusOf } from "../layers/scoring";
  import { STATUS_META, STATUSES } from "../layers/types";
  import cicdNames from "../../data/reference/cicd.json";
  import ChartFrame from "../components/ChartFrame.svelte";

  const RISKS = cicdNames as { id: string; name: string }[];
  let selected = $state(RISKS[0]!.id);
  const layer = $derived(layerStore.current);
  const mapped = $derived(controlsWithMapping(standard, "cicd", selected));
  const score = $derived(scoreControls(mapped, layer));
  const byStage = $derived(standard.stages.map((s) => ({
    stage: s,
    controls: mapped.filter((c) => c.stageId === s.id),
  })));
  const risk = $derived(RISKS.find((r) => r.id === selected)!);

  // The glyph+colour per control only appears once a layer is loaded, so
  // the legend is gated the same way.
  const legend = $derived(
    layer
      ? STATUSES.map((s) => ({ key: s, label: STATUS_META[s].label, color: `var(${STATUS_META[s].colorVar})`, glyph: STATUS_META[s].glyph }))
      : [],
  );
</script>

<ChartFrame
  title="{risk.id} — {risk.name}"
  subtitle="{mapped.length} mapped control{mapped.length === 1 ? '' : 's'}{layer ? ` · ${formatPercent(score.completion)} complete · ${formatCoverage(score)}` : ''}"
  note="These are controls the standard maps to this risk. A mapping is not proof of mitigation, so this says mapped controls, never protected."
  {legend}
>
  {#snippet chart()}
    <div class="vrow">
      {#each RISKS as r (r.id)}
        <button class="vchip" class:on={selected === r.id} type="button" onclick={() => (selected = r.id)}
                title={r.name}>{r.id.replace("CICD-SEC-", "")}<span class="vmuted">{controlsWithMapping(standard, "cicd", r.id).length}</span></button>
      {/each}
    </div>

    <div class="stages">
      {#each byStage as row (row.stage.id)}
        <div class="stage">
          <div class="stage-h">
            <strong>{row.stage.shortName}</strong>
            <span class="vmuted">{row.controls.length}</span>
          </div>
          {#if row.controls.length === 0}
            <p class="none">No mapped control in this stage.</p>
          {:else}
            <ul class="list">
              {#each row.controls as c (c.id)}
                {@const s = statusOf(layer, c.id)}
                <li>
                  {#if layer}<span class="glyph" style:color={`var(${STATUS_META[s].colorVar})`}>{STATUS_META[s].glyph}</span>{/if}
                  <span class="vmono">{c.id}</span> {c.name}
                </li>
              {/each}
            </ul>
          {/if}
        </div>
      {/each}
    </div>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Risk</th><th class="num">Mapped controls</th>{#each standard.stages as s (s.id)}<th class="num">{s.shortName}</th>{/each}</tr></thead>
      <tbody>
        {#each RISKS as r (r.id)}
          {@const m = controlsWithMapping(standard, "cicd", r.id)}
          <tr><td>{r.id} {r.name}</td><td class="num">{m.length}</td>
          {#each standard.stages as s (s.id)}<td class="num">{m.filter((c) => c.stageId === s.id).length}</td>{/each}</tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .stages { display: grid; grid-template-columns: repeat(auto-fit, minmax(13rem, 1fr)); gap: var(--space-4); }
  .stage-h { display: flex; gap: var(--space-2); align-items: baseline; margin-bottom: var(--space-2); padding-bottom: var(--space-1); border-bottom: 2px solid var(--border); font-size: var(--text-sm); }
  .list { list-style: none; margin: 0; padding: 0; font-size: var(--text-xs); }
  .list li { padding: var(--space-1) 0; display: flex; gap: var(--space-1); align-items: baseline; }
  .glyph { font-weight: 700; }
  .none { margin: 0; font-size: var(--text-xs); color: var(--text-muted); font-style: italic; }
</style>
