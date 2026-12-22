<script lang="ts">
  /** View 9: external framework ID in, SPVS controls out. And the reverse. */
  import { standard } from "../lib/standard";
  import { mappingCounts } from "../lib/viewdata";
  import { matchesNistId } from "../data/ids";
  import ChartFrame from "../components/ChartFrame.svelte";

  type Field = "nist80053" | "ssdf" | "cicd";
  const FIELDS: { id: Field; label: string }[] = [
    { id: "nist80053", label: "NIST 800-53" },
    { id: "ssdf", label: "NIST SSDF" },
    { id: "cicd", label: "OWASP CI/CD Top 10" },
  ];

  let field = $state<Field>("nist80053");
  let query = $state("");
  let includeEnhancements = $state(false);

  const vocabulary = $derived([...mappingCounts(standard, field).entries()].sort((a, b) => b[1] - a[1]));
  const suggestions = $derived(
    query.trim()
      ? vocabulary.filter(([id]) => id.toLowerCase().includes(query.trim().toLowerCase())).slice(0, 12)
      : vocabulary.slice(0, 12),
  );
  const matches = $derived(
    query.trim()
      ? standard.controls.filter((c) =>
          c[field].some((id) =>
            field === "nist80053"
              ? matchesNistId(id, query.trim(), includeEnhancements)
              : id.toLowerCase() === query.trim().toLowerCase(),
          ),
        )
      : [],
  );
</script>

<ChartFrame
  title="Framework lookup"
  subtitle="Find the SPVS controls that correspond to an external identifier"
  note={field === "nist80053"
    ? "800-53 identifiers match exactly: CM-10 is not CM-10(1). 44 enhancements in this data have their base control present separately, so the distinction changes the answer."
    : "Coverage is uneven because the published mappings are: 71 controls have no SSDF mapping and 81 no CI/CD Top 10 mapping."}
>
  {#snippet chart()}
    <div class="controls">
      <div class="tabs" role="tablist">
        {#each FIELDS as f (f.id)}
          <button class="btn btn-sm" class:on={field === f.id} type="button" role="tab"
                  aria-selected={field === f.id} onclick={() => { field = f.id; query = ""; }}>{f.label}</button>
        {/each}
      </div>
      <label class="sr-only" for="lookup">Framework identifier</label>
      <input id="lookup" class="input" type="search" bind:value={query}
             placeholder={field === "nist80053" ? "e.g. CM-10 or SA-15" : field === "ssdf" ? "e.g. PO.3.1" : "e.g. CICD-SEC-6"} />
      {#if field === "nist80053"}
        <label class="check"><input type="checkbox" bind:checked={includeEnhancements} /> Include enhancements</label>
      {/if}
    </div>

    <div class="cols">
      <div class="col">
        <h4 class="col-h">{query.trim() ? "Matching identifiers" : "Most-mapped identifiers"}</h4>
        <ul class="chips">
          {#each suggestions as [id, count] (id)}
            <li><button class="chip" type="button" onclick={() => (query = id)}>{id}<span class="chip-n">{count}</span></button></li>
          {/each}
          {#if suggestions.length === 0}<li class="muted">No identifier contains “{query}”.</li>{/if}
        </ul>
      </div>

      <div class="col">
        <h4 class="col-h">
          {query.trim() ? `${matches.length} control${matches.length === 1 ? "" : "s"} map to ${query.trim()}` : "Pick an identifier"}
        </h4>
        {#if matches.length}
          <ul class="hits">
            {#each matches as c (c.id)}
              <li><span class="mono">{c.id}</span> {c.name} <span class="muted">L{c.level}</span></li>
            {/each}
          </ul>
        {:else if query.trim()}
          <p class="muted">Nothing in SPVS {standard.version} maps to that identifier.</p>
        {:else}
          <p class="muted">Choose one on the left, or type an identifier above.</p>
        {/if}
      </div>
    </div>
  {/snippet}

  {#snippet table()}
    <table class="data-table">
      <thead><tr><th>Identifier</th><th>Controls</th></tr></thead>
      <tbody>
        {#each vocabulary as [id, count] (id)}
          <tr><td class="mono">{id}</td><td>{count}</td></tr>
        {/each}
      </tbody>
    </table>
  {/snippet}
</ChartFrame>

<style>
  .controls { display: flex; flex-wrap: wrap; gap: var(--space-2); align-items: center; margin-bottom: var(--space-4); }
  .tabs { display: flex; gap: var(--space-1); }
  .btn.on { border-color: var(--accent); color: var(--accent); }
  .input { flex: 1 1 14rem; min-height: var(--tap-min); padding: 0 var(--space-3); border: 1px solid var(--border); border-radius: var(--radius); background: var(--surface); color: var(--text); font: inherit; font-size: var(--text-sm); }
  .check { display: flex; align-items: center; gap: var(--space-2); font-size: var(--text-xs); color: var(--text-muted); }
  .cols { display: grid; grid-template-columns: minmax(12rem, 1fr) 2fr; gap: var(--space-5); }
  @media (max-width: 760px) { .cols { grid-template-columns: 1fr; } }
  .col-h { margin: 0 0 var(--space-2); font-size: var(--text-sm); }
  .chips { display: flex; flex-wrap: wrap; gap: var(--space-1); list-style: none; margin: 0; padding: 0; }
  .chip { display: inline-flex; gap: var(--space-1); align-items: center; padding: 4px 8px; border: 1px solid var(--border); border-radius: var(--radius-pill); background: var(--surface-2); color: var(--text); font: inherit; font-size: var(--text-xs); font-family: var(--font-mono); cursor: pointer; }
  .chip:hover { border-color: var(--accent); color: var(--accent); }
  .chip-n { color: var(--text-muted); }
  .hits { list-style: none; margin: 0; padding: 0; max-height: 44vh; overflow: auto; font-size: var(--text-sm); }
  .hits li { padding: var(--space-2) 0; border-bottom: 1px solid var(--border); }
  .mono { font-family: var(--font-mono); font-size: var(--text-xs); }
  .muted { color: var(--text-muted); font-size: var(--text-sm); }
  .data-table { width: 100%; border-collapse: collapse; font-size: var(--text-sm); }
  .data-table th, .data-table td { text-align: left; padding: var(--space-2); border-bottom: 1px solid var(--border); }
  .data-table thead th { position: sticky; top: 0; background: var(--surface); }
</style>
