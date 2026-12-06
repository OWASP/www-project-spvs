// spvs-control-explorer's client-side logic. Everything here is plain DOM
// manipulation (no framework, no build step) over the static dataset in
// data.js plus per-control audit state persisted to localStorage. Rough
// map of this file, top to bottom: persistence -> sort/filter helpers ->
// table + filter-sidebar/popover rendering -> dashboard metrics ->
// the detail drawer -> event wiring -> init().
//
// Security note: all user-controlled text (notes, owner, tags, etc.) is
// written to the DOM via textContent (see the `el()` helper) or input
// `.value`, never via innerHTML with interpolated strings -- that's what
// keeps this safe from DOM-based XSS despite rendering free-form audit
// text the user themselves typed in. Keep it that way if you touch this file.
(function () {
  "use strict";

  var STORAGE_KEY = "spvs_audit_v1";
  var THEME_KEY = "spvs_theme";
  var SCHEMA_VERSION = "1.0";

  var STAGE_ORDER = ["Plan", "Develop", "Integrate (CI*)", "Release (CD*)", "Operate"];
  var STATUS_LIST = [
    { key: "not_started", label: "Not Started" },
    { key: "in_progress", label: "In Progress" },
    { key: "implemented", label: "Implemented" },
    { key: "not_applicable", label: "Not Applicable" }
  ];
  var STATUS_LABELS = {};
  var STATUS_ORDER_INDEX = {};
  STATUS_LIST.forEach(function (s, i) {
    STATUS_LABELS[s.key] = s.label;
    STATUS_ORDER_INDEX[s.key] = i;
  });

  var GROUP_CONTAINER_IDS = {
    stage: "filter-stage", level: "filter-level", status: "filter-status",
    subCategory: "filter-subcategory", tags: "filter-tags", userTags: "filter-usertags"
  };

  var CONTROLS = window.SPVS_CONTROLS || [];

  var state = {
    view: "controls",
    search: "",
    filters: { stage: new Set(), level: new Set(), status: new Set(), subCategory: new Set(), tags: new Set(), userTags: new Set() },
    sort: { key: "reqId", dir: "asc" },
    openReqId: null
  };

  var openPopoverGroup = null;
  var audits = loadAudits();

  // ---------- persistence (localStorage) ----------

  function loadAudits() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return {};
      var parsed = JSON.parse(raw);
      return parsed && typeof parsed === "object" ? parsed : {};
    } catch (e) {
      return {};
    }
  }

  function saveAudits() {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(audits));
    } catch (e) {
      // localStorage unavailable (e.g. file:// restrictions in some browsers) -- data still
      // lives in memory for this session; exporting is the reliable fallback.
    }
  }

  function getAudit(reqId) {
    return audits[reqId] || { status: "not_started", notes: "", owner: "", evidenceLink: "", userTags: [], lastReviewed: null };
  }

  function setAudit(reqId, patch) {
    var current = getAudit(reqId);
    audits[reqId] = Object.assign({}, current, patch);
    saveAudits();
  }

  // ---------- sort/filter helpers ----------

  // Splits each string into alternating digit/non-digit runs and compares
  // digit runs numerically -- so "V1.2" sorts before "V1.10" (a plain
  // string compare would put "V1.10" first, since "1" < "2" character-wise).
  function naturalCompare(a, b) {
    var ax = [], bx = [];
    a.replace(/(\d+)|(\D+)/g, function (_, d, s) { ax.push([d ? parseInt(d, 10) : Infinity, s || ""]); });
    b.replace(/(\d+)|(\D+)/g, function (_, d, s) { bx.push([d ? parseInt(d, 10) : Infinity, s || ""]); });
    while (ax.length && bx.length) {
      var an = ax.shift(), bn = bx.shift();
      var nn = (an[0] - bn[0]) || an[1].localeCompare(bn[1]);
      if (nn) return nn;
    }
    return ax.length - bx.length;
  }

  function uniqueSorted(values) {
    return Array.from(new Set(values)).sort(function (a, b) { return a.localeCompare(b); });
  }

  function allUserTags() {
    var tags = [];
    Object.keys(audits).forEach(function (reqId) {
      (audits[reqId].userTags || []).forEach(function (t) { tags.push(t); });
    });
    return uniqueSorted(tags);
  }

  function getGroupOptions(groupKey) {
    if (groupKey === "stage") return { options: STAGE_ORDER, labelFn: null };
    if (groupKey === "level") return { options: ["1", "2", "3"], labelFn: function (v) { return "Level " + v; } };
    if (groupKey === "status") return { options: STATUS_LIST.map(function (s) { return s.key; }), labelFn: function (k) { return STATUS_LABELS[k]; } };
    if (groupKey === "subCategory") return { options: uniqueSorted(CONTROLS.map(function (c) { return c.subCategory; })), labelFn: null };
    if (groupKey === "tags") return { options: uniqueSorted(CONTROLS.reduce(function (acc, c) { return acc.concat(c.tags); }, [])), labelFn: null };
    if (groupKey === "userTags") return { options: allUserTags(), labelFn: null };
    return { options: [], labelFn: null };
  }

  function matchesFilters(control, audit) {
    var f = state.filters;
    if (f.stage.size && !f.stage.has(control.stage)) return false;
    if (f.level.size && !f.level.has(String(control.level))) return false;
    if (f.subCategory.size && !f.subCategory.has(control.subCategory)) return false;
    if (f.status.size && !f.status.has(audit.status)) return false;
    if (f.tags.size && !control.tags.some(function (t) { return f.tags.has(t); })) return false;
    if (f.userTags.size && !(audit.userTags || []).some(function (t) { return f.userTags.has(t); })) return false;
    return true;
  }

  function matchesSearch(control, audit) {
    if (!state.search) return true;
    var haystack = [
      control.reqId, control.reqName, control.reqDescription,
      control.tags.join(" "), (audit.userTags || []).join(" "), audit.notes || ""
    ].join(" ").toLowerCase();
    return haystack.indexOf(state.search) !== -1;
  }

  function getFilteredSorted() {
    var rows = CONTROLS.map(function (c) { return { control: c, audit: getAudit(c.reqId) }; })
      .filter(function (row) { return matchesFilters(row.control, row.audit) && matchesSearch(row.control, row.audit); });

    var key = state.sort.key, dir = state.sort.dir === "asc" ? 1 : -1;
    rows.sort(function (ra, rb) {
      var a = ra.control, b = rb.control;
      if (key === "reqId") return dir * naturalCompare(a.reqId, b.reqId);
      if (key === "reqName") return dir * a.reqName.localeCompare(b.reqName);
      if (key === "stage") return dir * (STAGE_ORDER.indexOf(a.stage) - STAGE_ORDER.indexOf(b.stage));
      if (key === "level") return dir * (a.level - b.level);
      if (key === "status") return dir * (STATUS_ORDER_INDEX[ra.audit.status] - STATUS_ORDER_INDEX[rb.audit.status]);
      if (key === "lastReviewed") {
        var av = ra.audit.lastReviewed, bv = rb.audit.lastReviewed;
        if (!av && !bv) return 0;
        if (!av) return 1;
        if (!bv) return -1;
        return dir * (av < bv ? -1 : av > bv ? 1 : 0);
      }
      return 0;
    });
    return rows;
  }

  // ---------- DOM rendering (table, filter sidebar/popover, hero stats) ----------

  // Small createElement wrapper. The one rule that matters for security:
  // `text` always goes through .textContent, never .innerHTML -- see the
  // file-level note at the top of this file.
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") node.className = attrs[k];
      else if (k === "text") node.textContent = attrs[k];
      else node.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) { node.appendChild(c); });
    return node;
  }

  function renderOptionsInto(container, idPrefix, options, groupKey, labelFn) {
    container.innerHTML = "";
    if (!options.length) {
      container.appendChild(el("p", { class: "filter-empty-hint", text: "None yet." }));
      return;
    }
    options.forEach(function (value) {
      var id = idPrefix + "-" + groupKey + "-" + value.replace(/[^a-zA-Z0-9]/g, "_");
      var checkbox = el("input", { type: "checkbox", id: id });
      checkbox.checked = state.filters[groupKey].has(value);
      checkbox.addEventListener("change", function () {
        if (checkbox.checked) state.filters[groupKey].add(value);
        else state.filters[groupKey].delete(value);
        render();
      });
      var label = el("label", { for: id, text: labelFn ? labelFn(value) : value });
      container.appendChild(el("div", { class: "filter-option" }, [checkbox, label]));
    });
  }

  function renderFilterSidebar() {
    Object.keys(GROUP_CONTAINER_IDS).forEach(function (groupKey) {
      var container = document.getElementById(GROUP_CONTAINER_IDS[groupKey]);
      var g = getGroupOptions(groupKey);
      renderOptionsInto(container, "sidebar", g.options, groupKey, g.labelFn);
    });
  }

  function renderFilterButtonStates() {
    document.querySelectorAll(".th-filter-btn").forEach(function (btn) {
      var group = btn.getAttribute("data-filter-group");
      var hasFilters = state.filters[group] && state.filters[group].size > 0;
      btn.classList.toggle("active", hasFilters || openPopoverGroup === group);
    });
  }

  function closePopover() {
    openPopoverGroup = null;
    var pop = document.getElementById("col-filter-popover");
    pop.hidden = true;
    pop.innerHTML = "";
    renderFilterButtonStates();
  }

  function openPopover(groupKey, triggerBtn) {
    openPopoverGroup = groupKey;
    var pop = document.getElementById("col-filter-popover");
    var g = getGroupOptions(groupKey);
    renderOptionsInto(pop, "popover", g.options, groupKey, g.labelFn);
    pop.hidden = false;
    var rect = triggerBtn.getBoundingClientRect();
    pop.style.top = (rect.bottom + 6) + "px";
    var maxLeft = window.innerWidth - 220;
    pop.style.left = Math.max(8, Math.min(rect.left, maxLeft)) + "px";
    renderFilterButtonStates();
  }

  function refreshOpenPopover() {
    if (!openPopoverGroup) return;
    var pop = document.getElementById("col-filter-popover");
    var g = getGroupOptions(openPopoverGroup);
    renderOptionsInto(pop, "popover", g.options, openPopoverGroup, g.labelFn);
  }

  function renderTable(rows) {
    var tbody = document.getElementById("controls-tbody");
    tbody.innerHTML = "";
    rows.forEach(function (row) {
      var c = row.control, a = row.audit;
      var tagChips = c.tags.map(function (t) { return el("span", { class: "tag-chip", text: t }); });
      var statusBadge = el("span", { class: "status-badge " + a.status }, [
        el("span", { class: "status-dot " + a.status }),
        document.createTextNode(STATUS_LABELS[a.status])
      ]);
      var levelChip = el("span", { class: "level-chip level-" + c.level, text: String(c.level) });
      var tr = el("tr", {}, [
        el("td", { class: "req-id-cell", text: c.reqId }),
        el("td", {}, [el("span", { class: "stage-badge", text: c.stage })]),
        el("td", { class: "sub-category-text", text: c.subCategory }),
        el("td", { class: "req-name", text: c.reqName }),
        el("td", { class: "req-description-cell", text: c.reqDescription }),
        el("td", {}, [levelChip]),
        el("td", {}, tagChips),
        el("td", {}, [statusBadge]),
        el("td", { text: a.lastReviewed ? new Date(a.lastReviewed).toLocaleDateString() : "never" })
      ]);
      if (c.reqId === state.openReqId) tr.classList.add("selected");
      tr.addEventListener("click", function () {
        document.querySelectorAll("#controls-tbody tr.selected").forEach(function (r) { r.classList.remove("selected"); });
        tr.classList.add("selected");
        openDetail(c.reqId);
      });
      tbody.appendChild(tr);
    });
  }

  function renderSortIndicators() {
    document.querySelectorAll("#controls-table th").forEach(function (th) {
      th.classList.remove("sort-asc", "sort-desc");
    });
    var activeEl = document.querySelector('[data-sort-key="' + state.sort.key + '"]');
    if (activeEl) {
      var th = activeEl.closest("th");
      if (th) th.classList.add(state.sort.dir === "asc" ? "sort-asc" : "sort-desc");
    }
  }

  function render() {
    var rows = getFilteredSorted();
    document.getElementById("results-count").textContent = "Showing " + rows.length + " of " + CONTROLS.length + " controls";
    renderTable(rows);
    renderSortIndicators();
    renderFilterSidebar();
    renderFilterButtonStates();
    refreshOpenPopover();
  }

  // ---------- dashboard metrics ----------

  function buildBarRow(label, pct, valueText, color) {
    var clamped = Math.max(0, Math.min(100, pct));
    var fill = el("div", { class: "bar-fill", style: "width:" + clamped + "%;background:" + color });
    var track = el("div", { class: "bar-track" }, [fill]);
    var top = el("div", { class: "bar-row-top" }, [
      el("span", { class: "bar-row-label", text: label }),
      el("span", { class: "bar-row-value", text: valueText })
    ]);
    return el("div", { class: "bar-row" }, [top, track]);
  }

  function isImplemented(control) {
    return getAudit(control.reqId).status === "implemented";
  }

  // Metric 1: Overall Progress -- status distribution across all 291 controls.
  function renderOverallMetric() {
    var body = document.querySelector("#metric-overall .metric-body");
    body.innerHTML = "";
    var counts = { not_started: 0, in_progress: 0, implemented: 0, not_applicable: 0 };
    CONTROLS.forEach(function (c) { counts[getAudit(c.reqId).status]++; });
    var total = CONTROLS.length;
    var pctImplemented = total ? Math.round((counts.implemented / total) * 100) : 0;

    body.appendChild(el("div", { class: "stat-big", text: pctImplemented + "%" }));
    body.appendChild(el("div", { class: "stat-caption", text: counts.implemented + " of " + total + " controls implemented" }));

    var stacked = el("div", { class: "stacked-bar" });
    STATUS_LIST.forEach(function (s) {
      var pct = total ? (counts[s.key] / total) * 100 : 0;
      if (pct <= 0) return;
      stacked.appendChild(el("div", { class: "stacked-bar-segment", style: "width:" + pct + "%;background:var(--status-" + s.key + ")" }));
    });
    body.appendChild(stacked);

    var legend = el("div", { class: "legend" });
    STATUS_LIST.forEach(function (s) {
      legend.appendChild(el("div", { class: "legend-item" }, [
        el("span", { class: "legend-dot", style: "background:var(--status-" + s.key + ")" }),
        document.createTextNode(s.label + ": " + counts[s.key])
      ]));
    });
    body.appendChild(legend);
  }

  // Metric 2: Progress by Pipeline Stage -- % implemented within each SPVS stage.
  function renderStageMetric() {
    var body = document.querySelector("#metric-stage .metric-body");
    body.innerHTML = "";
    STAGE_ORDER.forEach(function (stage) {
      var inStage = CONTROLS.filter(function (c) { return c.stage === stage; });
      var implemented = inStage.filter(isImplemented).length;
      var pct = inStage.length ? (implemented / inStage.length) * 100 : 0;
      body.appendChild(buildBarRow(stage, pct, implemented + "/" + inStage.length, "var(--status-implemented)"));
    });
  }

  // Metric 3: Progress by Maturity Level -- % implemented within each level.
  function renderLevelMetric() {
    var body = document.querySelector("#metric-level .metric-body");
    body.innerHTML = "";
    [1, 2, 3].forEach(function (level) {
      var inLevel = CONTROLS.filter(function (c) { return c.level === level; });
      var implemented = inLevel.filter(isImplemented).length;
      var pct = inLevel.length ? (implemented / inLevel.length) * 100 : 0;
      body.appendChild(buildBarRow("Level " + level, pct, implemented + "/" + inLevel.length, "var(--status-implemented)"));
    });
  }

  // Metric 4: Weakest Coverage Areas -- lowest %-implemented CSV tags (3+ controls, to avoid noise).
  function renderTagsMetric() {
    var body = document.querySelector("#metric-tags .metric-body");
    body.innerHTML = "";
    var allTags = uniqueSorted(CONTROLS.reduce(function (acc, c) { return acc.concat(c.tags); }, []));
    var stats = allTags.map(function (tag) {
      var inTag = CONTROLS.filter(function (c) { return c.tags.indexOf(tag) !== -1; });
      var implemented = inTag.filter(isImplemented).length;
      return { tag: tag, total: inTag.length, implemented: implemented, pct: inTag.length ? (implemented / inTag.length) * 100 : 0 };
    }).filter(function (s) { return s.total >= 3; });
    stats.sort(function (a, b) { return a.pct - b.pct || b.total - a.total; });

    if (!stats.length) {
      body.appendChild(el("p", { class: "metric-empty-hint", text: "Not enough tagged controls yet." }));
      return;
    }
    stats.slice(0, 5).forEach(function (s) {
      body.appendChild(buildBarRow(s.tag, s.pct, s.implemented + "/" + s.total, "var(--status-in_progress)"));
    });
  }

  // Metric 5: Documentation Coverage -- controls with an owner, evidence link, or notes, regardless of status.
  function renderDocsMetric() {
    var body = document.querySelector("#metric-docs .metric-body");
    body.innerHTML = "";
    var documented = CONTROLS.filter(function (c) {
      var a = getAudit(c.reqId);
      return (a.owner && a.owner.trim()) || (a.evidenceLink && a.evidenceLink.trim()) || (a.notes && a.notes.trim());
    }).length;
    var total = CONTROLS.length;
    var pct = total ? (documented / total) * 100 : 0;

    body.appendChild(el("div", { class: "stat-big", text: Math.round(pct) + "%" }));
    body.appendChild(el("div", { class: "stat-caption", text: documented + " of " + total + " controls have an owner, evidence link, or notes" }));
    body.appendChild(buildBarRow("Documented", pct, documented + "/" + total, "var(--accent)"));
  }

  // Metric 6: Review Freshness -- how recently each control's status was last confirmed.
  function renderFreshnessMetric() {
    var body = document.querySelector("#metric-freshness .metric-body");
    body.innerHTML = "";
    var now = Date.now();
    var buckets = { never: 0, recent: 0, aging: 0, stale: 0 };
    CONTROLS.forEach(function (c) {
      var a = getAudit(c.reqId);
      if (!a.lastReviewed) { buckets.never++; return; }
      var days = (now - new Date(a.lastReviewed).getTime()) / 86400000;
      if (days <= 30) buckets.recent++;
      else if (days <= 90) buckets.aging++;
      else buckets.stale++;
    });
    var total = CONTROLS.length;
    [
      { label: "Reviewed within 30 days", count: buckets.recent, color: "var(--status-implemented)" },
      { label: "Reviewed 31-90 days ago", count: buckets.aging, color: "var(--status-in_progress)" },
      { label: "Stale (90+ days)", count: buckets.stale, color: "var(--status-not_applicable)" },
      { label: "Never reviewed", count: buckets.never, color: "var(--status-not_started)" }
    ].forEach(function (r) {
      var pct = total ? (r.count / total) * 100 : 0;
      body.appendChild(buildBarRow(r.label, pct, String(r.count), r.color));
    });
  }

  function renderDashboard() {
    renderOverallMetric();
    renderStageMetric();
    renderLevelMetric();
    renderTagsMetric();
    renderDocsMetric();
    renderFreshnessMetric();
  }

  function wireTabs() {
    document.querySelectorAll(".view-tab").forEach(function (btn) {
      btn.addEventListener("click", function () {
        state.view = btn.getAttribute("data-view");
        document.querySelectorAll(".view-tab").forEach(function (b) { b.classList.toggle("active", b === btn); });
        document.getElementById("controls-view").hidden = state.view !== "controls";
        document.getElementById("dashboard-view").hidden = state.view !== "dashboard";
        if (state.view === "dashboard") renderDashboard();
      });
    });
  }

  // ---------- detail drawer (slide-over audit panel) ----------

  function openDetail(reqId) {
    var control = CONTROLS.find(function (c) { return c.reqId === reqId; });
    if (!control) return;
    state.openReqId = reqId;
    var audit = getAudit(reqId);

    document.getElementById("detail-req-id").textContent = control.reqId;
    document.getElementById("detail-req-name").textContent = control.reqName;
    document.getElementById("detail-req-description").textContent = control.reqDescription;
    document.getElementById("detail-stage").textContent = control.stage;
    document.getElementById("detail-subcategory").textContent = control.subCategory;
    document.getElementById("detail-level").textContent = "Level " + control.level;
    var tagsContainer = document.getElementById("detail-csv-tags");
    tagsContainer.innerHTML = "";
    control.tags.forEach(function (t) { tagsContainer.appendChild(el("span", { class: "pill", text: t })); });

    document.getElementById("detail-status").value = audit.status;
    document.getElementById("detail-owner").value = audit.owner || "";
    document.getElementById("detail-evidence").value = audit.evidenceLink || "";
    document.getElementById("detail-usertags").value = (audit.userTags || []).join(", ");
    document.getElementById("detail-notes").value = audit.notes || "";
    document.getElementById("detail-last-reviewed").textContent = audit.lastReviewed ? new Date(audit.lastReviewed).toLocaleString() : "never";

    document.getElementById("detail-drawer").classList.add("open");
    document.getElementById("detail-drawer").setAttribute("aria-hidden", "false");
    document.getElementById("detail-backdrop").classList.add("open");
  }

  function closeDetail() {
    document.getElementById("detail-drawer").classList.remove("open");
    document.getElementById("detail-drawer").setAttribute("aria-hidden", "true");
    document.getElementById("detail-backdrop").classList.remove("open");
    state.openReqId = null;
    render();
  }

  function parseUserTags(value) {
    return value.split(",").map(function (t) { return t.trim(); }).filter(Boolean);
  }

  function wireDetailForm() {
    document.getElementById("detail-status").addEventListener("change", function (e) {
      if (!state.openReqId) return;
      setAudit(state.openReqId, { status: e.target.value, lastReviewed: new Date().toISOString() });
      document.getElementById("detail-last-reviewed").textContent = new Date().toLocaleString();
      render();
    });
    document.getElementById("detail-owner").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { owner: e.target.value });
    });
    document.getElementById("detail-evidence").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { evidenceLink: e.target.value });
    });
    document.getElementById("detail-usertags").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { userTags: parseUserTags(e.target.value) });
      renderFilterSidebar();
    });
    document.getElementById("detail-notes").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { notes: e.target.value });
    });
    document.getElementById("detail-close-btn").addEventListener("click", closeDetail);
    document.getElementById("detail-backdrop").addEventListener("click", closeDetail);
  }

  // ---------- event wiring ----------

  function wireSearch() {
    document.getElementById("search-input").addEventListener("input", function (e) {
      state.search = e.target.value.trim().toLowerCase();
      render();
    });
  }

  function wireSort() {
    document.querySelectorAll("[data-sort-key]").forEach(function (sortEl) {
      sortEl.addEventListener("click", function (e) {
        e.stopPropagation();
        var key = sortEl.getAttribute("data-sort-key");
        if (state.sort.key === key) state.sort.dir = state.sort.dir === "asc" ? "desc" : "asc";
        else { state.sort.key = key; state.sort.dir = "asc"; }
        render();
      });
    });
  }

  function wireColumnFilters() {
    document.querySelectorAll(".th-filter-btn").forEach(function (btn) {
      btn.addEventListener("click", function (e) {
        e.stopPropagation();
        var groupKey = btn.getAttribute("data-filter-group");
        if (openPopoverGroup === groupKey) { closePopover(); return; }
        openPopover(groupKey, btn);
      });
    });
    document.addEventListener("click", function (e) {
      var pop = document.getElementById("col-filter-popover");
      if (!pop.hidden && !pop.contains(e.target) && !e.target.classList.contains("th-filter-btn")) {
        closePopover();
      }
    });
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      if (openPopoverGroup) { closePopover(); return; }
      if (state.openReqId) closeDetail();
    });
  }

  function wireClearFilters() {
    document.getElementById("clear-filters-btn").addEventListener("click", function () {
      Object.keys(state.filters).forEach(function (k) { state.filters[k].clear(); });
      state.search = "";
      document.getElementById("search-input").value = "";
      render();
    });
  }

  function updateThemeIcon(theme) {
    var use = document.getElementById("theme-icon-use");
    use.setAttribute("href", theme === "dark" ? "#icon-sun" : "#icon-moon");
  }

  function wireTheme() {
    var toggle = document.getElementById("theme-toggle");
    var saved = null;
    try { saved = window.localStorage.getItem(THEME_KEY); } catch (e) {}
    if (saved === "light" || saved === "dark") {
      document.documentElement.setAttribute("data-theme", saved);
    }
    updateThemeIcon(document.documentElement.getAttribute("data-theme"));
    toggle.addEventListener("click", function () {
      var current = document.documentElement.getAttribute("data-theme");
      var next = current === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      updateThemeIcon(next);
      try { window.localStorage.setItem(THEME_KEY, next); } catch (e) {}
    });
  }

  function renderHeroStats() {
    var container = document.getElementById("hero-stats");
    container.innerHTML = "";
    var levelCounts = { 1: 0, 2: 0, 3: 0 };
    CONTROLS.forEach(function (c) { levelCounts[c.level]++; });
    var stages = uniqueSorted(CONTROLS.map(function (c) { return c.stage; })).length;

    var items = [
      { value: CONTROLS.length, label: "Total Controls" },
      { value: levelCounts[1], label: "Level 1", accent: true },
      { value: levelCounts[2], label: "Level 2" },
      { value: levelCounts[3], label: "Level 3" },
      { value: stages, label: "Pipeline Stages" }
    ];
    items.forEach(function (item) {
      container.appendChild(el("div", { class: "hero-stat" + (item.accent ? " accent" : "") }, [
        el("strong", { text: String(item.value) }),
        el("span", { text: item.label })
      ]));
    });
  }

  function buildExportPayload() {
    var summary = { total: CONTROLS.length, not_started: 0, in_progress: 0, implemented: 0, not_applicable: 0 };
    var exportAudits = {};
    CONTROLS.forEach(function (c) {
      var a = getAudit(c.reqId);
      summary[a.status] = (summary[a.status] || 0) + 1;
      exportAudits[c.reqId] = {
        status: a.status, notes: a.notes || "", owner: a.owner || "",
        evidence_link: a.evidenceLink || "", user_tags: a.userTags || [], last_reviewed: a.lastReviewed || null
      };
    });
    return {
      schema_version: SCHEMA_VERSION,
      generated_at: new Date().toISOString(),
      tool: { name: "spvs-control-explorer", source: "html" },
      summary: summary,
      audits: exportAudits
    };
  }

  function wireExportImport() {
    document.getElementById("export-btn").addEventListener("click", function () {
      var payload = buildExportPayload();
      var blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
      var url = URL.createObjectURL(blob);
      var a = document.createElement("a");
      a.href = url;
      a.download = "spvs-audit-export.json";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    });

    document.getElementById("import-file").addEventListener("change", function (e) {
      var file = e.target.files[0];
      if (!file) return;
      var reader = new FileReader();
      reader.onload = function () {
        try {
          var parsed = JSON.parse(reader.result);
          if (parsed.schema_version !== SCHEMA_VERSION) {
            console.warn("Importing a different schema_version (" + parsed.schema_version + "); attempting merge anyway.");
          }
          var imported = parsed.audits || {};
          Object.keys(imported).forEach(function (reqId) {
            var rec = imported[reqId];
            audits[reqId] = {
              status: rec.status || "not_started", notes: rec.notes || "", owner: rec.owner || "",
              evidenceLink: rec.evidence_link || "", userTags: rec.user_tags || [], lastReviewed: rec.last_reviewed || null
            };
          });
          saveAudits();
          render();
        } catch (err) {
          window.alert("Could not import this file: " + err.message);
        }
      };
      reader.readAsText(file);
      e.target.value = "";
    });
  }

  function init() {
    wireTheme();
    wireSearch();
    wireSort();
    wireColumnFilters();
    wireClearFilters();
    wireExportImport();
    wireDetailForm();
    wireTabs();
    renderHeroStats();
    render();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
