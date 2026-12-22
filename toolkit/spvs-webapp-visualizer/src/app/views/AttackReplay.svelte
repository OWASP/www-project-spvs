<script lang="ts">
  /** View 20: step through an attack, and see which controls bear on it. */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { statusOf } from "../layers/scoring";
  import { STATUS_META } from "../layers/types";
  import poisoned from "../../data/scenarios/poisoned-dependency.json";
  import credential from "../../data/scenarios/stolen-pipeline-credential.json";
  import injection from "../../data/scenarios/ci-agent-prompt-injection.json";
  import ChartFrame from "../components/ChartFrame.svelte";

  interface Cite { id: string; effect: "prevent" | "detect" | "limit"; why: string }
  interface Step { stageId: string; action: string; controls: Cite[] }
  interface Scenario { id: string; title: string; status: string; steps: Step[] }

  const SCENARIOS = [poisoned, credential, injection] as unknown as Scenario[];
  let scenarioId = $state(SCENARIOS[0]!.id);
  let step = $state(0);

  const layer = $derived(layerStore.current);
  const scenario = $derived(SCENARIOS.find((s) => s.id === scenarioId) as Scenario);
  const current = $derived(scenario.steps[Math.min(step, scenario.steps.length - 1)] as Step);

  function select(id: string) {
    scenarioId = id;
    step = 0;
  }
</script>

<ChartFrame
  title={scenario.title}
  subtitle="Step {step + 1} of {scenario.steps.length}"
  note="Scenarios are this tool's own illustrations, not SPVS content. Each cites controls by ID from the loaded standard; the build fails if a cited ID does not exist."
  legend={[
    { key: "prevent", label: "Would prevent", color: "var(--status-met)" },
    { key: "detect", label: "Would detect", color: "var(--status-partial)" },
    { key: "limit", label: "Would limit impact", color: "var(--threat)" },
  ]}
>
  {#snippet chart()}
    <div class="vrow">
      {#each SCENARIOS as s (s.id)}
        <button class="vchip" class:on={scenarioId === s.id} type="button" onclick={() => select(s.id)}>{s.title}</button>
      {/each}
      {#if scenario.status === "draft"}<span class="sample-flag">Draft, needs review</span>{/if}
    </div>

    <ol class="pipeline">
      {#each standard.stages as s (s.id)}
        {@const active = current.stageId === s.id}
        {@const touched = scenario.steps.some((st) => st.stageId === s.id)}
        <li class="pstage" class:active class:touched>{s.shortName}</li>
      {/each}
    </ol>

    <div class="step">
      <h4 class="step-h">
        <span class="threat-dot"></span>
        {standard.stages.find((s) => s.id === current.stageId)?.name}
      </h4>
      <p class="action">{current.action}</p>

      <h5 class="cites-h">Controls that bear on this step</h5>
      <ul class="cites">
        {#each current.controls as cite (cite.id)}
          {@const c = standard.byId.get(cite.id)}
          <li>
            <span class="effect {cite.effect}">{cite.effect}</span>
            <span class="vmono">{cite.id}</span>
            <span class="cname">{c ? c.name : "unknown control"}</span>
            {#if layer}
              {@const st = statusOf(layer, cite.id)}
              <span class="status" style:color={`var(${STATUS_META[st].colorVar})`}>
                {STATUS_META[st].glyph} {STATUS_META[st].label}
              </span>
            {/if}
            <p class="why">{cite.why}</p>
          </li>
        {/each}
      </ul>
    </div>

    <div class="vrow nav">
      <button class="btn btn-sm" type="button" disabled={step === 0} onclick={() => (step = Math.max(0, step - 1))}>Back</button>
      <button class="btn btn-sm" type="button" disabled={step >= scenario.steps.length - 1}
              onclick={() => (step = Math.min(scenario.steps.length - 1, step + 1))}>Next</button>
      <span class="vmuted">{step + 1} / {scenario.steps.length}</span>
    </div>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th class="num">Step</th><th>Stage</th><th>Attacker action</th><th>Controls</th></tr></thead>
      <tbody>
        {#each scenario.steps as s, i (i)}
          <tr><td class="num">{i + 1}</td>
          <td>{standard.stages.find((x) => x.id === s.stageId)?.shortName}</td>
          <td>{s.action}</td>
          <td>{s.controls.map((c) => c.id).join(", ")}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .pipeline { display: flex; flex-wrap: wrap; gap: var(--space-1); list-style: none; margin: 0 0 var(--space-4); padding: 0; }
  .pstage { flex: 1 1 6rem; padding: var(--space-2); text-align: center; border-radius: var(--radius-sm); background: var(--surface-2); color: var(--text-muted); font-size: var(--text-xs); }
  .pstage.touched { color: var(--text); }
  .pstage.active { background: var(--threat-soft); color: var(--threat); font-weight: 700; }
  .step { padding: var(--space-4); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); }
  .step-h { display: flex; align-items: center; gap: var(--space-2); margin: 0 0 var(--space-2); font-size: var(--text-sm); }
  .threat-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--threat); }
  .action { margin: 0 0 var(--space-4); font-size: var(--text-base); }
  .cites-h { margin: 0 0 var(--space-2); font-size: var(--text-xs); text-transform: uppercase; letter-spacing: 0.05em; color: var(--text-muted); }
  .cites { list-style: none; margin: 0; padding: 0; display: flex; flex-direction: column; gap: var(--space-3); }
  .cites li { display: flex; flex-wrap: wrap; gap: var(--space-2); align-items: baseline; }
  .effect { padding: 1px 7px; border-radius: var(--radius-pill); font-size: var(--text-xs); font-weight: 650; }
  .effect.prevent { background: color-mix(in srgb, var(--status-met) 20%, transparent); color: var(--status-met); }
  .effect.detect { background: color-mix(in srgb, var(--status-partial) 20%, transparent); color: var(--status-partial); }
  .effect.limit { background: var(--threat-soft); color: var(--threat); }
  .cname { font-size: var(--text-sm); }
  .status { font-size: var(--text-xs); margin-left: auto; }
  .why { flex: 1 1 100%; margin: 0; font-size: var(--text-xs); color: var(--text-muted); }
  .nav { margin: var(--space-4) 0 0; }
</style>
