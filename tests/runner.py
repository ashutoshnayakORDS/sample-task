from __future__ import annotations

import argparse
import importlib.util
import json
import signal
import time
from pathlib import Path

from problem import evaluate_solution, time_limit_for


class _TimedOut(Exception):
    pass


def _alarm(_signum, _frame):
    raise _TimedOut


def load_solver(path: str):
    spec = importlib.util.spec_from_file_location("candidate_solver", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load solver {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not callable(getattr(module, "solve", None)):
        raise AttributeError("solver must define solve(instances, time_limit_sec)")
    return module.solve


def score_one(solve, instance: dict, baseline: float | None, reference: float | None):
    limit = time_limit_for(instance)
    started = time.monotonic()
    old_handler = signal.signal(signal.SIGALRM, _alarm)
    signal.setitimer(signal.ITIMER_REAL, limit)
    try:
        solution = solve(instance, limit)
        elapsed = time.monotonic() - started
        checked = evaluate_solution(instance, solution)
    except _TimedOut:
        elapsed = time.monotonic() - started
        checked = {"feasible": False, "error": "time limit exceeded", "total_cost": None}
    except Exception as exc:
        elapsed = time.monotonic() - started
        checked = {"feasible": False, "error": f"solver exception: {exc}", "total_cost": None}
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old_handler)

    if not checked.get("feasible") or baseline is None or reference is None or baseline == reference:
        score = 0.0
    else:
        score = max(0.0, min(1.0, (baseline - checked["total_cost"]) / (baseline - reference)))
    checked.update({"time": elapsed, "score": score, "time_limit_sec": limit})
    return checked


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--solver", required=True)
    parser.add_argument("--instances", default=str(Path(__file__).parent / "instances"))
    parser.add_argument("--references", default=str(Path(__file__).parent / "references.json"))
    args = parser.parse_args()
    solve = load_solver(args.solver)
    try:
        refs = json.loads(Path(args.references).read_text())
    except (OSError, json.JSONDecodeError):
        refs = {}
    if isinstance(refs, dict) and isinstance(refs.get("instances"), list):
        refs = {row["name"]: row for row in refs["instances"] if isinstance(row, dict) and "name" in row}
    results = {}
    for path in sorted(Path(args.instances).glob("*.json")):
        instance = json.loads(path.read_text())
        ref = refs.get(instance.get("name"), {}) if isinstance(refs, dict) else {}
        results[instance.get("name", path.stem)] = score_one(
            solve, instance, ref.get("baseline_cost") if isinstance(ref, dict) else None,
            ref.get("reference_cost") if isinstance(ref, dict) else None,
        )
        print(path.name, results[instance.get("name", path.stem)])
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
