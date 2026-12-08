from spvs_check.report import build_report, render_json, render_markdown


def _sample_results():
    return [
        {
            "req_id": "V3.7.17",
            "req_name": "Branch Protection Rule Enforcement",
            "stage": "Integrate (CI*)",
            "sub_category": "V3.7 Continuous Security Checks",
            "status": "pass",
            "confidence": "high",
            "evidence": "ok",
            "checked_at": "2026-01-01T00:00:00+00:00",
        },
        {
            "req_id": "V3.7.4",
            "req_name": "Dependency Scanning in CI",
            "stage": "Integrate (CI*)",
            "sub_category": "V3.7 Continuous Security Checks",
            "status": "fail",
            "confidence": "high",
            "evidence": "disabled",
            "checked_at": "2026-01-01T00:00:00+00:00",
        },
    ]


def test_build_report_summary_counts():
    report = build_report({"org": None, "repo": "acme/widgets"}, _sample_results(), ["V1.1.1"])
    assert report["summary"]["pass"] == 1
    assert report["summary"]["fail"] == 1
    assert report["summary"]["not_automatable"] == 1
    assert report["schema_version"] == "1.0"


def test_render_json_round_trips():
    report = build_report({"org": None, "repo": "acme/widgets"}, _sample_results(), [])
    text = render_json(report)
    assert '"req_id": "V3.7.17"' in text


def test_render_markdown_contains_tables():
    report = build_report({"org": None, "repo": "acme/widgets"}, _sample_results(), ["V1.1.1"])
    text = render_markdown(report)
    assert "## Summary" in text
    assert "V3.7.17" in text
    assert "V1.1.1" in text
