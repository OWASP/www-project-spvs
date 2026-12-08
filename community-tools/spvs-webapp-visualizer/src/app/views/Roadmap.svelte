<script lang="ts">
  /**
   * View 16: order the outstanding controls into phases.
   *
   * With no assessment loaded this plans the whole target scope from
   * zero, which is a real and useful answer to "where would we start".
   */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { gapControls } from "../lib/viewdata";
  import { planPhases } from "../layers/roadmap";
  import type { Level } from "../data/types";
  import ChartFrame from "../components/ChartFrame.svelte";

  let target = $state<Level>(1);
  let phaseCount = $state(4);
  const layer = $derived(layerStore.current);
  const outstanding = $derived(gapControls(standard, layer, target));
  const phases = $derived(planPhases(outstanding, standard, phaseCount));

  function toCsv(): string {
    // A leading = + - @ is executed as a formula by Excel and Sheets, and
    // control text comes from a CSV, so every cell is neutralised.
    const cell = (v: string): string => {
      const t = String(v ?? "");
      return '"' + (/^[=+\-@\t\r]/.test(t) ? "'" + t : t).replace(/"/g, '""') + '"';
    };
    const lines = ["phase,req_id,requirement,stage,level"].concat(
      phases.flatMap((p) =>
        p.controls.map((c) =>
          [p.name, c.id, c.name, standard.stages.find((s) => s.id === c.stageId)?.shortName ?? "", String(c.level)]
            .map(cell)
            .join(","),
        ),
      ),
    );
    return lines.join("\r\n") + "\r\n";
  }

  function download(name: string, text: string, mime: string) {
    const url = URL.createObjectURL(new Blob([text], { type: mime }));
    const a = document.createElement("a");
    a.href = url;
    a.download = name;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  function toMarkdown(): string {
    return phases
      .map(
        (p) =>
          `## ${p.name} (${p.controls.length})\n\n` +
          p.controls.map((c) => `- **${c.id}** ${c.name.replace(/\|/g, "\\|")} (L${c.level})`).join("\n"),
      )
      .join("\n\n");
  }
</script>

<ChartFrame
  title="Remediation roadmap"
  subtitle={layer
    ? `${outstanding.length} outstanding control${outstanding.length === 1 ? "" : "s"} at target L${target}, in ${phaseCount} phases`
    : `All ${outstanding.length} controls at target L${target}, planned from zero in ${phaseCount} phases`}
  note="Default ordering from this tool, not SPVS guidance. Controls are ordered by level, then pipeline stage, then ID, keeping a sub-category's controls at one level together, and phases are balanced by control count."
>
  {#snippet chart()}
    <div class="vrow">
      <span class="vmuted">Target</span>
      {#each [1, 2, 3] as l (l)}
        <button class="vchip" class:on={target === l} type="button" onclick={() => (target = l as Level)}>L{l}</button>
      {/each}
      <span class="vmuted">Phases</span>
      <label class="sr-only" for="phases">Number of phases</label>
      <input id="phases" class="vinput num" type="number" min="1" max="8" bind:value={phaseCount} />
      <button class="btn btn-sm" type="button" onclick={() => download("spvs-roadmap.csv", toCsv(), "text/csv")}>Export CSV</button>
      <button class="btn btn-sm" type="button" onclick={() => download("spvs-roadmap.md", toMarkdown(), "text/markdown")}>Export Markdown</button>
    </div>

    <div class="phases">
      {#each phases as p (p.name)}
        <section class="phase">
          <header class="phase-h">
            <strong>{p.name}</strong>
            <span class="vmuted">{p.controls.length}</span>
          </header>
          <ul>
            {#each p.controls as c (c.id)}
              <li>
                <span class="vmono">{c.id}</span>
                <span class="nm">{c.name}</span>
                <span class="lv">L{c.level}</span>
              </li>
            {/each}
          </ul>
        </section>
      {/each}
    </div>
  {/snippet}

  {#snippet table()}
    <table class="vtable">
      <thead><tr><th>Phase</th><th>Req ID</th><th>Requirement</th><th>Stage</th><th class="num">Level</th></tr></thead>
      <tbody>
        {#each phases as p (p.name)}
          {#each p.controls as c (c.id)}
            <tr><td>{p.name}</td><td class="vmono">{c.id}</td><td>{c.name}</td>
            <td>{standard.stages.find((s) => s.id === c.stageId)?.shortName}</td><td class="num">{c.level}</td></tr>
          {/each}
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .num { width: 5rem; }
  .phases { display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: var(--space-3); }
  .phase { border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface-2); padding: var(--space-3); }
  .phase-h { display: flex; justify-content: space-between; margin-bottom: var(--space-2); font-size: var(--text-sm); }
  .phase ul { list-style: none; margin: 0; padding: 0; max-height: 40vh; overflow: auto; font-size: var(--text-xs); }
  .phase li { display: flex; gap: var(--space-1); align-items: baseline; padding: 3px 0; border-bottom: 1px solid var(--border); }
  .nm { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .lv { margin-left: auto; color: var(--text-muted); }
</style>
