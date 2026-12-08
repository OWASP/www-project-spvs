<script lang="ts">
  /** View 18: sub-categories as branches, L1-L3 as tiers. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { subCategoryRows } from "../lib/viewdata";
  import { scoreControls, formatPercent } from "../layers/scoring";
  import type { Level } from "../data/types";
  import ChartFrame from "../components/ChartFrame.svelte";

  const layer = $derived(layerStore.current);
  const rows = $derived(subCategoryRows(standard, layer));
</script>

<ChartFrame
  title="Skill tree"
  subtitle={layer ? "Each tier fills as its controls are met" : "Each sub-category's controls, tier by tier — upload a workbook to fill them in"}
  note="Nothing is locked and no dependency lines are drawn: the standard defines no ordering between controls, so inventing one would be this tool's opinion, not SPVS guidance."
  legend={[1, 2, 3].map((l) => ({ key: String(l), label: `Tier ${l}`, color: `var(--level-${l})` }))}
>
  {#snippet chart()}
    <div class="tree">
      {#each standard.stages as stage (stage.id)}
        <section>
          <h4 class="branch-h">{stage.shortName}</h4>
          <div class="branches">
            {#each stage.subCategoryIds as subId (subId)}
              {@const r = rows.find((x) => x.sub.id === subId)!}
              <div class="branch">
                <div class="branch-name" title={r.sub.name}>{r.sub.name}</div>
                <div class="tiers">
                  {#each [1, 2, 3] as l (l)}
                    {@const controls = r.byLevel[l as Level]}
                    {@const s = scoreControls(controls, layer)}
                    {@const pct = controls.length === 0 ? 0 : layer ? (s.completion ?? 0) * 100 : 100}
                    <div class="tier" class:empty={controls.length === 0} title="Level {l}: {controls.length} controls">
                      <div class="tier-fill" style:width="{pct}%" style:background="var(--level-{l})"
                           style:opacity={layer ? 1 : 0.35}></div>
                      <span class="tier-label">L{l}</span>
                      <span class="tier-n">{controls.length || "—"}</span>
                    </div>
                  {/each}
                </div>
                {#if layer}<div class="branch-pct">{formatPercent(r.score.completion)}</div>{/if}
              </div>
            {/each}
          </div>
        </section>
      {/each}
    </div>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Sub-category</th><th>Stage</th><th class="num">L1</th><th class="num">L2</th><th class="num">L3</th>{#if layer}<th class="num">Complete</th>{/if}</tr></thead>
      <tbody>
        {#each rows as r (r.sub.id)}
          <tr><td>{r.sub.name}</td><td>{r.stageShort}</td>
          <td class="num">{r.byLevel[1].length}</td><td class="num">{r.byLevel[2].length}</td><td class="num">{r.byLevel[3].length}</td>
          {#if layer}<td class="num">{formatPercent(r.score.completion)}</td>{/if}</tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .tree { display: flex; flex-direction: column; gap: var(--space-5); }
  .branch-h { margin: 0 0 var(--space-2); font-size: var(--text-sm); }
  .branches { display: grid; grid-template-columns: repeat(auto-fill, minmax(15rem, 1fr)); gap: var(--space-3); }
  .branch { padding: var(--space-2); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
  .branch-name { font-size: var(--text-xs); margin-bottom: var(--space-2); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tiers { display: flex; flex-direction: column; gap: 3px; }
  .tier { position: relative; display: flex; align-items: center; gap: var(--space-2); height: 18px; padding: 0 var(--space-2); border-radius: var(--radius-sm); background: var(--surface); overflow: hidden; font-size: var(--text-xs); }
  .tier.empty { opacity: 0.4; }
  .tier-fill { position: absolute; inset: 0 auto 0 0; transition: width var(--motion) var(--ease); }
  .tier-label, .tier-n { position: relative; }
  .tier-n { margin-left: auto; color: var(--text-muted); }
  .branch-pct { margin-top: var(--space-2); font-size: var(--text-xs); font-weight: 650; text-align: right; }
</style>
