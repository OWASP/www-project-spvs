"""Tests for the SARIF category stamper.

Run from the repository root:
    python3 -m pytest .github/scripts/
"""

import json

import pytest

from stamp_sarif import category_for, main, stamp
import pathlib


def write(path, runs):
    path.write_text(json.dumps({"version": "2.1.0", "runs": runs}), encoding="utf-8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_category_from_filename():
    assert (
        category_for(pathlib.Path("opengrep__spvs-xlsx-audit-workbook.sarif"))
        == "opengrep/spvs-xlsx-audit-workbook/"
    )


def test_category_keeps_hyphenated_tool_and_scope():
    """`osv-scanner__spvs-webapp-visualizer` must split on `__`, not the dash."""
    assert (
        category_for(pathlib.Path("osv-scanner__spvs-webapp-visualizer.sarif"))
        == "osv-scanner/spvs-webapp-visualizer/"
    )


@pytest.mark.parametrize("name", ["opengrep.sarif", "__scope.sarif", "tool__.sarif"])
def test_bad_filenames_rejected(name):
    with pytest.raises(ValueError):
        category_for(pathlib.Path(name))


def test_stamp_sets_id_on_every_run(tmp_path):
    path = tmp_path / "opengrep__tool-a.sarif"
    write(path, [{"results": []}, {"results": []}])
    assert stamp(path) == 2
    ids = [run["automationDetails"]["id"] for run in read(path)["runs"]]
    assert ids == ["opengrep/tool-a/", "opengrep/tool-a/"]


def test_stamp_preserves_an_existing_id(tmp_path):
    """GitHub's own rule: a category in the file wins over the action input."""
    path = tmp_path / "opengrep__tool-a.sarif"
    write(path, [{"automationDetails": {"id": "custom/"}, "results": []}])
    assert stamp(path) == 0
    assert read(path)["runs"][0]["automationDetails"]["id"] == "custom/"


def test_distinct_scopes_get_distinct_categories(tmp_path):
    """The whole point: a directory upload must not collide on tool+category."""
    for scope in ("tool-a", "tool-b"):
        write(tmp_path / f"opengrep__{scope}.sarif", [{"results": []}])
    assert main([str(tmp_path)]) == 0
    ids = {
        read(p)["runs"][0]["automationDetails"]["id"]
        for p in tmp_path.glob("*.sarif")
    }
    assert ids == {"opengrep/tool-a/", "opengrep/tool-b/"}


def test_malformed_sarif_fails(tmp_path):
    (tmp_path / "opengrep__tool-a.sarif").write_text("{", encoding="utf-8")
    assert main([str(tmp_path)]) == 1


def test_sarif_without_runs_fails(tmp_path):
    (tmp_path / "opengrep__tool-a.sarif").write_text("{}", encoding="utf-8")
    assert main([str(tmp_path)]) == 1


def test_bad_filename_fails_the_run(tmp_path):
    write(tmp_path / "opengrep.sarif", [{"results": []}])
    assert main([str(tmp_path)]) == 1


def test_empty_directory_is_not_an_error(tmp_path):
    """A clean scan of a folder with no supported files writes no SARIF."""
    assert main([str(tmp_path)]) == 0


def test_missing_directory_is_an_error(tmp_path):
    assert main([str(tmp_path / "absent")]) == 2
