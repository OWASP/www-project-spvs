// spvs-webapp-control-explorer's client-side logic. Everything here is plain DOM
// manipulation (no framework, no build step) over the static dataset in
// data.js plus per-control audit state persisted to localStorage. Rough
// map of this file, top to bottom: validation -> persistence -> sort/filter
// helpers -> deep links -> table + filter rendering -> dashboard metrics ->
// the detail drawer -> bulk edit -> export/import -> keyboard -> init().
//
// Three invariants worth keeping if you edit this file:
//
// 1. All user-controlled text (notes, owner, tags, evidence) reaches the
//    DOM through .textContent (see the `el()` helper) or an input's
//    .value, never through innerHTML with interpolated strings. That is
//    what makes free-form audit text safe to render.
//
// 2. Dynamic styling goes through the CSSOM (node.style.width = ...), not
//    through style attributes. The page ships a Content-Security-Policy
//    with no 'unsafe-inline' in style-src, which blocks style attributes
//    but permits CSSOM writes.
//
// 3. Anything read back from a file -- including this tool's own export --
//    is untrusted until validated. See normalizeAuditRecord().
(function () {
  "use strict";

  var STORAGE_KEY = "spvs_audit_v1";
  var THEME_KEY = "spvs_theme";
  var DENSITY_KEY = "spvs_density";
  var ONBOARDED_KEY = "spvs_onboarded_v1";
  var GROUPING_KEY = "spvs_grouping_v1";
  var HISTORY_KEY = "spvs_history_v1";
  // Generous enough to cover a long audit without the key growing forever;
  // one entry per calendar day means this is roughly six months of history.
  var HISTORY_MAX_ENTRIES = 180;
  var VIEWS_KEY = "spvs_views_v1";
  var SCHEMA_VERSION = "1.0";
  // Generous for a 291-control audit (a full export is ~100 KB) and small
  // enough that a mistaken file selection fails fast instead of hanging the
  // tab parsing hundreds of megabytes.
  var MAX_IMPORT_BYTES = 10 * 1024 * 1024;

  var STAGE_ORDER = ["Plan", "Develop", "Integrate (CI*)", "Release (CD*)", "Operate"];
  var STATUS_LIST = [
    { key: "not_started", label: "Not Started" },
    { key: "in_progress", label: "In Progress" },
    { key: "implemented", label: "Implemented" },
    { key: "not_applicable", label: "Not Applicable" }
  ];
  var STATUS_LABELS = Object.create(null);
  var STATUS_ORDER_INDEX = Object.create(null);
  var VALID_STATUSES = Object.create(null);
  STATUS_LIST.forEach(function (s, i) {
    STATUS_LABELS[s.key] = s.label;
    STATUS_ORDER_INDEX[s.key] = i;
    VALID_STATUSES[s.key] = true;
  });

  // How the spvs-check CLI's verdict vocabulary maps onto this tool's
  // progress vocabulary. The authoritative copy of this table lives in the
  // CLI's report.py (STATUS_TO_AUDIT_STATE); keep the two in step.
  //
  // `skipped` means the CLI couldn't check the control at all (no --org,
  // an unsupported pipeline, etc.), not that the control doesn't apply --
  // mapping it to not_applicable would tell an auditor it's out of scope,
  // when the real state is "nobody has looked at this yet."
  var CLI_STATUS_MAP = {
    pass: "implemented",
    fail: "not_started",
    needs_review: "in_progress",
    skipped: "not_started",
    error: "not_started"
  };

  var GROUP_CONTAINER_IDS = {
    stage: "filter-stage", level: "filter-level", status: "filter-status",
    subCategory: "filter-subcategory", tags: "filter-tags", userTags: "filter-usertags",
    nist80053: "filter-nist80053", nistSsdf: "filter-nistssdf", owaspCicdTop10: "filter-owaspcicd"
  };

  // The compliance crosswalks carried through from the CSV. Each is a
  // multi-value list on a control, exactly like `tags`, so they reuse the
  // same option-building, filtering and rendering paths rather than
  // getting their own. Order here drives the order they appear in the
  // sidebar, the drawer and the exports.
  var MAPPING_FIELDS = [
    { key: "nist80053", label: "NIST 800-53" },
    { key: "nistSsdf", label: "NIST SSDF" },
    { key: "owaspCicdTop10", label: "OWASP CI/CD Top 10" }
  ];

  var CONTROLS = window.SPVS_CONTROLS || [];

  var state = {
    view: "controls",
    search: "",
    filters: {
      stage: new Set(), level: new Set(), status: new Set(), subCategory: new Set(),
      tags: new Set(), userTags: new Set(),
      nist80053: new Set(), nistSsdf: new Set(), owaspCicdTop10: new Set()
    },
    sort: { key: "reqId", dir: "asc" },
    openReqId: null,
    focusedReqId: null
  };

  var openPopoverGroup = null;
  var lastFocusedBeforeDrawer = null;
  var visibleRows = [];
  // Rows actually present in the tbody right now, in DOM order -- a subset
  // of visibleRows when grouping hides rows under a collapsed stage.
  // Keyboard navigation (j/k) walks this, not visibleRows: a collapsed row
  // isn't in the DOM to focus. Bulk edit intentionally keeps using
  // visibleRows -- collapsing is a display concern, not a filter.
  var displayedRows = [];
  var searchDebounce = null;
  var groupingEnabled = true;
  // Session-only: which stages are collapsed. Not persisted, same as
  // openPopoverGroup -- a reload starts with every group open.
  var collapsedStages = new Set();

  // ---------- validation ----------
  //
  // Everything below treats imported data as hostile. An unvalidated status
  // used to flow into counts[status]++ (producing NaN across the whole
  // dashboard), into a status label lookup (rendering "undefined"), and
  // into a className. None of those are exploitable on their own, but all
  // three are silent corruption from a file the user merely opened.

  function emptyAudit() {
    return { status: "not_started", notes: "", owner: "", evidenceLink: "", userTags: [], lastReviewed: null };
  }

  /** Coerce an arbitrary value into a valid audit record. Never throws. */
  function normalizeAuditRecord(raw) {
    var audit = emptyAudit();
    if (!raw || typeof raw !== "object") return audit;

    if (typeof raw.status === "string" && VALID_STATUSES[raw.status]) {
      audit.status = raw.status;
    }
    ["notes", "owner"].forEach(function (field) {
      if (typeof raw[field] === "string") audit[field] = raw[field];
    });
    var link = raw.evidenceLink !== undefined ? raw.evidenceLink : raw.evidence_link;
    if (typeof link === "string") audit.evidenceLink = link;

    var tags = raw.userTags !== undefined ? raw.userTags : raw.user_tags;
    if (Array.isArray(tags)) {
      audit.userTags = tags.filter(function (t) { return typeof t === "string" && t.trim(); })
        .map(function (t) { return t.trim(); });
    }

    var reviewed = raw.lastReviewed !== undefined ? raw.lastReviewed : raw.last_reviewed;
    // Must round-trip through Date: a malformed string would otherwise sort
    // unpredictably and render "Invalid Date" in the table.
    if (typeof reviewed === "string" && !isNaN(new Date(reviewed).getTime())) {
      audit.lastReviewed = reviewed;
    }
    return audit;
  }

  /**
   * Return a safe href for a user-supplied evidence link, or null.
   * Only http(s) survives -- a stored `javascript:` URL is the one way
   * free-form audit text could still execute if it became a link.
   */
  function safeHref(value) {
    if (typeof value !== "string" || !value.trim()) return null;
    try {
      var url = new URL(value.trim(), window.location.href);
      return (url.protocol === "http:" || url.protocol === "https:") ? url.href : null;
    } catch (e) {
      return null;
    }
  }

  // ---------- persistence (localStorage) ----------

  function showStorageWarning(message) {
    var banner = document.getElementById("storage-warning");
    if (!banner) return;
    banner.textContent = message;
    banner.hidden = false;
  }

  function loadAudits() {
    try {
      var raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) return Object.create(null);
      var parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== "object") return Object.create(null);
      // Stored data gets the same validation as imported data: it may have
      // been written by an older version, or hand-edited. Built with no
      // prototype so a reqId key of "__proto__" -- from a hand-edited
      // localStorage value or a merged import, see mergeImported() -- lands
      // as an inert own property instead of reaching the inherited
      // Object.prototype.__proto__ setter and reassigning this object's
      // prototype out from under it.
      var clean = Object.create(null);
      Object.keys(parsed).forEach(function (reqId) {
        clean[reqId] = normalizeAuditRecord(parsed[reqId]);
      });
      return clean;
    } catch (e) {
      showStorageWarning(
        "Saved audit data could not be read, so this session started empty. " +
        "Your previous export file, if you have one, is the way back."
      );
      return Object.create(null);
    }
  }

  /** Load the progress-trend history, same validate-don't-trust discipline
   *  as loadAudits(): a malformed or hand-edited entry is dropped rather
   *  than allowed to corrupt the sparkline with NaN/Invalid Date. */
  function loadHistory() {
    try {
      var raw = window.localStorage.getItem(HISTORY_KEY);
      if (!raw) return [];
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) return [];
      return parsed.filter(function (entry) {
        return entry && typeof entry === "object" &&
          typeof entry.date === "string" && !isNaN(new Date(entry.date).getTime()) &&
          typeof entry.pctImplemented === "number" && !isNaN(entry.pctImplemented) &&
          entry.counts && typeof entry.counts === "object" &&
          STATUS_LIST.every(function (s) { return typeof entry.counts[s.key] === "number"; });
      });
    } catch (e) {
      return [];
    }
  }

  function saveHistory(history) {
    try {
      window.localStorage.setItem(HISTORY_KEY, JSON.stringify(history));
    } catch (e) {
      // Best-effort: the trend is a convenience view, and saveAudits()
      // already surfaces the one storage warning that matters.
    }
  }

  /** One snapshot per calendar day -- a same-day edit overwrites today's
   *  entry rather than growing the history, so a busy audit session isn't
   *  180 points of noise from one day. */
  function recordHistorySnapshot() {
    var today = new Date().toISOString().slice(0, 10);
    var counts = computeStatusCounts();
    var total = CONTROLS.length;
    var pctImplemented = total ? Math.round((counts.implemented / total) * 100) : 0;
    var history = loadHistory();
    var idx = history.findIndex(function (h) { return h.date === today; });
    var entry = { date: today, counts: counts, pctImplemented: pctImplemented };
    if (idx !== -1) history[idx] = entry;
    else history.push(entry);
    if (history.length > HISTORY_MAX_ENTRIES) history = history.slice(history.length - HISTORY_MAX_ENTRIES);
    saveHistory(history);
  }

  function saveAudits() {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(audits));
      recordHistorySnapshot();
    } catch (e) {
      // Silence here would be the worst outcome: the user keeps auditing,
      // nothing is being saved, and they find out when they close the tab.
      var full = e && (e.name === "QuotaExceededError" || e.code === 22);
      showStorageWarning(
        full
          ? "Browser storage is full, so changes are no longer being saved. Export now to avoid losing this session."
          : "This browser is not saving changes (storage is unavailable, which is common when opening a " +
            "file directly from disk). Your work is kept in memory for this tab only -- export before closing it."
      );
    }
  }

  var audits = loadAudits();

  function getAudit(reqId) {
    return audits[reqId] || emptyAudit();
  }

  function setAudit(reqId, patch) {
    audits[reqId] = Object.assign({}, getAudit(reqId), patch);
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
      // Infinity - Infinity is NaN, which is falsy, so a pair of non-digit
      // runs correctly falls through to the string comparison.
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

  // Derived from the dataset, not from audit state, so it's computed once
  // rather than on every keystroke (it was the main cost of re-rendering
  // the filter sidebar during search).
  var STATIC_OPTIONS = {
    subCategory: uniqueSorted(CONTROLS.map(function (c) { return c.subCategory; })),
    tags: uniqueSorted(CONTROLS.reduce(function (acc, c) { return acc.concat(c.tags); }, []))
  };
  MAPPING_FIELDS.forEach(function (field) {
    STATIC_OPTIONS[field.key] = uniqueSorted(
      CONTROLS.reduce(function (acc, c) { return acc.concat(c[field.key] || []); }, [])
    );
  });

  function getGroupOptions(groupKey) {
    if (groupKey === "stage") return { options: STAGE_ORDER, labelFn: null };
    if (groupKey === "level") return { options: ["1", "2", "3"], labelFn: function (v) { return "Level " + v; } };
    if (groupKey === "status") return { options: STATUS_LIST.map(function (s) { return s.key; }), labelFn: function (k) { return STATUS_LABELS[k]; } };
    if (groupKey === "subCategory") return { options: STATIC_OPTIONS.subCategory, labelFn: null };
    if (groupKey === "tags") return { options: STATIC_OPTIONS.tags, labelFn: null };
    if (groupKey === "userTags") return { options: allUserTags(), labelFn: null };
    if (STATIC_OPTIONS[groupKey]) return { options: STATIC_OPTIONS[groupKey], labelFn: null };
    return { options: [], labelFn: null };
  }

  /**
   * exceptGroup, if given, skips that one filter group's own check -- used
   * by countForFilterOption() to answer "how many rows would this option
   * add," which has to ignore the group the option itself belongs to while
   * still respecting every other active filter.
   */
  function matchesFilters(control, audit, exceptGroup) {
    var f = state.filters;
    if (exceptGroup !== "stage" && f.stage.size && !f.stage.has(control.stage)) return false;
    if (exceptGroup !== "level" && f.level.size && !f.level.has(String(control.level))) return false;
    if (exceptGroup !== "subCategory" && f.subCategory.size && !f.subCategory.has(control.subCategory)) return false;
    if (exceptGroup !== "status" && f.status.size && !f.status.has(audit.status)) return false;
    if (exceptGroup !== "tags" && f.tags.size && !control.tags.some(function (t) { return f.tags.has(t); })) return false;
    if (exceptGroup !== "userTags" && f.userTags.size && !(audit.userTags || []).some(function (t) { return f.userTags.has(t); })) return false;
    for (var i = 0; i < MAPPING_FIELDS.length; i++) {
      var key = MAPPING_FIELDS[i].key;
      if (exceptGroup !== key && f[key].size && !(control[key] || []).some(function (v) { return f[key].has(v); })) return false;
    }
    return true;
  }

  /** Whether one control/audit pair carries a given filter group's value --
   *  the per-option half of matchesFilters(), used for live filter counts. */
  function valueMatchesGroup(groupKey, value, control, audit) {
    if (groupKey === "stage") return control.stage === value;
    if (groupKey === "level") return String(control.level) === value;
    if (groupKey === "status") return audit.status === value;
    if (groupKey === "subCategory") return control.subCategory === value;
    if (groupKey === "tags") return control.tags.indexOf(value) !== -1;
    if (groupKey === "userTags") return (audit.userTags || []).indexOf(value) !== -1;
    if (MAPPING_FIELDS.some(function (f) { return f.key === groupKey; })) {
      return (control[groupKey] || []).indexOf(value) !== -1;
    }
    return false;
  }

  /** Rows this option would add on top of every other active filter and
   *  the current search -- "if I check this," not "regardless of my other
   *  filters," which is the standard faceted-search count semantics. */
  function countForFilterOption(groupKey, value) {
    var count = 0;
    CONTROLS.forEach(function (c) {
      var a = getAudit(c.reqId);
      if (!matchesSearch(c, a)) return;
      if (!matchesFilters(c, a, groupKey)) return;
      if (!valueMatchesGroup(groupKey, value, c, a)) return;
      count++;
    });
    return count;
  }

  function matchesSearch(control, audit) {
    if (!state.search) return true;
    var haystack = [
      control.reqId, control.reqName, control.reqDescription,
      control.tags.join(" "), (audit.userTags || []).join(" "),
      audit.notes || "", audit.owner || "",
      // Searching "CICD-SEC-6" or "SA-15" should find the controls that
      // map to it -- that is how someone arrives from a framework they
      // already report against.
      MAPPING_FIELDS.map(function (f) { return (control[f.key] || []).join(" "); }).join(" ")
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
        // Unreviewed controls sort last in either direction: "never" is
        // not a date, and burying them under a descending sort would hide
        // exactly the rows someone sorting by review age is looking for.
        if (!av && !bv) return 0;
        if (!av) return 1;
        if (!bv) return -1;
        return dir * (av < bv ? -1 : av > bv ? 1 : 0);
      }
      return 0;
    });
    return rows;
  }

  // ---------- deep links ----------
  //
  // The hash carries a control id (#V3.7.1) so a specific control can be
  // linked; the query string carries the filter state so a filtered view
  // can be. Both are read on load and written on change.

  /** Plain-object snapshot of filters/search/sort -- the shared shape
   *  behind both the URL (deep links) and saved views, so the two can't
   *  drift into two different serializations of the same state. */
  function serializeState() {
    var filters = {};
    Object.keys(state.filters).forEach(function (group) {
      if (state.filters[group].size) filters[group] = Array.from(state.filters[group]);
    });
    return { filters: filters, search: state.search, sort: { key: state.sort.key, dir: state.sort.dir } };
  }

  /** The inverse of serializeState() -- treated as untrusted, same as any
   *  other localStorage-backed value: unknown filter groups, non-string
   *  values and a missing/malformed sort all fall back to a safe default
   *  rather than throwing or corrupting state.filters' Sets. */
  function applyState(data) {
    Object.keys(state.filters).forEach(function (group) { state.filters[group].clear(); });
    if (data && data.filters && typeof data.filters === "object") {
      Object.keys(state.filters).forEach(function (group) {
        var values = data.filters[group];
        if (!Array.isArray(values)) return;
        values.forEach(function (v) { if (typeof v === "string" && v) state.filters[group].add(v); });
      });
    }
    state.search = (data && typeof data.search === "string") ? data.search : "";
    if (data && data.sort && typeof data.sort.key === "string") {
      state.sort = { key: data.sort.key, dir: data.sort.dir === "desc" ? "desc" : "asc" };
    } else {
      state.sort = { key: "reqId", dir: "asc" };
    }
  }

  function readStateFromUrl() {
    var params = new URLSearchParams(window.location.search);
    var data = { filters: {}, search: "", sort: null };
    Object.keys(state.filters).forEach(function (group) {
      var raw = params.get(group);
      if (raw) data.filters[group] = raw.split(",").filter(Boolean);
    });
    var q = params.get("q");
    if (q) data.search = q.toLowerCase();
    var sort = params.get("sort");
    if (sort) {
      var parts = sort.split(":");
      data.sort = { key: parts[0], dir: parts[1] === "desc" ? "desc" : "asc" };
    }
    applyState(data);
  }

  function writeStateToUrl() {
    var data = serializeState();
    var params = new URLSearchParams();
    Object.keys(data.filters).forEach(function (group) { params.set(group, data.filters[group].join(",")); });
    if (data.search) params.set("q", data.search);
    if (data.sort.key !== "reqId" || data.sort.dir !== "asc") {
      params.set("sort", data.sort.key + ":" + data.sort.dir);
    }
    var query = params.toString();
    var hash = state.openReqId ? "#" + state.openReqId : "";
    // replaceState, not pushState: filtering is not navigation, and
    // stacking every keystroke into history would make Back useless.
    window.history.replaceState(null, "", window.location.pathname + (query ? "?" + query : "") + hash);
  }

  // ---------- DOM rendering (table, filter sidebar/popover, hero stats) ----------

  // Small createElement wrapper. Two rules that matter:
  // - `text` always goes through .textContent, never .innerHTML.
  // - `styles` is applied through the CSSOM, not as a style attribute,
  //   because the page's CSP has no 'unsafe-inline' in style-src.
  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === "class") node.className = attrs[k];
      else if (k === "text") node.textContent = attrs[k];
      else if (k === "styles") Object.keys(attrs[k]).forEach(function (prop) { node.style[prop] = attrs[k][prop]; });
      else node.setAttribute(k, attrs[k]);
    });
    (children || []).forEach(function (c) { node.appendChild(c); });
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function renderOptionsInto(container, idPrefix, options, groupKey, labelFn) {
    clear(container);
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
      var baseLabel = labelFn ? labelFn(value) : value;
      var label = el("label", { for: id, text: baseLabel + " (" + countForFilterOption(groupKey, value) + ")" });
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
      btn.setAttribute("aria-expanded", String(openPopoverGroup === group));
    });
  }

  function closePopover() {
    openPopoverGroup = null;
    var pop = document.getElementById("col-filter-popover");
    pop.hidden = true;
    clear(pop);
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

  /** The per-row status dropdown. This is what makes auditing 85 controls
   *  a matter of 85 keystrokes rather than 85 drawer round-trips. */
  function buildStatusSelect(reqId, status) {
    var select = el("select", { class: "status-select " + status, "aria-label": "Status for " + reqId });
    STATUS_LIST.forEach(function (s) {
      var option = el("option", { value: s.key, text: s.label });
      if (s.key === status) option.selected = true;
      select.appendChild(option);
    });
    select.addEventListener("change", function (e) {
      applyStatus(reqId, e.target.value);
      render();
    });
    // Without this a click on the select also opens the drawer behind it.
    select.addEventListener("click", function (e) { e.stopPropagation(); });
    return select;
  }

  function buildRow(row) {
    var c = row.control, a = row.audit;
    var tagChips = c.tags.map(function (t) { return el("span", { class: "tag-chip", text: t }); });
    var levelChip = el("span", { class: "level-chip level-" + c.level, text: String(c.level) });
    // Level 1 and still Not Started is the combination worth spotting
    // while scanning -- foundational and least done.
    var reqIdChildren = [];
    if (c.level === 1 && a.status === "not_started") {
      reqIdChildren.push(el("span", { class: "risk-flag", "aria-label": "Level 1, not started", title: "Level 1, not started" }));
    }
    reqIdChildren.push(document.createTextNode(c.reqId));
    var tr = el("tr", { tabindex: "-1", "data-req-id": c.reqId }, [
      el("td", { class: "req-id-cell" }, reqIdChildren),
      el("td", {}, [el("span", { class: "stage-badge", text: c.stage })]),
      // Long text lives in an inner div so compact mode can line-clamp
      // it. Clamping needs display:-webkit-box, which on a <td> drops the
      // cell out of table layout entirely and makes rows *taller*.
      el("td", { class: "sub-category-text" }, [el("div", { class: "cell-clamp", text: c.subCategory })]),
      el("td", { class: "req-name" }, [el("div", { class: "cell-clamp", text: c.reqName })]),
      el("td", { class: "req-description-cell" }, [el("div", { class: "cell-clamp", text: c.reqDescription })]),
      el("td", {}, [levelChip]),
      el("td", {}, tagChips),
      el("td", {}, [buildStatusSelect(c.reqId, a.status)]),
      el("td", { class: "reviewed-cell", text: a.lastReviewed ? new Date(a.lastReviewed).toLocaleDateString() : "never" })
    ]);
    if (c.reqId === state.openReqId) tr.classList.add("selected");
    if (c.reqId === state.focusedReqId) tr.classList.add("focused");
    tr.addEventListener("click", function () { focusRow(c.reqId); openDetail(c.reqId); });
    tr.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        openDetail(c.reqId);
      }
    });
    return tr;
  }

  function toggleStage(stage) {
    if (collapsedStages.has(stage)) collapsedStages.delete(stage);
    else collapsedStages.add(stage);
    render();
  }

  /** A clickable, collapsible divider row for one SPVS stage -- a count
   *  and a small inline progress bar over exactly the rows currently shown
   *  in that stage, so it reflects the active filters/search like the rest
   *  of the table does. */
  function buildStageHeaderRow(stage, groupRows) {
    var implemented = groupRows.filter(function (r) { return r.audit.status === "implemented"; }).length;
    var total = groupRows.length;
    var pct = total ? (implemented / total) * 100 : 0;
    var collapsed = collapsedStages.has(stage);
    var inner = el("div", { class: "stage-group-inner" }, [
      el("span", { class: "stage-chevron" }),
      el("span", { class: "stage-group-label", text: stage }),
      el("div", { class: "stage-group-track" }, [
        el("div", { class: "stage-group-fill", styles: { width: pct + "%" } })
      ]),
      el("span", { class: "stage-group-count", text: implemented + "/" + total })
    ]);
    var tr = el("tr", {
      class: "stage-group-row" + (collapsed ? " collapsed" : ""),
      "data-stage": stage, tabindex: "0", role: "button", "aria-expanded": String(!collapsed)
    }, [el("td", { colspan: "9" }, [inner])]);
    tr.addEventListener("click", function () { toggleStage(stage); });
    tr.addEventListener("keydown", function (e) {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        toggleStage(stage);
      }
    });
    return tr;
  }

  function renderTable(rows) {
    var tbody = document.getElementById("controls-tbody");
    clear(tbody);
    var fragment = document.createDocumentFragment();
    displayedRows = [];

    if (groupingEnabled) {
      STAGE_ORDER.forEach(function (stage) {
        var groupRows = rows.filter(function (r) { return r.control.stage === stage; });
        if (!groupRows.length) return;
        fragment.appendChild(buildStageHeaderRow(stage, groupRows));
        if (collapsedStages.has(stage)) return;
        groupRows.forEach(function (row) {
          fragment.appendChild(buildRow(row));
          displayedRows.push(row);
        });
      });
    } else {
      rows.forEach(function (row) {
        fragment.appendChild(buildRow(row));
        displayedRows.push(row);
      });
    }

    tbody.appendChild(fragment);
  }

  function renderSortIndicators() {
    document.querySelectorAll("#controls-table th").forEach(function (th) {
      th.classList.remove("sort-asc", "sort-desc");
      if (th.hasAttribute("aria-sort")) th.setAttribute("aria-sort", "none");
    });
    var activeEl = document.querySelector('[data-sort-key="' + state.sort.key + '"]');
    if (activeEl) {
      var th = activeEl.closest("th");
      if (th) {
        th.classList.add(state.sort.dir === "asc" ? "sort-asc" : "sort-desc");
        th.setAttribute("aria-sort", state.sort.dir === "asc" ? "ascending" : "descending");
      }
    }
  }

  /** Ambient status in the sticky header, visible while filtering/auditing
   *  on the Controls tab without switching to the Dashboard. */
  function renderHeaderProgress() {
    var track = document.getElementById("header-progress-track");
    if (!track) return;
    clear(track);
    var counts = computeStatusCounts();
    var total = CONTROLS.length;
    STATUS_LIST.forEach(function (s) {
      var pct = total ? (counts[s.key] / total) * 100 : 0;
      if (pct <= 0) return;
      track.appendChild(el("div", {
        class: "progress-strip-segment",
        styles: { width: pct + "%", background: "var(--status-" + s.key + ")" }
      }));
    });
    var pctImplemented = total ? Math.round((counts.implemented / total) * 100) : 0;
    document.getElementById("header-progress-label").textContent = pctImplemented + "% implemented";
  }

  function render() {
    visibleRows = getFilteredSorted();
    document.getElementById("results-count").textContent =
      "Showing " + visibleRows.length + " of " + CONTROLS.length + " controls";
    renderTable(visibleRows);
    renderSortIndicators();
    renderFilterSidebar();
    renderFilterButtonStates();
    refreshOpenPopover();
    updateBulkBar();
    renderHeaderProgress();
    writeStateToUrl();
  }

  // ---------- dashboard metrics ----------

  function buildBarRow(label, pct, valueText, color) {
    var clamped = Math.max(0, Math.min(100, pct));
    var fill = el("div", { class: "bar-fill", styles: { width: clamped + "%", background: color } });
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

  /** Status distribution across all controls -- shared by the Dashboard's
   *  Overall Progress metric and the header's ambient progress strip, so
   *  the two can't drift out of sync. */
  function computeStatusCounts() {
    var counts = { not_started: 0, in_progress: 0, implemented: 0, not_applicable: 0 };
    CONTROLS.forEach(function (c) { counts[getAudit(c.reqId).status]++; });
    return counts;
  }

  function metricBody(id) {
    var body = document.querySelector("#" + id + " .metric-body");
    clear(body);
    return body;
  }

  // Metric 1: Overall Progress -- status distribution across all controls.
  function renderOverallMetric() {
    var body = metricBody("metric-overall");
    // getAudit() always returns a validated status, so every increment
    // lands in a real bucket -- this used to produce NaN on imported data
    // carrying an unrecognized status.
    var counts = computeStatusCounts();
    var total = CONTROLS.length;
    var pctImplemented = total ? Math.round((counts.implemented / total) * 100) : 0;

    body.appendChild(el("div", { class: "stat-big", text: pctImplemented + "%" }));
    body.appendChild(el("div", { class: "stat-caption", text: counts.implemented + " of " + total + " controls implemented" }));

    var stacked = el("div", { class: "stacked-bar" });
    STATUS_LIST.forEach(function (s) {
      var pct = total ? (counts[s.key] / total) * 100 : 0;
      if (pct <= 0) return;
      stacked.appendChild(el("div", {
        class: "stacked-bar-segment",
        styles: { width: pct + "%", background: "var(--status-" + s.key + ")" }
      }));
    });
    body.appendChild(stacked);

    var legend = el("div", { class: "legend" });
    STATUS_LIST.forEach(function (s) {
      legend.appendChild(el("div", { class: "legend-item" }, [
        el("span", { class: "legend-dot", styles: { background: "var(--status-" + s.key + ")" } }),
        document.createTextNode(s.label + ": " + counts[s.key])
      ]));
    });
    body.appendChild(legend);
  }

  // Metric 2: Progress by Pipeline Stage -- % implemented within each SPVS stage.
  function renderStageMetric() {
    var body = metricBody("metric-stage");
    STAGE_ORDER.forEach(function (stage) {
      var inStage = CONTROLS.filter(function (c) { return c.stage === stage; });
      var implemented = inStage.filter(isImplemented).length;
      var pct = inStage.length ? (implemented / inStage.length) * 100 : 0;
      body.appendChild(buildBarRow(stage, pct, implemented + "/" + inStage.length, "var(--status-implemented)"));
    });
  }

  // Metric 3: Progress by Maturity Level -- % implemented within each level.
  function renderLevelMetric() {
    var body = metricBody("metric-level");
    [1, 2, 3].forEach(function (level) {
      var inLevel = CONTROLS.filter(function (c) { return c.level === level; });
      var implemented = inLevel.filter(isImplemented).length;
      var pct = inLevel.length ? (implemented / inLevel.length) * 100 : 0;
      body.appendChild(buildBarRow("Level " + level, pct, implemented + "/" + inLevel.length, "var(--status-implemented)"));
    });
  }

  // Metric 4: Weakest Coverage Areas -- lowest %-implemented CSV tags (3+ controls, to avoid noise).
  function renderTagsMetric() {
    var body = metricBody("metric-tags");
    var stats = STATIC_OPTIONS.tags.map(function (tag) {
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
    var body = metricBody("metric-docs");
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
    var body = metricBody("metric-freshness");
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

  // Metric 7: Progress Trend -- % implemented per day, from this browser's own history.
  function renderTrendMetric() {
    var body = metricBody("metric-trend");
    var history = loadHistory();
    if (history.length < 2) {
      body.appendChild(el("p", {
        class: "metric-empty-hint",
        text: "Keep auditing on different days to build a trend -- one snapshot isn't one yet."
      }));
      return;
    }
    var sparkline = el("div", { class: "sparkline" });
    history.forEach(function (entry) {
      sparkline.appendChild(el("div", {
        class: "sparkline-bar",
        styles: { height: Math.max(2, entry.pctImplemented) + "%" },
        title: entry.date + ": " + entry.pctImplemented + "% implemented"
      }));
    });
    body.appendChild(sparkline);
    var first = history[0], last = history[history.length - 1];
    var delta = last.pctImplemented - first.pctImplemented;
    var deltaText = (delta > 0 ? "+" : "") + delta + "% since " + first.date;
    body.appendChild(el("div", {
      class: "stat-caption",
      text: last.pctImplemented + "% implemented today (" + deltaText + ")"
    }));
  }

  function renderDashboard() {
    renderOverallMetric();
    renderStageMetric();
    renderLevelMetric();
    renderTagsMetric();
    renderDocsMetric();
    renderFreshnessMetric();
    renderTrendMetric();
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

  // ---------- toast ----------

  var toastTimer = null;

  /** A small bottom-of-screen confirmation, optionally with one action
   *  button (used for Undo). Replaces this file's own text with
   *  .textContent only, same as everywhere else; calling this again before
   *  the previous toast's timer fires simply replaces it. */
  function showToast(message, actionLabel, actionFn, duration) {
    var container = document.getElementById("toast-container");
    if (toastTimer) { window.clearTimeout(toastTimer); toastTimer = null; }
    clear(container);
    var toast = el("div", { class: "toast" }, [el("span", { text: message })]);
    if (actionLabel && actionFn) {
      var btn = el("button", { class: "toast-action", type: "button", text: actionLabel });
      btn.addEventListener("click", function () {
        window.clearTimeout(toastTimer);
        toastTimer = null;
        container.hidden = true;
        clear(container);
        actionFn();
      });
      toast.appendChild(btn);
    }
    container.appendChild(toast);
    container.hidden = false;
    toastTimer = window.setTimeout(function () {
      container.hidden = true;
      clear(container);
      toastTimer = null;
    }, duration || 2500);
  }

  // ---------- status changes ----------

  function applyStatus(reqId, status) {
    if (!VALID_STATUSES[status]) return;
    setAudit(reqId, { status: status, lastReviewed: new Date().toISOString() });
    showToast(reqId + " set to " + STATUS_LABELS[status]);
  }

  function updateBulkBar() {
    var apply = document.getElementById("bulk-apply");
    var select = document.getElementById("bulk-status");
    apply.disabled = !select.value || !visibleRows.length;
    apply.textContent = visibleRows.length && select.value
      ? "Apply to " + visibleRows.length
      : "Apply";
  }

  function wireBulkEdit() {
    var select = document.getElementById("bulk-status");
    var apply = document.getElementById("bulk-apply");
    select.addEventListener("change", updateBulkBar);
    apply.addEventListener("click", function () {
      var status = select.value;
      if (!VALID_STATUSES[status] || !visibleRows.length) return;
      // Snapshot every row's record before changing it: setAudit() never
      // mutates the existing record in place, it swaps in a whole new
      // object, so these references stay exactly as they were. A control
      // never touched before has no key in `audits` at all (getAudit()
      // falls back to emptyAudit() without adding one) -- undo has to
      // delete the key rather than write a default record back, or it
      // would leave the store less sparse than it started.
      var previous = visibleRows.map(function (row) {
        var reqId = row.control.reqId;
        return {
          reqId: reqId,
          record: getAudit(reqId),
          hadRecord: Object.prototype.hasOwnProperty.call(audits, reqId)
        };
      });
      previous.forEach(function (p) { applyStatus(p.reqId, status); });
      select.value = "";
      render();
      showToast(
        "Set " + previous.length + " control(s) to \"" + STATUS_LABELS[status] + "\"",
        "Undo",
        function () {
          previous.forEach(function (p) {
            if (p.hadRecord) audits[p.reqId] = p.record;
            else delete audits[p.reqId];
          });
          saveAudits();
          render();
        },
        8000
      );
    });
  }

  // ---------- detail drawer (slide-over audit panel) ----------

  function openDetail(reqId) {
    var control = CONTROLS.find(function (c) { return c.reqId === reqId; });
    if (!control) return;
    lastFocusedBeforeDrawer = document.activeElement;
    state.openReqId = reqId;
    var audit = getAudit(reqId);

    document.getElementById("detail-req-id").textContent = control.reqId;
    document.getElementById("detail-req-name").textContent = control.reqName;
    document.getElementById("detail-req-description").textContent = control.reqDescription;
    document.getElementById("detail-stage").textContent = control.stage;
    document.getElementById("detail-subcategory").textContent = control.subCategory;
    document.getElementById("detail-level").textContent = "Level " + control.level;
    var tagsContainer = document.getElementById("detail-csv-tags");
    clear(tagsContainer);
    control.tags.forEach(function (t) { tagsContainer.appendChild(el("span", { class: "pill", text: t })); });

    // Compliance crosswalks. A control with no published mapping says so
    // rather than rendering an empty row, because a blank here is
    // genuinely ambiguous between "unmapped" and "we forgot to load it".
    var mapContainer = document.getElementById("detail-mappings");
    clear(mapContainer);
    MAPPING_FIELDS.forEach(function (field) {
      var values = control[field.key] || [];
      var row = el("div", { class: "mapping-row" }, [
        el("span", { class: "mapping-label", text: field.label })
      ]);
      var pills = el("div", { class: "mapping-values" });
      if (values.length) {
        values.forEach(function (v) { pills.appendChild(el("span", { class: "pill pill-map", text: v })); });
      } else {
        pills.appendChild(el("span", { class: "mapping-empty", text: "no published mapping" }));
      }
      row.appendChild(pills);
      mapContainer.appendChild(row);
    });

    document.getElementById("detail-status").value = audit.status;
    document.getElementById("detail-owner").value = audit.owner || "";
    document.getElementById("detail-evidence").value = audit.evidenceLink || "";
    document.getElementById("detail-usertags").value = (audit.userTags || []).join(", ");
    document.getElementById("detail-notes").value = audit.notes || "";
    renderLinkifiedNotes(audit.notes || "");
    document.getElementById("detail-last-reviewed").textContent =
      audit.lastReviewed ? new Date(audit.lastReviewed).toLocaleString() : "never";
    updateEvidenceLink(audit.evidenceLink || "");

    var drawer = document.getElementById("detail-drawer");
    drawer.classList.add("open");
    drawer.setAttribute("aria-hidden", "false");
    document.getElementById("detail-backdrop").classList.add("open");
    // Move focus into the panel: without this a keyboard user opens the
    // drawer and their focus stays on the row behind it.
    document.getElementById("detail-status").focus();
    writeStateToUrl();
  }

  function closeDetail() {
    var drawer = document.getElementById("detail-drawer");
    drawer.classList.remove("open");
    drawer.setAttribute("aria-hidden", "true");
    document.getElementById("detail-backdrop").classList.remove("open");
    state.openReqId = null;
    render();
    if (lastFocusedBeforeDrawer && document.contains(lastFocusedBeforeDrawer)) {
      lastFocusedBeforeDrawer.focus();
    } else {
      focusRow(state.focusedReqId);
    }
    lastFocusedBeforeDrawer = null;
  }

  /** Keep Tab inside the drawer while it is open. */
  function trapFocus(container, event) {
    if (event.key !== "Tab") return;
    var focusable = container.querySelectorAll("button, input, select, textarea, a[href]");
    if (!focusable.length) return;
    var first = focusable[0], last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) {
      event.preventDefault();
      last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault();
      first.focus();
    }
  }

  function updateEvidenceLink(value) {
    var anchor = document.getElementById("detail-evidence-link");
    var href = safeHref(value);
    if (href) {
      anchor.href = href;
      anchor.hidden = false;
    } else {
      // Also clear the href: leaving a stale one behind would keep a
      // previous control's link clickable on a non-URL value.
      anchor.removeAttribute("href");
      anchor.hidden = true;
    }
  }

  var BARE_URL_RE = /https?:\/\/\S+/g;

  /** Shows a read-only preview of Notes with any bare http(s) URL swapped
   *  for a real link -- everything else stays plain text/textContent,
   *  never innerHTML, and the link itself still goes through safeHref()'s
   *  allowlist (always http/https here by construction, but checked the
   *  same way as the Evidence field for consistency and defense in depth).
   *  Hidden entirely when there's no link to show, since otherwise it
   *  would just be a second, read-only copy of the textarea above it. */
  function renderLinkifiedNotes(text) {
    var container = document.getElementById("detail-notes-preview");
    clear(container);
    if (!text) { container.hidden = true; return; }
    var lastIndex = 0, hasLink = false, match;
    BARE_URL_RE.lastIndex = 0;
    while ((match = BARE_URL_RE.exec(text)) !== null) {
      if (match.index > lastIndex) container.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
      var href = safeHref(match[0]);
      if (href) {
        hasLink = true;
        container.appendChild(el("a", { href: href, rel: "noopener noreferrer", target: "_blank", text: match[0] }));
      } else {
        container.appendChild(document.createTextNode(match[0]));
      }
      lastIndex = match.index + match[0].length;
    }
    if (lastIndex < text.length) container.appendChild(document.createTextNode(text.slice(lastIndex)));
    container.hidden = !hasLink;
  }

  function parseUserTags(value) {
    return value.split(",").map(function (t) { return t.trim(); }).filter(Boolean);
  }

  function wireDetailForm() {
    document.getElementById("detail-status").addEventListener("change", function (e) {
      if (!state.openReqId) return;
      applyStatus(state.openReqId, e.target.value);
      document.getElementById("detail-last-reviewed").textContent = new Date().toLocaleString();
      render();
    });
    document.getElementById("detail-owner").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { owner: e.target.value });
    });
    document.getElementById("detail-evidence").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { evidenceLink: e.target.value });
      updateEvidenceLink(e.target.value);
    });
    document.getElementById("detail-usertags").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { userTags: parseUserTags(e.target.value) });
      renderFilterSidebar();
    });
    document.getElementById("detail-notes").addEventListener("input", function (e) {
      if (state.openReqId) setAudit(state.openReqId, { notes: e.target.value });
      renderLinkifiedNotes(e.target.value);
    });
    document.getElementById("detail-close-btn").addEventListener("click", closeDetail);
    document.getElementById("detail-backdrop").addEventListener("click", closeDetail);
    document.getElementById("detail-drawer").addEventListener("keydown", function (e) {
      trapFocus(this, e);
    });
  }

  // ---------- event wiring ----------

  function wireSearch() {
    document.getElementById("search-input").addEventListener("input", function (e) {
      var value = e.target.value.trim().toLowerCase();
      // Debounced: a full re-render rebuilds 291 rows and the whole filter
      // sidebar, which is more than a keystroke should cost.
      window.clearTimeout(searchDebounce);
      searchDebounce = window.setTimeout(function () {
        state.search = value;
        render();
      }, 120);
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
  }

  function clearAllFilters() {
    Object.keys(state.filters).forEach(function (k) { state.filters[k].clear(); });
    state.search = "";
    document.getElementById("search-input").value = "";
  }

  /** A named bookmark of serializeState()'s shape -- validated the same way
   *  as any other localStorage-backed value on the way back in. applyState()
   *  does its own per-field validation, so a saved view only needs to be
   *  an object with a usable name here. */
  function loadViews() {
    try {
      var raw = window.localStorage.getItem(VIEWS_KEY);
      if (!raw) return [];
      var parsed = JSON.parse(raw);
      if (!Array.isArray(parsed)) return [];
      return parsed
        .filter(function (v) { return v && typeof v === "object" && typeof v.name === "string" && v.name.trim(); })
        .map(function (v) { return { name: v.name.trim(), state: (v.state && typeof v.state === "object") ? v.state : {} }; });
    } catch (e) {
      return [];
    }
  }

  function saveViews(views) {
    try {
      window.localStorage.setItem(VIEWS_KEY, JSON.stringify(views));
    } catch (e) {
      // Best-effort, same as saveHistory(): a saved view is a convenience,
      // not audit data.
    }
  }

  function renderSavedViews() {
    var container = document.getElementById("saved-views-list");
    clear(container);
    var views = loadViews();
    if (!views.length) {
      container.appendChild(el("p", {
        class: "filter-empty-hint",
        text: "Save a filter/search/sort combination to come back to it."
      }));
      return;
    }
    views.forEach(function (view, index) {
      var applyBtn = el("button", { class: "saved-view-apply", type: "button", title: "Apply \"" + view.name + "\"", text: view.name });
      applyBtn.addEventListener("click", function () {
        applyState(view.state);
        document.getElementById("search-input").value = state.search;
        render();
      });
      var deleteBtn = el("button", {
        class: "saved-view-delete", type: "button",
        "aria-label": "Delete saved view " + view.name, title: "Delete", text: "×"
      });
      deleteBtn.addEventListener("click", function (e) {
        e.stopPropagation();
        var remaining = loadViews();
        remaining.splice(index, 1);
        saveViews(remaining);
        renderSavedViews();
      });
      container.appendChild(el("div", { class: "saved-view-row" }, [applyBtn, deleteBtn]));
    });
  }

  function wireSavedViews() {
    document.getElementById("save-view-btn").addEventListener("click", function () {
      var name = window.prompt("Name this view:");
      if (!name || !name.trim()) return;
      var views = loadViews();
      views.push({ name: name.trim(), state: serializeState() });
      saveViews(views);
      renderSavedViews();
    });
    renderSavedViews();
  }

  function wireClearFilters() {
    document.getElementById("clear-filters-btn").addEventListener("click", function () {
      clearAllFilters();
      render();
    });
    // Quick views: the two scopes almost every audit starts from.
    document.getElementById("preset-level1").addEventListener("click", function () {
      clearAllFilters();
      state.filters.level.add("1");
      render();
    });
    document.getElementById("preset-gaps").addEventListener("click", function () {
      clearAllFilters();
      state.filters.status.add("not_started");
      state.filters.status.add("in_progress");
      render();
    });
  }

  function updateThemeIcon(theme) {
    document.getElementById("theme-icon-use").setAttribute("href", theme === "dark" ? "#icon-sun" : "#icon-moon");
  }

  function readStored(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }

  function writeStored(key, value) {
    try { window.localStorage.setItem(key, value); } catch (e) { /* preference, not data -- losing it is harmless */ }
  }

  function wireTheme() {
    var toggle = document.getElementById("theme-toggle");
    var saved = readStored(THEME_KEY);
    if (saved === "light" || saved === "dark") {
      document.documentElement.setAttribute("data-theme", saved);
    }
    updateThemeIcon(document.documentElement.getAttribute("data-theme"));
    toggle.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      document.documentElement.setAttribute("data-theme", next);
      updateThemeIcon(next);
      writeStored(THEME_KEY, next);
    });
  }

  function applyDensity(density) {
    document.documentElement.setAttribute("data-density", density);
    document.getElementById("density-icon-use")
      .setAttribute("href", density === "compact" ? "#icon-grid" : "#icon-list");
  }

  function wireDensity() {
    // Comfortable rows show ~6 controls on a laptop screen; compact roughly
    // triples that, which is the difference between scanning a stage and
    // scrolling through it.
    var saved = readStored(DENSITY_KEY);
    applyDensity(saved === "compact" ? "compact" : "comfortable");
    document.getElementById("density-toggle").addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-density") === "compact" ? "comfortable" : "compact";
      applyDensity(next);
      writeStored(DENSITY_KEY, next);
    });
  }

  /** One-time card above the table pointing a new user at the Level 1
   *  preset instead of 291 Not Started rows -- the same advice the README
   *  gives in prose, as one click. */
  function wireOnboarding() {
    var card = document.getElementById("onboarding-card");
    if (readStored(ONBOARDED_KEY)) return;
    card.hidden = false;
    function dismiss() {
      card.hidden = true;
      writeStored(ONBOARDED_KEY, "1");
    }
    document.getElementById("onboarding-level1").addEventListener("click", function () {
      document.getElementById("preset-level1").click();
      dismiss();
    });
    document.getElementById("onboarding-dismiss").addEventListener("click", dismiss);
  }

  function wireGrouping() {
    var saved = readStored(GROUPING_KEY);
    groupingEnabled = saved === null ? true : saved === "on";
    var toggle = document.getElementById("grouping-toggle");
    toggle.setAttribute("aria-pressed", String(groupingEnabled));
    toggle.addEventListener("click", function () {
      groupingEnabled = !groupingEnabled;
      writeStored(GROUPING_KEY, groupingEnabled ? "on" : "off");
      toggle.setAttribute("aria-pressed", String(groupingEnabled));
      render();
    });
  }

  function renderHeroStats() {
    var container = document.getElementById("hero-stats");
    clear(container);
    var levelCounts = { 1: 0, 2: 0, 3: 0 };
    CONTROLS.forEach(function (c) { levelCounts[c.level]++; });
    var stages = uniqueSorted(CONTROLS.map(function (c) { return c.stage; })).length;

    [
      { value: CONTROLS.length, label: "Total Controls" },
      { value: levelCounts[1], label: "Level 1", accent: true },
      { value: levelCounts[2], label: "Level 2" },
      { value: levelCounts[3], label: "Level 3" },
      { value: stages, label: "Pipeline Stages" }
    ].forEach(function (item) {
      container.appendChild(el("div", { class: "hero-stat" + (item.accent ? " accent" : "") }, [
        el("strong", { text: String(item.value) }),
        el("span", { text: item.label })
      ]));
    });
  }

  // ---------- export / import ----------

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
      tool: { name: "spvs-webapp-control-explorer", source: "html" },
      summary: summary,
      audits: exportAudits
    };
  }

  /** RFC 4180 quoting. Note the leading-formula guard -- see below. */
  function csvCell(value) {
    var text = value === null || value === undefined ? "" : String(value);
    // A cell starting with = + - @ is executed as a formula by Excel and
    // Sheets on open. Audit notes are free text the user typed, so this
    // export would otherwise be a spreadsheet-injection vector against
    // whoever opens the file. Prefixing a single quote neutralizes it.
    if (/^[=+\-@\t\r]/.test(text)) text = "'" + text;
    return '"' + text.replace(/"/g, '""') + '"';
  }

  function buildCsv() {
    var headers = ["req_id", "stage", "sub_category", "req_name", "description", "level", "tags",
                   "nist_800_53", "nist_ssdf", "owasp_cicd_top10",
                   "status", "owner", "evidence_link", "user_tags", "notes", "last_reviewed"];
    var lines = [headers.map(csvCell).join(",")];
    getFilteredSorted().forEach(function (row) {
      var c = row.control, a = row.audit;
      lines.push([
        c.reqId, c.stage, c.subCategory, c.reqName, c.reqDescription, c.level, c.tags.join("; "),
        (c.nist80053 || []).join("; "), (c.nistSsdf || []).join("; "), (c.owaspCicdTop10 || []).join("; "),
        STATUS_LABELS[a.status], a.owner, a.evidenceLink,
        (a.userTags || []).join("; "), a.notes, a.lastReviewed
      ].map(csvCell).join(","));
    });
    return lines.join("\r\n") + "\r\n";
  }

  function buildMarkdown() {
    var rows = getFilteredSorted();
    var counts = { not_started: 0, in_progress: 0, implemented: 0, not_applicable: 0 };
    CONTROLS.forEach(function (c) { counts[getAudit(c.reqId).status]++; });

    var lines = [
      "# OWASP SPVS 2.0 Self-Assessment",
      "",
      "- Generated: " + new Date().toISOString(),
      "- Tool: spvs-webapp-control-explorer",
      "- Showing: " + rows.length + " of " + CONTROLS.length + " controls",
      "",
      "## Summary",
      "",
      "| Status | Count |",
      "|---|---|"
    ];
    STATUS_LIST.forEach(function (s) { lines.push("| " + s.label + " | " + counts[s.key] + " |"); });
    lines.push("", "## Controls", "",
               "| Req ID | Stage | Level | Requirement | NIST 800-53 | NIST SSDF | OWASP CI/CD | Status | Owner | Evidence | Notes |",
               "|---|---|---|---|---|---|---|---|---|---|---|");

    rows.forEach(function (row) {
      var c = row.control, a = row.audit;
      // Escape pipes so one note cannot break the table structure.
      var cell = function (v) { return String(v === null || v === undefined ? "" : v).replace(/\|/g, "\\|").replace(/\n/g, " "); };
      lines.push("| " + [
        c.reqId, c.stage, c.level, cell(c.reqName),
        cell((c.nist80053 || []).join(", ")), cell((c.nistSsdf || []).join(", ")),
        cell((c.owaspCicdTop10 || []).join(", ")),
        STATUS_LABELS[a.status], cell(a.owner), cell(a.evidenceLink), cell(a.notes)
      ].join(" | ") + " |");
    });
    return lines.join("\n") + "\n";
  }

  function downloadFile(filename, text, mime) {
    var blob = new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var a = el("a", { href: url, download: filename });
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  }

  // Named so the command palette can call the same three actions the
  // export menu's own click handlers trigger, instead of duplicating them.
  function exportJson() {
    downloadFile("spvs-audit-export.json", JSON.stringify(buildExportPayload(), null, 2), "application/json");
  }

  function exportCsv() {
    downloadFile("spvs-audit-export.csv", buildCsv(), "text/csv");
  }

  function exportMarkdown() {
    downloadFile("spvs-audit-report.md", buildMarkdown(), "text/markdown");
  }

  var EXPORT_ACTIONS = { json: exportJson, csv: exportCsv, md: exportMarkdown };

  function wireExportMenu() {
    var btn = document.getElementById("export-btn");
    var menu = document.getElementById("export-menu");

    function closeMenu() {
      menu.hidden = true;
      btn.setAttribute("aria-expanded", "false");
    }

    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      menu.hidden = !menu.hidden;
      btn.setAttribute("aria-expanded", String(!menu.hidden));
    });
    document.addEventListener("click", function (e) {
      if (!menu.hidden && !menu.contains(e.target) && e.target !== btn) closeMenu();
    });

    menu.querySelectorAll("[data-export]").forEach(function (item) {
      item.addEventListener("click", function () {
        EXPORT_ACTIONS[item.getAttribute("data-export")]();
        closeMenu();
      });
    });
  }

  // ---------- command palette ----------

  // Fixed commands the palette can run, beyond jumping to a control.
  // Reuses each control's own button/toggle rather than duplicating its
  // logic, so the palette can never drift from what the UI itself does.
  var COMMAND_LIST = [
    { label: "Export JSON (re-importable backup)", run: exportJson },
    { label: "Export CSV (spreadsheet)", run: exportCsv },
    { label: "Export Markdown (report)", run: exportMarkdown },
    { label: "Toggle light/dark theme", run: function () { document.getElementById("theme-toggle").click(); } },
    { label: "Toggle row density", run: function () { document.getElementById("density-toggle").click(); } },
    { label: "Toggle grouping by stage", run: function () { document.getElementById("grouping-toggle").click(); } },
    { label: "Clear all filters", run: function () { document.getElementById("clear-filters-btn").click(); } },
    { label: "Quick view: Level 1 only", run: function () { document.getElementById("preset-level1").click(); } },
    { label: "Quick view: Unfinished only", run: function () { document.getElementById("preset-gaps").click(); } }
  ];

  var paletteResults = [];
  var paletteActiveIndex = -1;

  /** Empty query shows the fixed commands (291 unsorted controls would be
   *  noise); a non-empty query substring-matches both, same philosophy as
   *  the main search box's matchesSearch(). */
  function computePaletteResults(query) {
    var q = query.trim().toLowerCase();
    if (!q) return COMMAND_LIST.map(function (cmd) { return { type: "command", command: cmd }; });
    var results = [];
    CONTROLS.forEach(function (c) {
      if ((c.reqId + " " + c.reqName).toLowerCase().indexOf(q) !== -1) {
        results.push({ type: "control", control: c });
      }
    });
    COMMAND_LIST.forEach(function (cmd) {
      if (cmd.label.toLowerCase().indexOf(q) !== -1) results.push({ type: "command", command: cmd });
    });
    return results.slice(0, 40);
  }

  function updatePaletteActive() {
    var items = document.querySelectorAll(".command-palette-item");
    items.forEach(function (node, i) { node.classList.toggle("active", i === paletteActiveIndex); });
    if (paletteActiveIndex >= 0 && items[paletteActiveIndex]) {
      items[paletteActiveIndex].scrollIntoView({ block: "nearest" });
    }
  }

  function renderPaletteResults(results) {
    var container = document.getElementById("command-palette-results");
    clear(container);
    paletteResults = results;
    paletteActiveIndex = results.length ? 0 : -1;
    if (!results.length) {
      container.appendChild(el("p", { class: "command-palette-empty", text: "No matches." }));
      return;
    }
    results.forEach(function (r, i) {
      var item = r.type === "control"
        ? el("button", { class: "command-palette-item", type: "button" }, [
            el("span", { class: "command-palette-item-reqid", text: r.control.reqId }),
            el("span", { class: "command-palette-item-label", text: r.control.reqName })
          ])
        : el("button", { class: "command-palette-item", type: "button" }, [
            el("span", { class: "command-palette-item-label", text: r.command.label })
          ]);
      if (i === 0) item.classList.add("active");
      item.addEventListener("click", function () { runPaletteResult(r); });
      container.appendChild(item);
    });
  }

  function runPaletteResult(r) {
    closeCommandPalette();
    if (r.type === "control") openControl(r.control.reqId);
    else r.command.run();
  }

  function openCommandPalette() {
    var input = document.getElementById("command-palette-input");
    input.value = "";
    renderPaletteResults(computePaletteResults(""));
    document.getElementById("command-palette").hidden = false;
    document.getElementById("command-palette-backdrop").classList.add("open");
    input.focus();
  }

  function closeCommandPalette() {
    document.getElementById("command-palette").hidden = true;
    document.getElementById("command-palette-backdrop").classList.remove("open");
  }

  function wireCommandPalette() {
    var input = document.getElementById("command-palette-input");
    input.addEventListener("input", function () {
      renderPaletteResults(computePaletteResults(input.value));
    });
    input.addEventListener("keydown", function (e) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        if (paletteResults.length) paletteActiveIndex = Math.min(paletteResults.length - 1, paletteActiveIndex + 1);
        updatePaletteActive();
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        if (paletteResults.length) paletteActiveIndex = Math.max(0, paletteActiveIndex - 1);
        updatePaletteActive();
      } else if (e.key === "Enter") {
        e.preventDefault();
        if (paletteActiveIndex >= 0 && paletteResults[paletteActiveIndex]) runPaletteResult(paletteResults[paletteActiveIndex]);
      } else if (e.key === "Escape") {
        e.preventDefault();
        closeCommandPalette();
      }
    });
    document.getElementById("command-palette").addEventListener("keydown", function (e) { trapFocus(this, e); });
    document.getElementById("command-palette-backdrop").addEventListener("click", closeCommandPalette);

    // Cmd/Ctrl+K must work from anywhere, including while typing in a
    // field -- that's the point of a command palette -- so this bypasses
    // the isTypingTarget() guard wireKeyboard() uses for its own shortcuts.
    document.addEventListener("keydown", function (e) {
      if (!(e.ctrlKey || e.metaKey) || (e.key !== "k" && e.key !== "K")) return;
      e.preventDefault();
      if (!document.getElementById("command-palette").hidden) { closeCommandPalette(); return; }
      // Don't stack this on top of another modal that already has focus.
      if (state.openReqId || !document.getElementById("shortcuts-dialog").hidden ||
          !document.getElementById("import-diff-dialog").hidden) {
        return;
      }
      openCommandPalette();
    });
  }

  /**
   * Merge an imported file into the current audit state.
   * Accepts this tool's own export and a spvs-check CLI report.json,
   * telling them apart by shape rather than trusting a declared source.
   * Returns a short description of what was merged, or throws.
   */
  function mergeImported(parsed) {
    if (!parsed || typeof parsed !== "object") throw new Error("not a JSON object");

    if (parsed.audits && typeof parsed.audits === "object") {
      var count = 0;
      Object.keys(parsed.audits).forEach(function (reqId) {
        audits[reqId] = normalizeAuditRecord(parsed.audits[reqId]);
        count++;
      });
      return count + " control(s) from an explorer export";
    }

    if (Array.isArray(parsed.results)) {
      // A spvs-check CLI report. Its verdicts become audit statuses, and
      // its evidence strings become notes -- the whole point of the
      // integration is not retyping what the CLI already proved.
      var imported = 0;
      parsed.results.forEach(function (result) {
        if (!result || typeof result.req_id !== "string") return;
        var mapped = CLI_STATUS_MAP[result.status];
        if (!mapped) return;
        var existing = getAudit(result.req_id);
        var evidence = typeof result.evidence === "string" ? result.evidence : "";
        // skipped and error mean nothing was checked: keep the status and
        // review date on record, and only note why.
        var unchecked = result.status === "skipped" || result.status === "error";
        var line = evidence ? "[spvs-check] " + evidence : "";
        var notes = existing.notes;
        if (line && notes.indexOf(line) === -1) notes = notes ? notes + "\n" + line : line;
        var reviewed = typeof result.checked_at === "string" ? result.checked_at : new Date().toISOString();
        audits[result.req_id] = normalizeAuditRecord(Object.assign({}, existing, {
          status: unchecked ? existing.status : mapped,
          notes: notes,
          lastReviewed: unchecked ? existing.lastReviewed : reviewed
        }));
        imported++;
      });
      if (!imported) throw new Error("a CLI report with no usable results");
      return imported + " automated result(s) from a spvs-check report";
    }

    throw new Error("unrecognized format (expected an explorer export or a spvs-check report.json)");
  }

  function hasExistingWork() {
    return Object.keys(audits).some(function (reqId) {
      var a = audits[reqId];
      return a.status !== "not_started" || a.notes || a.owner || a.evidenceLink || (a.userTags || []).length;
    });
  }

  /** Per-control status changes an explorer-export import would make,
   *  computed against live audit state without applying anything -- the
   *  preview behind the import confirmation. Only status is diffed (other
   *  fields like notes/owner always merge silently, same as today); status
   *  is the one field whose change actually shifts the Dashboard. */
  function buildImportDiff(parsedAudits) {
    var changes = [];
    Object.keys(parsedAudits).forEach(function (reqId) {
      var incomingStatus = normalizeAuditRecord(parsedAudits[reqId]).status;
      var currentStatus = getAudit(reqId).status;
      if (currentStatus !== incomingStatus) {
        changes.push({ reqId: reqId, from: currentStatus, to: incomingStatus });
      }
    });
    return changes;
  }

  function buildImportDiffRow(change) {
    var improved = STATUS_ORDER_INDEX[change.to] > STATUS_ORDER_INDEX[change.from];
    return el("div", { class: "import-diff-row" + (improved ? " improved" : " regressed") }, [
      el("span", { class: "import-diff-reqid", text: change.reqId }),
      el("span", { class: "import-diff-from", text: STATUS_LABELS[change.from] }),
      el("span", { class: "import-diff-arrow", text: "→" }),
      el("span", { class: "import-diff-to", text: STATUS_LABELS[change.to] })
    ]);
  }

  var pendingImportConfirm = null;

  function closeImportDiff() {
    pendingImportConfirm = null;
    document.getElementById("import-diff-dialog").hidden = true;
    document.getElementById("import-diff-backdrop").classList.remove("open");
  }

  /** Shows what an explorer-export import would actually change instead of
   *  today's one-size-fits-all "this cannot be undone, continue?" -- onConfirm
   *  runs the real merge only if the user clicks through. */
  function showImportDiff(changes, onConfirm) {
    pendingImportConfirm = onConfirm;
    var summaryEl = document.getElementById("import-diff-summary");
    var list = document.getElementById("import-diff-list");
    clear(list);
    if (changes.length) {
      summaryEl.textContent = changes.length + " control(s) would change status:";
      changes.forEach(function (c) { list.appendChild(buildImportDiffRow(c)); });
    } else {
      summaryEl.textContent = "No control's status would change. Other fields (owner, evidence, " +
        "notes, tags) may still update for any control this file covers.";
    }
    document.getElementById("import-diff-dialog").hidden = false;
    document.getElementById("import-diff-backdrop").classList.add("open");
    document.getElementById("import-diff-confirm").focus();
  }

  function wireImportDiff() {
    document.getElementById("import-diff-confirm").addEventListener("click", function () {
      var confirmed = pendingImportConfirm;
      closeImportDiff();
      if (confirmed) confirmed();
    });
    document.getElementById("import-diff-cancel").addEventListener("click", closeImportDiff);
    document.getElementById("import-diff-close").addEventListener("click", closeImportDiff);
    document.getElementById("import-diff-backdrop").addEventListener("click", closeImportDiff);
    document.getElementById("import-diff-dialog").addEventListener("keydown", function (e) { trapFocus(this, e); });
  }

  function finishImport(parsed) {
    try {
      var summary = mergeImported(parsed);
      saveAudits();
      render();
      window.alert("Imported " + summary + ".");
    } catch (err) {
      window.alert("Could not import this file: " + err.message);
    }
  }

  function wireImport() {
    document.getElementById("import-file").addEventListener("change", function (e) {
      var file = e.target.files[0];
      e.target.value = "";  // reset first, so re-picking the same file fires again
      if (!file) return;

      if (file.size > MAX_IMPORT_BYTES) {
        window.alert("That file is " + Math.round(file.size / 1048576) + " MB, which is far larger than any " +
                     "SPVS audit export. Nothing was imported.");
        return;
      }

      var reader = new FileReader();
      reader.onerror = function () { window.alert("That file could not be read."); };
      reader.onload = function () {
        var parsed;
        try {
          parsed = JSON.parse(reader.result);
        } catch (err) {
          window.alert("That file is not valid JSON, so nothing was imported.");
          return;
        }
        if (parsed && parsed.schema_version && parsed.schema_version !== SCHEMA_VERSION) {
          if (!window.confirm("This file reports schema_version " + parsed.schema_version + "; this tool expects " +
                              SCHEMA_VERSION + ". Some fields may not line up.\n\nImport anyway?")) {
            return;
          }
        }

        if (!hasExistingWork()) {
          finishImport(parsed);
          return;
        }

        // Explorer-export shape: show what would actually change instead
        // of a generic "this cannot be undone" wall. A spvs-check CLI
        // report keeps the simpler confirm -- it only ever fills in or
        // refreshes controls the CLI itself checked, a narrower blast
        // radius that doesn't need a per-control preview.
        if (parsed && parsed.audits && typeof parsed.audits === "object") {
          showImportDiff(buildImportDiff(parsed.audits), function () { finishImport(parsed); });
          return;
        }

        if (!window.confirm("Importing merges over your current audit data for any control the file covers.\n\n" +
                            "This cannot be undone. Export a backup first if you need one.\n\nContinue?")) {
          return;
        }
        finishImport(parsed);
      };
      reader.readAsText(file);
    });
  }

  // ---------- keyboard ----------

  function focusRow(reqId) {
    state.focusedReqId = reqId;
    document.querySelectorAll("#controls-tbody tr.focused").forEach(function (r) { r.classList.remove("focused"); });
    if (!reqId) return;
    var tr = document.querySelector('#controls-tbody tr[data-req-id="' + CSS.escape(reqId) + '"]');
    if (!tr) return;
    tr.classList.add("focused");
    tr.focus();
    tr.scrollIntoView({ block: "nearest" });
  }

  function moveFocus(delta) {
    if (!displayedRows.length) return;
    var index = displayedRows.findIndex(function (row) { return row.control.reqId === state.focusedReqId; });
    var next = index === -1 ? 0 : Math.max(0, Math.min(displayedRows.length - 1, index + delta));
    focusRow(displayedRows[next].control.reqId);
  }

  function toggleShortcuts(show) {
    document.getElementById("shortcuts-dialog").hidden = !show;
    document.getElementById("shortcuts-backdrop").classList.toggle("open", show);
    if (show) document.getElementById("shortcuts-close").focus();
  }

  function isTypingTarget(target) {
    return target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA" || target.tagName === "SELECT");
  }

  function wireKeyboard() {
    document.getElementById("shortcuts-btn").addEventListener("click", function () { toggleShortcuts(true); });
    document.getElementById("shortcuts-close").addEventListener("click", function () { toggleShortcuts(false); });
    document.getElementById("shortcuts-backdrop").addEventListener("click", function () { toggleShortcuts(false); });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        if (!document.getElementById("shortcuts-dialog").hidden) { toggleShortcuts(false); return; }
        if (!document.getElementById("import-diff-dialog").hidden) { closeImportDiff(); return; }
        if (openPopoverGroup) { closePopover(); return; }
        if (state.openReqId) closeDetail();
        return;
      }

      // Shortcuts must never fire while someone is typing a note.
      if (isTypingTarget(e.target) || e.ctrlKey || e.metaKey || e.altKey) return;

      if (e.key === "/") {
        e.preventDefault();
        document.getElementById("search-input").focus();
        return;
      }
      if (e.key === "?") {
        e.preventDefault();
        toggleShortcuts(true);
        return;
      }
      if (state.view !== "controls" || state.openReqId) return;

      if (e.key === "j") { e.preventDefault(); moveFocus(1); return; }
      if (e.key === "k") { e.preventDefault(); moveFocus(-1); return; }
      if (e.key === "Enter" && state.focusedReqId) { e.preventDefault(); openDetail(state.focusedReqId); return; }

      var statusIndex = ["1", "2", "3", "4"].indexOf(e.key);
      if (statusIndex !== -1 && state.focusedReqId) {
        e.preventDefault();
        var keep = state.focusedReqId;
        applyStatus(keep, STATUS_LIST[statusIndex].key);
        render();
        focusRow(keep);
      }
    });
  }

  // ---------- init ----------

  function openControl(reqId) {
    if (!reqId) return;
    var control = CONTROLS.find(function (c) { return c.reqId === reqId; });
    if (!control) return;
    // A deep link to a control under a collapsed stage must expand that
    // stage first, or the row it's trying to focus was never put in the DOM.
    if (groupingEnabled && collapsedStages.has(control.stage)) {
      collapsedStages.delete(control.stage);
      render();
    }
    focusRow(reqId);
    openDetail(reqId);
  }

  function init() {
    // Read the hash before anything renders: render() calls
    // writeStateToUrl(), which rewrites the URL from `state` and would
    // erase the incoming #V3.7.1 before it could be acted on.
    var initialReqId = "";
    try {
      initialReqId = decodeURIComponent(window.location.hash.replace(/^#/, ""));
    } catch (e) {
      // Malformed percent-encoding in the hash: start with no control open.
    }
    readStateFromUrl();
    wireTheme();
    wireDensity();
    wireGrouping();
    wireSearch();
    wireSort();
    wireColumnFilters();
    wireClearFilters();
    wireSavedViews();
    wireExportMenu();
    wireImport();
    wireImportDiff();
    wireCommandPalette();
    wireBulkEdit();
    wireDetailForm();
    wireTabs();
    wireKeyboard();
    wireOnboarding();
    renderHeroStats();

    // Following a #V3.7.1 link while already on the page is a fragment
    // navigation, not a reload, so init() never runs again. Without this
    // such a link silently does nothing. writeStateToUrl() uses
    // replaceState, which does not fire hashchange, so there is no loop.
    window.addEventListener("hashchange", function () {
      var hashReqId;
      try {
        hashReqId = decodeURIComponent(window.location.hash.replace(/^#/, ""));
      } catch (e) {
        return;
      }
      openControl(hashReqId);
    });

    // Reflect any filter/search state that came in through the URL.
    document.getElementById("search-input").value = state.search;
    render();
    openControl(initialReqId);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
