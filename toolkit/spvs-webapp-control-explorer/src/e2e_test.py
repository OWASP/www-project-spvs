"""End-to-end checks for spvs-webapp-control-explorer in real headless Chromium.

Run from the tool root:

    pip install -r requirements-dev.txt && playwright install chromium
    python3 src/e2e_test.py

Driven against the `file://` URL the tool is actually opened from, rather
than a local server, so the Content-Security-Policy, localStorage under an
opaque origin, and the relative `src/` asset paths are all exercised the
way a user would hit them. Exits non-zero on any failure.

There is no test framework here on purpose: the tool itself has no build
step and no dependencies, and a single stdlib script keeps it that way.
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
URL = (ROOT / "spvs-control-explorer.html").as_uri()

failures = []
console_errors = []


def check(name, condition, detail=""):
    if condition:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name} {detail}")
        failures.append(name)


with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))
    # One handler for every window.confirm()/window.prompt() the tool opens,
    # registered once: a second page.on("dialog", ...) listener would also
    # fire for every later dialog (Playwright doesn't scope these to a
    # section of the script), racing whichever listener happens to resolve
    # the dialog first.
    next_prompt_text = {"value": None}
    page.on("dialog", lambda d: d.accept(next_prompt_text["value"]) if d.type == "prompt" else d.accept())
    page.goto(URL)
    page.wait_for_selector("#controls-tbody tr")

    print("\n== rendering ==")
    rows = page.locator("#controls-tbody tr[data-req-id]").count()
    check("291 rows render", rows == 291, f"got {rows}")
    check("results count text", "291 of 291" in page.inner_text("#results-count"))
    check("hero stats populated", page.locator(".hero-stat").count() == 5)

    print("\n== onboarding card ==")
    check("onboarding card shown on a first visit",
          not page.locator("#onboarding-card").is_hidden())
    page.click("#onboarding-level1")
    page.wait_for_timeout(150)
    check("onboarding card dismisses itself",
          page.locator("#onboarding-card").is_hidden())
    check("its button applied the Level 1 preset",
          "level=1" in page.url, page.url)
    onboarded = page.evaluate("() => localStorage.getItem('spvs_onboarded_v1')")
    check("dismissal is persisted", onboarded is not None, onboarded)
    page.click("#clear-filters-btn")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    check("card stays dismissed after reload",
          page.locator("#onboarding-card").is_hidden())

    print("\n== ambient header progress ==")
    label = page.inner_text("#header-progress-label")
    check("header progress label is a percentage", "% implemented" in label, label)
    segments = page.locator(".progress-strip-segment").count()
    check("header progress strip has at least one segment", segments >= 1, f"got {segments}")

    print("\n== risk flag (Level 1 + Not Started) ==")
    sample = page.evaluate("""() => {
        const level1 = window.SPVS_CONTROLS.find(c => c.level === 1);
        const other = window.SPVS_CONTROLS.find(c => c.level !== 1);
        return {level1: level1.reqId, other: other.reqId};
    }""")
    flagged = page.locator(f'tr[data-req-id="{sample["level1"]}"] .risk-flag').count()
    check("a fresh Level 1 control is flagged", flagged == 1, f"got {flagged}")
    not_flagged = page.locator(f'tr[data-req-id="{sample["other"]}"] .risk-flag').count()
    check("a non-Level-1 control is not flagged", not_flagged == 0, f"got {not_flagged}")
    page.locator(f'tr[data-req-id="{sample["level1"]}"] select.status-select').select_option("implemented")
    page.wait_for_timeout(150)
    flagged_after = page.locator(f'tr[data-req-id="{sample["level1"]}"] .risk-flag').count()
    check("flag clears once that control is no longer Not Started",
          flagged_after == 0, f"got {flagged_after}")

    print("\n== live filter counts ==")
    level_label = page.evaluate("""() => {
        const l = [...document.querySelectorAll('#filter-level label')]
            .find(x => x.textContent.indexOf('Level 1 ') === 0);
        return l ? l.textContent : null;
    }""")
    check("Level 1 checkbox shows a count matching the dataset",
          level_label == "Level 1 (85)", level_label)

    print("\n== responsive narrow layout ==")
    page.set_viewport_size({"width": 375, "height": 800})
    page.wait_for_timeout(100)
    desc_display = page.evaluate(
        "() => getComputedStyle(document.querySelector('#controls-table thead th:nth-child(5)')).display")
    check("Description column hides on a narrow viewport", desc_display == "none", desc_display)
    reqid_display = page.evaluate(
        "() => getComputedStyle(document.querySelector('#controls-table thead th:nth-child(1)')).display")
    check("Req ID column stays visible on a narrow viewport", reqid_display != "none", reqid_display)
    page.set_viewport_size({"width": 1280, "height": 800})

    print("\n== collapsible stage groups ==")
    group_rows = page.locator(".stage-group-row").count()
    check("one group header per stage present in the data", group_rows == 5, f"got {group_rows}")
    plan_header = page.locator('.stage-group-row[data-stage="Plan"]')
    check("group header starts expanded", plan_header.get_attribute("aria-expanded") == "true")
    first_data_row_before = page.locator("#controls-tbody tr[data-req-id]").first.get_attribute("data-req-id")
    plan_header.click()
    page.wait_for_timeout(150)
    check("group header collapses on click",
          plan_header.get_attribute("aria-expanded") == "false")
    plan_rows_hidden = page.evaluate("""() => {
        const header = document.querySelector('.stage-group-row[data-stage="Plan"]');
        let n = header.nextElementSibling, count = 0;
        while (n && !n.classList.contains('stage-group-row')) { count++; n = n.nextElementSibling; }
        return count;
    }""")
    check("collapsed group's rows are removed from the DOM", plan_rows_hidden == 0, plan_rows_hidden)
    bulk_count_while_collapsed = page.inner_text("#results-count")
    check("filtered count is unaffected by collapsing a group",
          "291 of 291" in bulk_count_while_collapsed, bulk_count_while_collapsed)

    page.keyboard.press("j")
    page.wait_for_timeout(100)
    focused_after_collapse = page.evaluate("() => document.activeElement.getAttribute('data-req-id')")
    check("j skips rows hidden under a collapsed group",
          focused_after_collapse != first_data_row_before, focused_after_collapse)

    # A deep link into the collapsed Plan stage must expand it again.
    collapsed_control = page.evaluate(
        "() => window.SPVS_CONTROLS.find(c => c.stage === 'Plan').reqId")
    page.goto(URL + "#" + collapsed_control)
    page.wait_for_timeout(300)
    check("deep link into a collapsed group re-expands it",
          page.get_attribute('.stage-group-row[data-stage="Plan"]', "aria-expanded") == "true")
    check("deep link still opens the right control",
          page.inner_text("#detail-req-id").strip() == collapsed_control)
    page.keyboard.press("Escape")

    page.click("#grouping-toggle")
    page.wait_for_timeout(150)
    check("grouping toggle removes the stage header rows",
          page.locator(".stage-group-row").count() == 0)
    check("ungrouped view still shows all 291 controls",
          page.locator("#controls-tbody tr[data-req-id]").count() == 291)
    page.click("#grouping-toggle")
    page.wait_for_timeout(150)
    check("grouping toggle restores the stage header rows",
          page.locator(".stage-group-row").count() == 5)

    print("\n== CSP: dynamic styling still works without 'unsafe-inline' ==")
    page.click('.view-tab[data-view="dashboard"]')
    page.wait_for_selector("#metric-overall .stat-big")
    width = page.eval_on_selector(
        "#metric-stage .bar-fill", "el => el.style.width")
    check("bar width set via CSSOM", width not in (None, ""), f"got {width!r}")
    seg = page.locator(".stacked-bar-segment").count()
    check("stacked bar segments rendered", seg >= 1, f"got {seg}")
    check("overall metric is numeric, not NaN",
          "NaN" not in page.inner_text("#metric-overall"))

    print("\n== progress trend ==")
    check("a single day's snapshot shows the 'needs more days' hint, not a 1-bar chart",
          "isn't one yet" in page.inner_text("#metric-trend"))
    raw_history = page.evaluate("() => localStorage.getItem('spvs_history_v1')")
    history = json.loads(raw_history)
    check("one history entry recorded for today", len(history) == 1, raw_history)
    live_counts = page.evaluate("""() => {
        const a = JSON.parse(localStorage.getItem('spvs_audit_v1'));
        const counts = {not_started: 0, in_progress: 0, implemented: 0, not_applicable: 0};
        window.SPVS_CONTROLS.forEach(c => {
            const status = (a[c.reqId] && a[c.reqId].status) || 'not_started';
            counts[status]++;
        });
        return counts;
    }""")
    check("recorded snapshot matches the live status counts",
          history[0]["counts"] == live_counts, (history[0]["counts"], live_counts))

    # A second, earlier, hand-crafted day exercises both the sparkline
    # render path and loadHistory()'s own validation -- a malformed third
    # entry must be dropped rather than corrupting the chart.
    page.evaluate("""() => {
        const h = JSON.parse(localStorage.getItem('spvs_history_v1'));
        h.unshift({date: '2026-01-01', counts: {not_started: 291, in_progress: 0, implemented: 0, not_applicable: 0}, pctImplemented: 0});
        h.push({date: 'not-a-date', counts: {}, pctImplemented: 'oops'});
        localStorage.setItem('spvs_history_v1', JSON.stringify(h));
    }""")
    page.click('.view-tab[data-view="controls"]')
    page.click('.view-tab[data-view="dashboard"]')
    page.wait_for_timeout(200)
    bars = page.locator("#metric-trend .sparkline-bar").count()
    check("malformed history entry is dropped, valid ones render", bars == 2, f"got {bars}")
    check("trend metric stays numeric despite the malformed entry",
          "NaN" not in page.inner_text("#metric-trend"))
    page.click('.view-tab[data-view="controls"]')

    print("\n== inline status + persistence ==")
    first_select = page.locator("#controls-tbody tr[data-req-id]").first.locator("select.status-select")
    first_select.select_option("implemented")
    page.wait_for_timeout(120)
    cls = page.locator("#controls-tbody tr[data-req-id]").first.locator("select.status-select").get_attribute("class")
    check("status select reflects new value", "implemented" in cls, cls)
    stored = page.evaluate("() => localStorage.getItem('spvs_audit_v1')")
    check("written to localStorage", stored and "implemented" in stored)

    print("\n== bulk edit ==")
    page.fill("#search-input", "branch protection")
    page.wait_for_timeout(250)
    shown = page.locator("#controls-tbody tr[data-req-id]").count()
    check("search narrows the table", 0 < shown < 291, f"got {shown}")
    page.select_option("#bulk-status", "in_progress")
    check("apply button names the count",
          str(shown) in page.inner_text("#bulk-apply"), page.inner_text("#bulk-apply"))
    before_bulk = page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")
    page.click("#bulk-apply")
    page.wait_for_timeout(200)
    applied = page.locator("#controls-tbody select.status-select.in_progress").count()
    check("bulk apply hit every shown row (no confirm dialog blocking it)", applied == shown, f"{applied} of {shown}")
    check("bulk apply shows an undo toast",
          "Undo" in page.inner_text("#toast-container"), page.inner_text("#toast-container"))
    page.click(".toast-action")
    page.wait_for_timeout(150)
    after_undo = page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")
    check("undo restores every row's previous record",
          after_undo == before_bulk, "records differ after undo")
    check("toast clears itself after undo",
          page.locator("#toast-container").is_hidden())

    # Re-apply for real, since later sections assume these rows went
    # in_progress; also covers a single status change's plain toast
    # (no action button, since there's nothing to undo to show).
    single_first = page.locator("#controls-tbody tr[data-req-id]").first
    single_id = single_first.get_attribute("data-req-id")
    single_first.locator("select.status-select").select_option("in_progress")
    page.wait_for_timeout(150)
    toast_text = page.inner_text("#toast-container")
    check("single status change shows a plain toast naming the control",
          single_id in toast_text and "Undo" not in toast_text, toast_text)
    page.select_option("#bulk-status", "in_progress")
    page.click("#bulk-apply")
    page.wait_for_timeout(200)
    applied = page.locator("#controls-tbody select.status-select.in_progress").count()
    check("bulk apply hit every shown row", applied == shown, f"{applied} of {shown}")

    page.fill("#search-input", "")
    page.wait_for_timeout(250)

    print("\n== deep links ==")
    page.click("#clear-filters-btn")
    page.click("#preset-level1")
    page.wait_for_timeout(150)
    url = page.url
    check("filter state in querystring", "level=1" in url, url)
    level_rows = page.locator("#controls-tbody tr[data-req-id]").count()
    check("Level 1 preset shows 85", level_rows == 85, f"got {level_rows}")

    print("\n== saved views ==")
    next_prompt_text["value"] = "My Level 1 queue"
    page.click("#save-view-btn")
    page.wait_for_timeout(150)
    saved_label = page.inner_text("#saved-views-list")
    check("saved view appears in the sidebar", "My Level 1 queue" in saved_label, saved_label)
    page.click("#clear-filters-btn")
    page.wait_for_timeout(150)
    check("clearing filters drops back to all 291",
          page.locator("#controls-tbody tr[data-req-id]").count() == 291)
    page.click(".saved-view-apply")
    page.wait_for_timeout(150)
    check("applying the saved view restores the filter",
          page.locator("#controls-tbody tr[data-req-id]").count() == 85)
    check("applying the saved view restores the URL filter state",
          "level=1" in page.url, page.url)
    page.click(".saved-view-delete")
    page.wait_for_timeout(150)
    check("deleting the saved view removes it from the sidebar",
          "My Level 1 queue" not in page.inner_text("#saved-views-list"))
    page.click("#clear-filters-btn")
    page.wait_for_timeout(150)

    # A hand-edited/malformed saved view must not crash applyState() or
    # leave stray filters behind -- same validate-don't-trust discipline as
    # every other localStorage-backed value.
    page.evaluate("""() => {
        localStorage.setItem('spvs_views_v1', JSON.stringify([
            {name: 'ok view', state: {filters: {level: ['1']}, search: 'abc', sort: {key: 'reqId', dir: 'asc'}}},
            {name: '', state: {}},
            'not-an-object',
            {name: 'bad filters', state: {filters: {level: 'not-an-array'}}}
        ]));
    }""")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    view_names = page.evaluate("""() => [...document.querySelectorAll('.saved-view-apply')].map(b => b.textContent)""")
    check("only well-formed saved views are kept",
          view_names == ["ok view", "bad filters"], view_names)
    page.evaluate("""() => {
        [...document.querySelectorAll('.saved-view-apply')].find(b => b.textContent === 'bad filters').click();
    }""")
    page.wait_for_timeout(150)
    check("a saved view with a non-array filter value applies no filter for that group, not a crash",
          page.locator("#controls-tbody tr[data-req-id]").count() == 291)
    page.click("#clear-filters-btn")
    page.wait_for_timeout(150)

    page.goto(URL + "#V3.7.17")
    page.wait_for_timeout(300)
    check("hash opens the drawer",
          "open" in (page.get_attribute("#detail-drawer", "class") or ""))
    check("drawer shows the right control",
          page.inner_text("#detail-req-id").strip() == "V3.7.17",
          page.inner_text("#detail-req-id"))

    print("\n== accessibility ==")
    check("drawer took focus",
          page.evaluate("() => document.activeElement.id") == "detail-status",
          page.evaluate("() => document.activeElement.id"))
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)
    check("escape closes drawer",
          "open" not in (page.get_attribute("#detail-drawer", "class") or ""))
    check("aria-sort set on sorted column",
          page.get_attribute('th[data-sort-key="reqId"]', "aria-sort") == "ascending")
    check("results count is a live region",
          page.get_attribute("#results-count", "aria-live") == "polite")

    print("\n== command palette ==")
    page.goto(URL)
    page.wait_for_selector("#controls-tbody tr")
    page.keyboard.press("Control+k")
    page.wait_for_timeout(150)
    check("Ctrl+K opens the palette", not page.locator("#command-palette").is_hidden())
    check("palette input took focus",
          page.evaluate("() => document.activeElement.id") == "command-palette-input")
    check("empty query shows the fixed command list, not 291 controls",
          page.locator(".command-palette-item").count() == 9,
          page.locator(".command-palette-item").count())

    page.keyboard.type("V3.7.17")
    page.wait_for_timeout(150)
    item_text = page.inner_text("#command-palette-results")
    check("typing a req ID narrows to that control", "V3.7.17" in item_text, item_text[:120])
    page.keyboard.press("Enter")
    page.wait_for_timeout(250)
    check("selecting a control result closes the palette",
          page.locator("#command-palette").is_hidden())
    check("selecting a control result opens its detail drawer",
          "open" in (page.get_attribute("#detail-drawer", "class") or ""))
    check("the right control opened",
          page.inner_text("#detail-req-id").strip() == "V3.7.17")
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)

    page.keyboard.press("Control+k")
    page.wait_for_timeout(150)
    page.keyboard.type("density")
    page.wait_for_timeout(150)
    before_density = page.evaluate("() => document.documentElement.getAttribute('data-density')")
    page.keyboard.press("Enter")
    page.wait_for_timeout(150)
    after_density = page.evaluate("() => document.documentElement.getAttribute('data-density')")
    check("a matched command actually runs", after_density != before_density, (before_density, after_density))
    check("running a command closes the palette",
          page.locator("#command-palette").is_hidden())
    page.click("#density-toggle")  # density toggle itself is a plain flip, restores the prior state
    page.wait_for_timeout(100)

    page.goto(URL + "#V3.7.17")
    page.wait_for_timeout(300)
    check("drawer is open ahead of the next check",
          "open" in (page.get_attribute("#detail-drawer", "class") or ""))
    page.keyboard.press("Control+k")
    page.wait_for_timeout(150)
    check("palette does not stack on an already-open drawer",
          page.locator("#command-palette").is_hidden())
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    page.goto(URL)
    page.wait_for_selector("#controls-tbody tr")

    print("\n== keyboard navigation ==")
    page.goto(URL)
    page.wait_for_selector("#controls-tbody tr")
    page.keyboard.press("j")
    page.wait_for_timeout(100)
    focused = page.evaluate("() => document.activeElement.getAttribute('data-req-id')")
    check("j focuses a row", focused is not None, f"got {focused}")
    page.keyboard.press("j")
    page.wait_for_timeout(100)
    second = page.evaluate("() => document.activeElement.getAttribute('data-req-id')")
    check("j moves down", second != focused, f"{focused} -> {second}")
    page.keyboard.press("k")
    page.wait_for_timeout(100)
    check("k moves back up",
          page.evaluate("() => document.activeElement.getAttribute('data-req-id')") == focused)
    page.keyboard.press("3")
    page.wait_for_timeout(150)
    check("number key sets status",
          page.evaluate(
              "(id) => JSON.parse(localStorage.getItem('spvs_audit_v1'))[id].status",
              focused) == "implemented")
    page.keyboard.press("Enter")
    page.wait_for_timeout(250)
    check("enter opens the focused control",
          "open" in (page.get_attribute("#detail-drawer", "class") or ""))
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)
    page.keyboard.press("/")
    page.wait_for_timeout(100)
    check("slash focuses search",
          page.evaluate("() => document.activeElement.id") == "search-input")
    page.keyboard.press("Escape")
    page.evaluate("() => document.activeElement.blur()")
    page.keyboard.press("?")
    page.wait_for_timeout(150)
    check("question mark opens shortcuts",
          not page.locator("#shortcuts-dialog").is_hidden())
    page.keyboard.press("Escape")

    print("\n== density ==")
    page.click("#density-toggle")
    page.wait_for_timeout(100)
    check("density attribute toggles",
          page.evaluate("() => document.documentElement.getAttribute('data-density')") == "compact")
    h_compact = page.locator("#controls-tbody tr[data-req-id]").first.bounding_box()["height"]
    page.click("#density-toggle")
    page.wait_for_timeout(100)
    h_comfort = page.locator("#controls-tbody tr[data-req-id]").first.bounding_box()["height"]
    check("compact rows are shorter", h_compact < h_comfort, f"{h_compact} vs {h_comfort}")

    print("\n== import validation ==")
    page.evaluate("() => localStorage.clear()")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")

    # Hostile/malformed import: unknown status, wrong types.
    bad = {
        "schema_version": "1.0",
        "audits": {
            "V1.1.1": {"status": "<img src=x onerror=alert(1)>", "user_tags": "not-an-array",
                       "notes": 42, "last_reviewed": "garbage"},
            "V1.1.2": {"status": "needs_review"},
        },
    }
    bad_path = pathlib.Path("/tmp/bad-import.json")
    bad_path.write_text(json.dumps(bad))
    page.set_input_files("#import-file", str(bad_path))
    page.wait_for_timeout(400)
    stored = page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")
    check("unknown status rejected to default",
          stored["V1.1.1"]["status"] == "not_started", stored["V1.1.1"]["status"])
    check("non-array tags coerced", stored["V1.1.1"]["userTags"] == [])
    check("non-string notes rejected", stored["V1.1.1"]["notes"] == "")
    check("unparseable date rejected", stored["V1.1.1"]["lastReviewed"] is None)
    page.click('.view-tab[data-view="dashboard"]')
    page.wait_for_timeout(200)
    check("dashboard stays numeric after hostile import",
          "NaN" not in page.inner_text("#dashboard-view"))
    page.click('.view-tab[data-view="controls"]')

    print("\n== prototype pollution guard ==")
    # A reqId key of "__proto__" in an import used to reassign the in-memory
    # audit store's own prototype, via the inherited
    # Object.prototype.__proto__ setter that fires on `clean[reqId] = ...`
    # for a plain `{}` (confirmed with a standalone Node repro: the key
    # vanishes from Object.keys/JSON.stringify entirely instead of being
    # stored, because the assignment was consumed as a prototype swap
    # rather than a data write). It must now land as an ordinary, inert
    # entry -- unrecognized by every reqId lookup, same as any other
    # leftover key that doesn't match a real control -- instead of
    # disappearing silently.
    page.evaluate("() => localStorage.clear()")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    proto_pollution = {
        "schema_version": "1.0",
        "audits": {
            "__proto__": {"status": "implemented", "notes": "untrusted import key"},
            "V1.1.2": {"status": "implemented"},
        },
    }
    proto_path = pathlib.Path("/tmp/proto-pollution-import.json")
    proto_path.write_text(json.dumps(proto_pollution))
    page.set_input_files("#import-file", str(proto_path))
    page.wait_for_timeout(400)
    # Read the raw stored string rather than letting Playwright's own
    # evaluate() marshal a JS object back to Python: that marshalling has
    # the same "__proto__" footgun this fix closes, and silently drops the
    # key itself, which would make this check pass either way.
    raw_stored = page.evaluate("() => localStorage.getItem('spvs_audit_v1')")
    stored = json.loads(raw_stored)
    check("__proto__ import key is kept as ordinary stored data, not silently consumed",
          "__proto__" in stored, raw_stored)
    check("the legitimate control in the same import still applied",
          stored["V1.1.2"]["status"] == "implemented", stored.get("V1.1.2"))
    page.click('.view-tab[data-view="dashboard"]')
    page.wait_for_timeout(200)
    check("dashboard stays numeric after a __proto__ import key",
          "NaN" not in page.inner_text("#dashboard-view"))
    page.click('.view-tab[data-view="controls"]')

    print("\n== status value prototype guard ==")
    # STATUS_LABELS/STATUS_ORDER_INDEX/VALID_STATUSES used to be plain {},
    # so a status *value* (not a key, the __proto__-as-key case above) of
    # "constructor", "toString" or "__proto__" read as truthy through the
    # inherited Object.prototype member of the same name. normalizeAuditRecord()
    # accepted each as a valid status, and computeStatusCounts() then
    # incremented a same-named property on its own plain counts object
    # instead of a real bucket -- the three controls vanished from every
    # dashboard total (291 controls, but Not Started only counted 288) while
    # still showing some status in the table. They must now be rejected and
    # fall back to the safe not_started default, same as any other
    # unrecognized status string.
    page.evaluate("() => localStorage.clear()")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    status_pollution = {
        "schema_version": "1.0",
        "audits": {
            "V1.1.1": {"status": "constructor"},
            "V1.1.2": {"status": "toString"},
            "V1.1.3": {"status": "__proto__"},
            "V1.1.4": {"status": "implemented"},
        },
    }
    status_path = pathlib.Path("/tmp/status-pollution-import.json")
    status_path.write_text(json.dumps(status_pollution))
    page.set_input_files("#import-file", str(status_path))
    page.wait_for_timeout(400)
    raw_stored = page.evaluate("() => localStorage.getItem('spvs_audit_v1')")
    stored = json.loads(raw_stored)
    for hostile_reqid in ("V1.1.1", "V1.1.2", "V1.1.3"):
        check("hostile status value \"%s\" falls back to not_started" % stored[hostile_reqid]["status"],
              stored[hostile_reqid]["status"] == "not_started", stored[hostile_reqid])
    check("the legitimate control in the same import still applied",
          stored["V1.1.4"]["status"] == "implemented", stored.get("V1.1.4"))
    page.click('.view-tab[data-view="dashboard"]')
    page.wait_for_timeout(200)
    dashboard_text = page.inner_text("#dashboard-view")
    check("dashboard stays numeric after hostile status values", "NaN" not in dashboard_text)
    check("no control vanishes from the dashboard total",
          "Not Started: 288" not in dashboard_text, dashboard_text)
    page.click('.view-tab[data-view="controls"]')

    print("\n== import diff preview ==")
    # hasExistingWork() must be true for the diff dialog to show at all --
    # start from a clean slate so V1.1.2's "unchanged" expectation below
    # isn't disturbed by whatever an earlier section left in storage.
    page.evaluate("""() => {
        localStorage.setItem('spvs_audit_v1', JSON.stringify({
            'V1.1.1': {status: 'in_progress', notes: '', owner: '', evidenceLink: '', userTags: [], lastReviewed: null}
        }));
    }""")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    diff_import = {
        "schema_version": "1.0",
        "audits": {
            "V1.1.1": {"status": "implemented"},   # improves
            "V1.1.2": {"status": "not_started"},   # unchanged (already default)
        },
    }
    diff_path = pathlib.Path("/tmp/diff-import.json")
    diff_path.write_text(json.dumps(diff_import))
    page.set_input_files("#import-file", str(diff_path))
    page.wait_for_timeout(300)
    check("diff dialog opens instead of applying immediately",
          not page.locator("#import-diff-dialog").is_hidden())
    diff_text = page.inner_text("#import-diff-list")
    check("diff lists the one control that actually changes status",
          "V1.1.1" in diff_text and "V1.1.2" not in diff_text, diff_text)
    stored_before_confirm = page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")
    check("nothing is applied until the dialog is confirmed",
          stored_before_confirm["V1.1.1"]["status"] == "in_progress", stored_before_confirm["V1.1.1"])
    page.click("#import-diff-cancel")
    page.wait_for_timeout(150)
    check("cancel closes the dialog without applying anything",
          page.locator("#import-diff-dialog").is_hidden() and
          page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")["V1.1.1"]["status"] == "in_progress")

    page.set_input_files("#import-file", str(diff_path))
    page.wait_for_timeout(300)
    page.click("#import-diff-confirm")
    page.wait_for_timeout(300)
    check("confirming the diff applies the import",
          page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")["V1.1.1"]["status"] == "implemented")

    print("\n== CLI report import ==")
    page.evaluate("() => localStorage.clear()")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    cli_report = {
        "schema_version": "1.0",
        "tool": {"name": "spvs-cli-level1-checker", "source": "cli"},
        "summary": {"pass": 1, "fail": 1},
        "results": [
            {"req_id": "V3.7.17", "status": "pass", "evidence": "Branch protection OK.",
             "checked_at": "2026-12-01T10:00:00+00:00"},
            {"req_id": "V3.7.4", "status": "fail", "evidence": "Dependabot disabled."},
            {"req_id": "V1.8.1", "status": "needs_review", "evidence": "3 admins."},
            {"req_id": "V1.3.6", "status": "skipped", "evidence": "No --org supplied."},
        ],
        "not_automatable": [],
    }
    cli_path = pathlib.Path("/tmp/cli-report.json")
    cli_path.write_text(json.dumps(cli_report))
    page.set_input_files("#import-file", str(cli_path))
    page.wait_for_timeout(400)
    stored = page.evaluate("() => JSON.parse(localStorage.getItem('spvs_audit_v1'))")
    check("pass -> implemented", stored["V3.7.17"]["status"] == "implemented")
    check("fail -> not_started", stored["V3.7.4"]["status"] == "not_started")
    check("needs_review -> in_progress", stored["V1.8.1"]["status"] == "in_progress")
    # skipped means the CLI couldn't check the control (no --org, an
    # unsupported pipeline, etc.), not that it's out of scope -- it must
    # land as Not Started, not Not Applicable, or an auditor would read it
    # as "doesn't apply here" rather than "nobody has looked yet."
    check("skipped -> not_started", stored["V1.3.6"]["status"] == "not_started")
    check("evidence carried into notes",
          "[spvs-check] Branch protection OK." == stored["V3.7.17"]["notes"],
          stored["V3.7.17"]["notes"])
    check("checked_at carried as review date",
          stored["V3.7.17"]["lastReviewed"] == "2026-12-01T10:00:00+00:00")

    print("\n== evidence link scheme allowlist ==")
    page.evaluate("""() => {
        const a = JSON.parse(localStorage.getItem('spvs_audit_v1'));
        a['V1.1.1'] = {status:'not_started', notes:'', owner:'',
                       evidenceLink:'javascript:alert(1)', userTags:[], lastReviewed:null};
        a['V1.1.2'] = {status:'not_started', notes:'', owner:'',
                       evidenceLink:'https://example.com/doc', userTags:[], lastReviewed:null};
        localStorage.setItem('spvs_audit_v1', JSON.stringify(a));
    }""")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    page.goto(URL + "#V1.1.1")
    page.wait_for_timeout(300)
    check("javascript: URL is not linked",
          page.locator("#detail-evidence-link").is_hidden(),
          page.get_attribute("#detail-evidence-link", "href"))
    page.goto(URL + "#V1.1.2")
    page.wait_for_timeout(300)
    href = page.get_attribute("#detail-evidence-link", "href")
    check("https URL is linked", href == "https://example.com/doc", str(href))
    check("external link has rel=noopener",
          "noopener" in (page.get_attribute("#detail-evidence-link", "rel") or ""))

    print("\n== notes auto-linkify ==")
    page.evaluate("""() => {
        const a = JSON.parse(localStorage.getItem('spvs_audit_v1'));
        a['V1.1.3'] = {status:'not_started', notes:'Confirmed with vendor, see https://vendor.example.com/soc2 for the report.',
                       owner:'', evidenceLink:'', userTags:[], lastReviewed:null};
        a['V1.1.4'] = {status:'not_started', notes:'javascript:alert(1) is not an http(s) link',
                       owner:'', evidenceLink:'', userTags:[], lastReviewed:null};
        a['V1.1.5'] = {status:'not_started', notes:'No links in this note at all.',
                       owner:'', evidenceLink:'', userTags:[], lastReviewed:null};
        localStorage.setItem('spvs_audit_v1', JSON.stringify(a));
    }""")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    page.goto(URL + "#V1.1.3")
    page.wait_for_timeout(300)
    check("preview shows for a note containing a bare URL",
          not page.locator("#detail-notes-preview").is_hidden())
    preview_href = page.get_attribute("#detail-notes-preview a", "href")
    check("the URL substring becomes a real http(s) link",
          preview_href == "https://vendor.example.com/soc2", preview_href)
    check("surrounding note text is preserved around the link",
          "Confirmed with vendor" in page.inner_text("#detail-notes-preview") and
          "for the report" in page.inner_text("#detail-notes-preview"))
    check("linkified anchor carries rel=noopener",
          "noopener" in (page.get_attribute("#detail-notes-preview a", "rel") or ""))

    page.goto(URL + "#V1.1.4")
    page.wait_for_timeout(300)
    check("a javascript: scheme is not linkified (no http(s) match at all)",
          page.locator("#detail-notes-preview").is_hidden())

    page.goto(URL + "#V1.1.5")
    page.wait_for_timeout(300)
    check("a note with no URL shows no preview",
          page.locator("#detail-notes-preview").is_hidden())

    # Typing a URL live should linkify without a reload.
    page.fill("#detail-notes", "see https://example.org/evidence now")
    page.wait_for_timeout(150)
    check("typing a URL linkifies live",
          not page.locator("#detail-notes-preview").is_hidden())
    live_href = page.get_attribute("#detail-notes-preview a", "href")
    check("live-typed URL is the one linked", live_href == "https://example.org/evidence", live_href)
    page.keyboard.press("Escape")
    page.wait_for_timeout(150)

    print("\n== compliance crosswalks ==")
    page.goto(URL)
    page.wait_for_selector("#controls-tbody tr")
    counts = page.evaluate("""() => {
        const c = window.SPVS_CONTROLS;
        return {
            total: c.length,
            nist: c.filter(x => (x.nist80053 || []).length).length,
            ssdf: c.filter(x => (x.nistSsdf || []).length).length,
            cicd: c.filter(x => (x.owaspCicdTop10 || []).length).length,
        };
    }""")
    check("every control carries the mapping keys", counts["total"] == 291)
    check("NIST 800-53 mapped on all 291", counts["nist"] == 291, str(counts))
    check("NIST SSDF mapped on 220", counts["ssdf"] == 220, str(counts))
    check("OWASP CI/CD Top 10 mapped on 210", counts["cicd"] == 210, str(counts))

    # Filtering by a framework ID is the point of carrying them.
    page.evaluate("""() => {
        document.querySelectorAll('#filter-owaspcicd input[type=checkbox]').forEach(b => {
            if (b.id.endsWith('CICD_SEC_6') && !b.checked) { b.checked = true; b.dispatchEvent(new Event('change')); }
        });
    }""")
    page.wait_for_timeout(250)
    filtered = page.locator("#controls-tbody tr[data-req-id]").count()
    expected = page.evaluate(
        "() => window.SPVS_CONTROLS.filter(c => (c.owaspCicdTop10||[]).includes('CICD-SEC-6')).length")
    check("filtering by CICD-SEC-6 narrows the table", 0 < filtered < 291, f"got {filtered}")
    check("filter count matches the dataset", filtered == expected, f"{filtered} vs {expected}")
    page.click("#clear-filters-btn")
    page.wait_for_timeout(200)

    # Searching a framework ID should find the controls that map to it.
    page.fill("#search-input", "SA-15")
    page.wait_for_timeout(300)
    found = page.locator("#controls-tbody tr[data-req-id]").count()
    check("searching a NIST ID finds mapped controls", found > 0, f"got {found}")
    page.fill("#search-input", "")
    page.wait_for_timeout(300)

    page.goto(URL + "#V1.1.1")
    page.wait_for_timeout(400)
    mappings = page.inner_text("#detail-mappings")
    check("drawer shows NIST 800-53", "NIST 800-53" in mappings and "SA-15" in mappings, mappings[:80])
    # Compared case-insensitively: the labels are uppercased by CSS
    # text-transform, which innerText reflects.
    check("drawer shows all three crosswalks",
          all(k in mappings.lower() for k in ("nist 800-53", "nist ssdf", "owasp ci/cd top 10")),
          mappings[:120])
    check("unmapped crosswalk says so rather than rendering blank",
          "no published mapping" in mappings, mappings[:120])
    page.keyboard.press("Escape")
    page.wait_for_timeout(200)

    print("\n== export ==")
    page.goto(URL)
    page.wait_for_selector("#controls-tbody tr")
    csv = page.evaluate("""() => {
        // Exercise the CSV builder's formula guard directly.
        const a = JSON.parse(localStorage.getItem('spvs_audit_v1') || '{}');
        a['V1.1.1'] = {status:'implemented', notes:'=cmd|calc', owner:'me',
                       evidenceLink:'', userTags:[], lastReviewed:null};
        localStorage.setItem('spvs_audit_v1', JSON.stringify(a));
        return true;
    }""")
    page.reload()
    page.wait_for_selector("#controls-tbody tr")
    with page.expect_download() as dl:
        page.click("#export-btn")
        page.click('[data-export="csv"]')
    path = dl.value.path()
    content = pathlib.Path(path).read_text()
    check("CSV exported with header", content.startswith('"req_id"'))
    check("CSV header carries the crosswalks",
          all(h in content.splitlines()[0] for h in ("nist_800_53", "nist_ssdf", "owasp_cicd_top10")),
          content.splitlines()[0][:160])
    check("CSV rows carry mapping values", "SA-15" in content)
    check("CSV neutralizes leading =", "\"'=cmd|calc\"" in content,
          [l for l in content.splitlines() if "cmd" in l][:1])

    with page.expect_download() as dl:
        page.click("#export-btn")
        page.click('[data-export="md"]')
    md = pathlib.Path(dl.value.path()).read_text()
    check("Markdown report has a summary table", "## Summary" in md and "| Req ID |" in md)
    check("Markdown carries the crosswalk columns",
          "NIST 800-53" in md and "OWASP CI/CD" in md)

    with page.expect_download() as dl:
        page.click("#export-btn")
        page.click('[data-export="json"]')
    payload = json.loads(pathlib.Path(dl.value.path()).read_text())
    check("JSON export schema", payload["schema_version"] == "1.0" and len(payload["audits"]) == 291)

    print("\n== malformed URL hash ==")
    # A malformed percent-encoding in the hash (e.g. a lone "%") used to
    # throw URIError out of decodeURIComponent() inside init(), stopping
    # the page before anything rendered at all. Navigating from a prior
    # hash to "#%" on the same document is only a hashchange, not a fresh
    # load, so init() wouldn't run again -- go via about:blank first to
    # force a real navigation and actually exercise init()'s own hash
    # read. Last section: it leaves the page in a state (navigated away
    # and back) later sections don't expect.
    page.goto("about:blank")
    page.goto(URL + "#%")
    page.wait_for_selector("#controls-tbody tr", timeout=5000)
    check("a malformed hash does not stop the page from rendering on load",
          page.locator("#controls-tbody tr[data-req-id]").count() == 291)
    page.evaluate("() => { window.location.hash = '%'; }")
    page.wait_for_timeout(300)
    check("a malformed hash via hashchange does not throw either",
          page.locator("#controls-tbody tr[data-req-id]").count() == 291)

    print("\n== console ==")
    real = [e for e in console_errors if "favicon" not in e.lower()]
    check("no console errors", not real, str(real[:3]))

    browser.close()

print("\n" + ("ALL PASSED" if not failures else f"{len(failures)} FAILED: {failures}"))
sys.exit(1 if failures else 0)
