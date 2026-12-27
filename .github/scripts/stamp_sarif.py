#!/usr/bin/env python3
"""Stamp each SARIF file with the code-scanning category implied by its name.

`github/codeql-action/upload-sarif` takes a single `category` input, so a job
uploading one file per scanned folder would need one upload step per folder --
which an Actions step cannot loop over. Uploading the whole directory in one
step avoids that, but GitHub then requires every file in it to declare its own
category: "if you upload a directory, each SARIF file must include a unique
runAutomationDetails.id".

Getting this wrong is not loud. Since 2025-07-22 GitHub rejects an upload whose
runs share a tool and category, and before that it silently overwrote the
earlier results -- so an unstamped batch either fails the job or quietly
reports only the last folder scanned.

This reads the category straight out of the filename, which the scan jobs
already write as `<tool>__<scope>.sarif`, and sets
`runs[*].automationDetails.id` to `<tool>/<scope>`. Files that already declare
an id are left alone, matching GitHub's own precedence rule.

Run:
    python3 .github/scripts/stamp_sarif.py sarif/
"""

from __future__ import annotations

import json
import pathlib
import sys


def category_for(path: pathlib.Path) -> str:
    """Derive `<tool>/<scope>` from a `<tool>__<scope>.sarif` filename."""
    if "__" not in path.stem:
        raise ValueError(f"{path.name}: expected a <tool>__<scope>.sarif filename")
    tool, scope = path.stem.split("__", 1)
    if not tool or not scope:
        raise ValueError(f"{path.name}: empty tool or scope segment")
    # GitHub appends "/<run id>" to form runAutomationDetails.id, so the
    # trailing slash keeps our part of the identifier unambiguous.
    return f"{tool}/{scope}/"


def stamp(path: pathlib.Path) -> int:
    """Set the automation id on every run in one file. Returns runs changed."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{path.name}: {exc}") from exc

    if not isinstance(document, dict):
        raise ValueError(f"{path.name}: top level is not a SARIF object")

    runs = document.get("runs")
    if not isinstance(runs, list):
        raise ValueError(f"{path.name}: no runs array")

    category = category_for(path)
    changed = 0
    for run in runs:
        if not isinstance(run, dict):
            raise ValueError(f"{path.name}: a run is not an object")
        details = run.setdefault("automationDetails", {})
        if details.get("id"):
            continue
        details["id"] = category
        changed += 1

    if changed:
        path.write_text(
            json.dumps(document, separators=(",", ":")), encoding="utf-8"
        )
    return changed


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        print("usage: stamp_sarif.py <directory>", file=sys.stderr)
        return 2

    directory = pathlib.Path(args[0])
    if not directory.is_dir():
        print(f"::error::no such directory: {directory}", file=sys.stderr)
        return 2

    files = sorted(directory.glob("*.sarif"))
    if not files:
        print(f"No SARIF files in {directory}; nothing to stamp.")
        return 0

    errors = []
    for path in files:
        try:
            changed = stamp(path)
        except ValueError as exc:
            errors.append(str(exc))
            continue
        print(f"{path.name}: category {category_for(path)} ({changed} run(s))")

    if errors:
        for error in errors:
            print(f"::error::{error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
