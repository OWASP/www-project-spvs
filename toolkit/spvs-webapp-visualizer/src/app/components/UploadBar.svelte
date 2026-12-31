<script lang="ts">
  /**
   * Upload an audit workbook, and show what came of it.
   *
   * The import report is shown rather than swallowed: unknown control
   * ids, unrecognised status values and rejected evidence links all get
   * said out loud, because a silently smaller assessment is worse than a
   * noisy one.
   */
  import { standard } from "../lib/standard";
  import { layerStore } from "../layers/store.svelte";
  import { importWorkbook, MAX_UPLOAD_BYTES } from "../layers/workbook";
  import { scoreControls, formatPercent, formatCoverage } from "../layers/scoring";
  import type { ImportReport } from "../layers/types";

  let report = $state<ImportReport | null>(null);
  let error = $state<string | null>(null);
  let busy = $state(false);
  let fileInput: HTMLInputElement;

  const layer = $derived(layerStore.current);
  const score = $derived(layer ? scoreControls(standard.controls, layer) : null);

  async function onFile(event: Event) {
    const input = event.currentTarget as HTMLInputElement;
    const file = input.files?.[0];
    input.value = ""; // let the same file be re-picked after a fix
    if (!file) return;

    error = null;
    report = null;
    busy = true;
    try {
      if (file.size > MAX_UPLOAD_BYTES) {
        throw new Error(`that file is ${(file.size / 1048576).toFixed(1)} MB; the limit is 2 MB`);
      }
      const result = await importWorkbook(await file.arrayBuffer(), standard, { name: file.name });
      layerStore.set(result.layer);
      report = result;
    } catch (err) {
      error = err instanceof Error ? err.message : String(err);
    } finally {
      busy = false;
    }
  }

  function clearLayer() {
    layerStore.clear();
    report = null;
    error = null;
  }
</script>

<div class="upload-bar">
  <div class="upload-state">
    {#if layer && score}
      <span class="badge">Assessment loaded</span>
      <span class="upload-name">{layer.name}</span>
      <span class="upload-score">{formatPercent(score.completion)} complete · {formatCoverage(score)}</span>
    {:else}
      <span class="badge badge-quiet">Standard only</span>
      <span class="upload-hint">Upload a filled-in audit workbook to see where you are.</span>
    {/if}
  </div>

  <input
    bind:this={fileInput}
    id="workbook-upload"
    class="sr-only"
    type="file"
    accept=".xlsx,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    onchange={onFile}
  />
  <button class="btn btn-sm" type="button" disabled={busy} onclick={() => fileInput.click()}>
    {busy ? "Reading…" : layer ? "Replace workbook" : "Upload workbook (.xlsx)"}
  </button>
  {#if layer}
    <button class="btn btn-sm" type="button" onclick={clearLayer}>Delete my data</button>
  {/if}
</div>

{#if layerStore.warning}
  <p class="notice notice-warn" role="alert">{layerStore.warning.message}</p>
{/if}

{#if error}
  <p class="notice notice-error" role="alert">
    <strong>Could not read that file.</strong> {error}
  </p>
{/if}

{#if report}
  <div class="notice notice-ok" role="status">
    <strong>Imported {report.assessedCount} assessed control{report.assessedCount === 1 ? "" : "s"}.</strong>
    {#if report.assessedCount === 0}
      Every Status cell was blank, so the views show the standard with nothing assessed yet.
    {/if}
    {#if report.unknownIds.length}
      <br />
      {report.unknownIds.length} control id{report.unknownIds.length === 1 ? "" : "s"} in the workbook
      {report.unknownIds.length === 1 ? "is" : "are"} not in SPVS {standard.version} and
      {report.unknownIds.length === 1 ? "was" : "were"} skipped:
      <span class="mono">{report.unknownIds.slice(0, 8).join(", ")}{report.unknownIds.length > 8 ? "…" : ""}</span>
    {/if}
    {#if report.unknownStatuses.length}
      <br />
      Unrecognised status value{report.unknownStatuses.length === 1 ? "" : "s"} skipped:
      {#each report.unknownStatuses.slice(0, 4) as u, i (u.value)}{i > 0 ? ", " : ""}<span class="mono">{u.value || "(blank)"}</span> ({u.count}){/each}
    {/if}
    {#if report.rejectedLinks}
      <br />
      {report.rejectedLinks} evidence link{report.rejectedLinks === 1 ? "" : "s"} dropped for not being http or https.
    {/if}
  </div>
{/if}

<style>
  .upload-bar {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: var(--space-2) var(--space-3);
    padding: var(--space-3) var(--space-4);
    margin-bottom: var(--space-4);
    border: 1px solid var(--border);
    border-radius: var(--radius-lg);
    background: var(--surface);
  }
  .upload-state { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--space-2); flex: 1 1 18rem; min-width: 0; }
  .badge {
    padding: 2px var(--space-2);
    border-radius: var(--radius-pill);
    background: color-mix(in srgb, var(--status-met) 18%, transparent);
    color: var(--status-met);
    font-size: var(--text-xs);
    font-weight: 650;
    white-space: nowrap;
  }
  .badge-quiet { background: var(--surface-2); color: var(--text-muted); }
  .upload-name { font-size: var(--text-sm); font-weight: 600; }
  .upload-score, .upload-hint { font-size: var(--text-sm); color: var(--text-muted); }

  .notice {
    margin: 0 0 var(--space-4);
    padding: var(--space-3) var(--space-4);
    border-radius: var(--radius);
    border: 1px solid var(--border);
    font-size: var(--text-sm);
    line-height: var(--leading-normal);
  }
  .notice-ok { border-color: color-mix(in srgb, var(--status-met) 45%, transparent); background: color-mix(in srgb, var(--status-met) 10%, transparent); }
  .notice-warn { border-color: color-mix(in srgb, var(--status-partial) 55%, transparent); background: color-mix(in srgb, var(--status-partial) 12%, transparent); }
  .notice-error { border-color: color-mix(in srgb, var(--status-not-met) 55%, transparent); background: color-mix(in srgb, var(--status-not-met) 10%, transparent); }
  .mono { font-family: var(--font-mono); font-size: var(--text-xs); }
</style>
