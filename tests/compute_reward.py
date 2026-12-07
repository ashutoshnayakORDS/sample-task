from __future__ import annotations

import json
import sys


def reward(cost: float, baseline: float, reference: float) -> float:
    if baseline == reference:
        return 0.0
    return max(0.0, min(1.0, (baseline - cost) / (baseline - reference)))


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit("usage: compute_reward.py RESULTS_JSON REFERENCES_JSON")
    results = json.load(open(sys.argv[1], encoding="utf-8"))
    refs = json.load(open(sys.argv[2], encoding="utf-8"))
    if isinstance(refs, dict) and isinstance(refs.get("instances"), list):
        refs = {row["name"]: row for row in refs["instances"] if isinstance(row, dict) and "name" in row}
    scores = []
    for name, result in results.items():
        ref = refs.get(name, {})
        scores.append(reward(result["total_cost"], ref["baseline_cost"], ref["reference_cost"]) if result.get("feasible") else 0.0)
    print(sum(scores) / len(scores) if scores else 0.0)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
