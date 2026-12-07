"""Compute a valid relaxed fleet-assignment lower bound for an instance set."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from ortools.linear_solver import pywraplp


def lower_bound(instance: dict) -> float:
    orders = instance["ORDERS"]
    riders = instance["RIDERS"]
    solver = pywraplp.Solver.CreateSolver("GLOP")
    if solver is None:
        raise RuntimeError("OR-Tools GLOP is unavailable")

    # x[i,r] is a fractional assignment of order i to rider type r.
    x = {(i, r): solver.NumVar(0.0, 1.0, f"x_{i}_{r}")
         for i in range(len(orders)) for r in range(len(riders))}
    y = [solver.NumVar(0.0, float(row[6]), f"riders_{r}")
         for r, row in enumerate(riders)]

    for i in range(len(orders)):
        solver.Add(sum(x[i, r] for r in range(len(riders))) == 1.0)
    for r, rider in enumerate(riders):
        capacity = float(rider[2])
        solver.Add(sum(float(orders[i][7]) * x[i, r] for i in range(len(orders)))
                   <= capacity * y[r])
        for i in range(len(orders)):
            solver.Add(x[i, r] <= y[r])

    solver.Minimize(sum(float(rider[4]) * y[r] for r, rider in enumerate(riders)))
    status = solver.Solve()
    if status != pywraplp.Solver.OPTIMAL:
        raise RuntimeError(f"LP status {status} for {instance.get('name')}")
    return float(solver.Objective().Value())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("instances", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = []
    for path in sorted(args.instances.glob("*.json")):
        instance = json.loads(path.read_text())
        rows.append({"name": instance["name"], "lp_lower_bound": lower_bound(instance)})
    args.output.write_text(json.dumps(rows, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
