"""Generate data.js from the live SPVS 2.0 requirements CSV.

Re-run this after the source CSV changes and commit the regenerated
data.js. This only touches data.js -- it never touches a user's saved
localStorage or exported audit JSON, which live entirely separately from
this static control data.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

SOURCE_CSV = Path(__file__).parent / "../../2.0/OWASP_SPVS_2.0_-en_Requirements.csv"
OUTPUT_JS = Path(__file__).parent / "data.js"


def _load_controls() -> list[dict]:
    with SOURCE_CSV.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    controls = []
    for row in rows:
        if row.get("level 1", "").strip().upper() == "X":
            level = 1
        elif row.get("level 2", "").strip().upper() == "X":
            level = 2
        elif row.get("level 3", "").strip().upper() == "X":
            level = 3
        else:
            raise ValueError(f"Row {row.get('req_id')} has no level marked")

        tags = [t.strip() for t in row["tags"].split(";") if t.strip()]

        controls.append(
            {
                "reqId": row["req_id"],
                "reqName": row["req_name"],
                "reqDescription": row["req_description"],
                "stage": row["category_name"],
                "subCategory": row["sub-category_name"],
                "level": level,
                "tags": tags,
            }
        )
    return controls


def main() -> None:
    controls = _load_controls()
    assert len(controls) == 291, f"expected 291 controls, got {len(controls)}"
    required_keys = {"reqId", "reqName", "reqDescription", "stage", "subCategory", "level", "tags"}
    for c in controls:
        assert required_keys.issubset(c.keys()), f"missing keys on {c.get('reqId')}"

    payload = json.dumps(controls, indent=2)
    OUTPUT_JS.write_text(f"window.SPVS_CONTROLS = {payload};\n")
    print(f"Wrote {OUTPUT_JS} with {len(controls)} controls")


if __name__ == "__main__":
    main()
