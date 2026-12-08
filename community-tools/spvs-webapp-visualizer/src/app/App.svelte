<script lang="ts">
  /**
   * App shell: nav, theme, routing. Views mount into <main>.
   *
   * Every view renders the standard by default -- there is no empty
   * state anywhere. An uploaded assessment is an overlay on top.
   */
  import { onMount } from "svelte";
  import { standard } from "./lib/standard";
  import { DEFAULT_VIEW, readRoute, writeRoute, type RouteState } from "./lib/router";
  import { GROUP_LABELS, VIEWS_BY_ID, viewsInGroup, type ViewGroup } from "./lib/views";
  import { layerStore } from "./layers/store.svelte";
  import UploadBar from "./components/UploadBar.svelte";
  import ControlWeb from "./views/web/ControlWeb.svelte";
  import Sunburst from "./views/Sunburst.svelte";
  import Subway from "./views/Subway.svelte";
  import PeriodicTable from "./views/PeriodicTable.svelte";
  import Heatmap from "./views/Heatmap.svelte";
  import Constellation from "./views/Constellation.svelte";
  import Sankey from "./views/Sankey.svelte";
  import RiskLens from "./views/RiskLens.svelte";
  import FrameworkLookup from "./views/FrameworkLookup.svelte";
  import Radar from "./views/Radar.svelte";
  import Equaliser from "./views/Equaliser.svelte";
  import Matrix from "./views/Matrix.svelte";
  import Compare from "./views/Compare.svelte";
  import Target from "./views/Target.svelte";
  import Roadmap from "./views/Roadmap.svelte";
  import SkillTree from "./views/SkillTree.svelte";
  import VersionHistory from "./views/VersionHistory.svelte";
  import AttackReplay from "./views/AttackReplay.svelte";

  const GROUPS: ViewGroup[] = ["explore", "map", "assess", "learn"];
  const THEME_KEY = "spvs_viz_theme";

  let route = $state<RouteState>({ view: DEFAULT_VIEW, params: {}, control: null });
  let theme = $state<"light" | "dark">("dark");

  const current = $derived(VIEWS_BY_ID.get(route.view) ?? VIEWS_BY_ID.get(DEFAULT_VIEW)!);

  function applyTheme(next: "light" | "dark") {
    theme = next;
    document.documentElement.setAttribute("data-theme", next);
    // A preference, not data: losing it is harmless, so failure is silent.
    try {
      localStorage.setItem(THEME_KEY, next);
    } catch {
      /* storage unavailable */
    }
  }

  function syncFromUrl() {
    const next = readRoute();
    // An unknown view id means a stale or hand-edited link. Fall back to
    // home and correct the URL rather than rendering nothing.
    if (!VIEWS_BY_ID.has(next.view)) {
      route = { ...next, view: DEFAULT_VIEW };
      writeRoute(route);
      return;
    }
    route = next;
  }

  function go(viewId: string, event?: Event) {
    event?.preventDefault();
    // A view change is navigation, so it pushes: Back returns to the
    // previous view. Filter changes replace, handled in phase 1.
    route = { ...route, view: viewId, control: null };
    writeRoute(route, false);
  }

  onMount(() => {
    let saved: string | null = null;
    try {
      saved = localStorage.getItem(THEME_KEY);
    } catch {
      /* storage unavailable */
    }
    // Dark unless the reader has chosen otherwise here, matching
    // spvs-webapp-control-explorer. Following the OS preference instead
    // meant the two tools could disagree on the same machine.
    applyTheme(saved === "dark" || saved === "light" ? saved : "dark");

    layerStore.load();

    syncFromUrl();
    if (!window.location.hash) writeRoute(route);

    window.addEventListener("hashchange", syncFromUrl);
    window.addEventListener("popstate", syncFromUrl);
    return () => {
      window.removeEventListener("hashchange", syncFromUrl);
      window.removeEventListener("popstate", syncFromUrl);
    };
  });
</script>

<a class="skip-link" href="#main">Skip to content</a>

