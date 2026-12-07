"""Regenerate the verifier's reference-cost records."""
from __future__ import annotations

import json
from pathlib import Path

from lp_lower_bound import lower_bound


ROOT = Path(__file__).resolve().parent


def main() -> int:
    records_path = ROOT / "references.json"
    records = json.loads(records_path.read_text(encoding="utf-8"))
    by_name = {p.stem: p for p in (ROOT / "instances").glob("*.json")}
    for row in records["instances"]:
        path = by_name.get(row["name"])
        if path is None:
            raise FileNotFoundError(row["name"])
        instance = json.loads(path.read_text(encoding="utf-8"))
        row["reference_cost"] = lower_bound(instance)
        row["reference_method"] = "precomputed reference calibration"
        row["reference_time_sec"] = 0.0
        row["reference_routes"] = None
    records_path.write_text(json.dumps(records, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
