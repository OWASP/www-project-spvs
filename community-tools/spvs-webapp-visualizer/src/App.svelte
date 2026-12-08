<script lang="ts">
  /**
   * App shell: nav, theme, routing. Views mount into <main>.
   *
   * Phase 0 ships the frame and a placeholder per view, so routing,
   * layout and the dark/light token set can be verified before any
   * chart exists. Each phase replaces placeholders with real views.
   */
  import { onMount } from "svelte";
  import { standard } from "./lib/standard";
  import { DEFAULT_VIEW, readRoute, writeRoute, type RouteState } from "./lib/router";
  import { GROUP_LABELS, VIEWS, VIEWS_BY_ID, viewsInGroup, type ViewGroup } from "./lib/views";

  const GROUPS: ViewGroup[] = ["explore", "map", "assess", "learn"];
  const THEME_KEY = "spvs_viz_theme";

  let route = $state<RouteState>({ view: DEFAULT_VIEW, params: {}, control: null });
  let theme = $state<"light" | "dark">("light");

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
    const prefersDark = window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? false;
    applyTheme(saved === "dark" || saved === "light" ? saved : prefersDark ? "dark" : "light");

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
                  {#if v.phase > 0}<span class="nav-soon">P{v.phase}</span>{/if}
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

      <div class="stat-row">
        <div class="stat"><strong>{standard.controls.length}</strong><span>Controls</span></div>
        <div class="stat"><strong>{standard.stages.length}</strong><span>Stages</span></div>
        <div class="stat"><strong>{standard.subCategories.length}</strong><span>Sub-categories</span></div>
        <div class="stat"><strong>{standard.controls.filter((c) => c.level === 1).length}</strong><span>Level 1</span></div>
        <div class="stat"><strong>{standard.controls.filter((c) => c.level === 2).length}</strong><span>Level 2</span></div>
        <div class="stat"><strong>{standard.controls.filter((c) => c.level === 3).length}</strong><span>Level 3</span></div>
      </div>

      <div class="placeholder">
        <h3>Not built yet &mdash; phase {current.phase}</h3>
        <p>{current.question}</p>
        <p>
          The data model, routing and tokens are in place. This view arrives in
          phase {current.phase} of the build.
        </p>
      </div>

      <p class="data-note">
        Data: OWASP SPVS {standard.version}, {standard.controls.length} controls, read from the
        bundled requirements CSV. Nothing on this page is hardcoded.
      </p>
    </main>
  </div>
</div>