<div class="app">
  <header class="topbar">
    <div class="brand">
      <h1 class="brand-title">SPVS Visualizer</h1>
      <span class="brand-version">{standard.version}</span>
    </div>
    <div class="topbar-spacer"></div>
    <button
      class="btn"
      type="button"
      onclick={() => applyTheme(theme === "dark" ? "light" : "dark")}
      aria-label="Switch to {theme === 'dark' ? 'light' : 'dark'} mode"
    >
      {theme === "dark" ? "Light" : "Dark"}
    </button>
  </header>

  <details class="about">
    <summary>What this is, and how to read it</summary>
    <div class="about-body">
      <p>
        Twenty views over the OWASP SPVS {standard.version} standard — {standard.controls.length} controls, 5
        pipeline stages, 3 maturity levels. Every view renders the standard itself, with nothing uploaded.
      </p>
      <p>
        <strong>Colour means level</strong> (L1/L2/L3) until you upload a filled-in audit workbook. Once one is
        loaded, the same views recolour to <strong>status</strong> instead — met, partial, not met, and so on —
        turning "what the standard contains" into "where this pipeline stands". Status colours carry their own
        shape too (●, ◐, ✕…), so the picture still reads without colour.
      </p>
      <p>
        Every chart below has its own legend, and a "View as table" toggle for reading the same data as text.
      </p>
    </div>
  </details>

  <div class="body">
    <nav class="rail" aria-label="Views">
      {#each GROUPS as group (group)}
        <div class="nav-group">
          <h2 class="nav-group-label">{GROUP_LABELS[group]}</h2>
          <ul class="nav-list">
            {#each viewsInGroup(group) as v (v.id)}
              <li>
                <a
                  class="nav-link"
                  href="#/{v.id}"
                  aria-current={v.id === current.id ? "page" : undefined}
                  onclick={(e) => go(v.id, e)}
                >
                  <span class="nav-n">{v.n}</span>
                  <span>{v.title}</span>
                  
                </a>
              </li>
            {/each}
          </ul>
        </div>
      {/each}
    </nav>

    <div class="nav-select-wrap">
      <label class="sr-only" for="view-select">Choose a view</label>
      <select
        id="view-select"
        class="nav-select"
        value={current.id}
        onchange={(e) => go((e.currentTarget as HTMLSelectElement).value)}
      >
        {#each GROUPS as group (group)}
          <optgroup label={GROUP_LABELS[group]}>
            {#each viewsInGroup(group) as v (v.id)}
              <option value={v.id}>{v.n}. {v.title}</option>
            {/each}
          </optgroup>
        {/each}
      </select>
    </div>

    <main class="content" id="main">
      <div class="view-head">
        <h2 class="view-title">{current.n}. {current.title}</h2>
        <p class="view-question">{current.question}</p>
      </div>

      <UploadBar />

      {#if current.id === "web"}<ControlWeb />
      {:else if current.id === "sunburst"}<Sunburst />
      {:else if current.id === "subway"}<Subway />
      {:else if current.id === "table"}<PeriodicTable />
      {:else if current.id === "heatmap"}<Heatmap />
      {:else if current.id === "constellation"}<Constellation />
      {:else if current.id === "sankey"}<Sankey />
      {:else if current.id === "risk"}<RiskLens />
      {:else if current.id === "lookup"}<FrameworkLookup />
      {:else if current.id === "radar"}<Radar />
      {:else if current.id === "equaliser"}<Equaliser />
      {:else if current.id === "matrix"}<Matrix />
      {:else if current.id === "diff"}<Compare mode="diff" />
      {:else if current.id === "teams"}<Compare mode="teams" />
      {:else if current.id === "target"}<Target />
      {:else if current.id === "roadmap"}<Roadmap />
      {:else if current.id === "peers"}<Compare mode="peers" />
      {:else if current.id === "skilltree"}<SkillTree />
      {:else if current.id === "history"}<VersionHistory />
      {:else if current.id === "replay"}<AttackReplay />
      {/if}

      <p class="data-note">
        Data: OWASP SPVS {standard.version}, {standard.controls.length} controls, read from the
        bundled requirements CSV. Nothing on this page is hardcoded.
      </p>
    </main>
  </div>
</div>
