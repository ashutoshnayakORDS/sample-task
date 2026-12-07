"""Submission adapter for the food-delivery solver.

The optimization code is vendored from code1 and uses OR-Tools in
``ORToolsSP.py``.  This module keeps the public contest interface small:
``solve(instance, time_limit_sec) -> list``.
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np


ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
_ENGINE_STATUS: bool | None = None
_ENGINE_DIR = Path("/tmp/food-delivery-engine")


def _ensure_engine() -> bool:
    """Build the pybind11 ALNS engine once when the image has a compiler."""
    global _ENGINE_STATUS
    if _ENGINE_STATUS is not None:
        return _ENGINE_STATUS

    # A previous worker may already have built the extension in the shared
    # temporary directory. Make that location importable before deciding that
    # another compilation is necessary.
    if _ENGINE_DIR.exists() and str(_ENGINE_DIR) not in sys.path:
        sys.path.insert(0, str(_ENGINE_DIR))
    try:
        importlib.import_module("engine")
        _ENGINE_STATUS = True
        return True
    except ImportError:
        pass

    setup = ROOT / "setup.py"
    if not setup.exists():
        _ENGINE_STATUS = False
        return False
    try:
        # The submission directory is read-only in the verifier. Build all
        # generated files under /tmp and import the resulting extension from
        # there instead of attempting an in-place write beside solve.py.
        _ENGINE_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                sys.executable, str(setup), "build_ext",
                "--build-lib", str(_ENGINE_DIR),
                "--build-temp", str(_ENGINE_DIR / "build"),
            ],
            cwd=str(ROOT),
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=180,
        )
        importlib.invalidate_caches()
        if str(_ENGINE_DIR) not in sys.path:
            sys.path.insert(0, str(_ENGINE_DIR))
        importlib.import_module("engine")
        _ENGINE_STATUS = True
        return True
    except (OSError, ImportError, subprocess.SubprocessError):
        _ENGINE_STATUS = False
        return False


def _rider_objects(instance: dict[str, Any]):
    from util import Order, Rider

    orders = [Order(row) for row in instance["ORDERS"]]
    riders = [Rider(row) for row in instance["RIDERS"]]
    return orders, riders


def _greedy_fallback(instance: dict[str, Any]) -> list[list[Any]]:
    """Always-feasible singleton fallback used only if the native engine is unavailable."""
    orders, riders = _rider_objects(instance)
    dist = np.asarray(instance["DIST"], dtype=float)
    K = int(instance["K"])
    used = {r.type: 0 for r in riders}
    answer: list[list[Any]] = []

    for order in orders:
        candidates = []
        for rider in riders:
            if used[rider.type] >= rider.available_number or order.volume > rider.capa:
                continue
            travel = round(float(dist[order.id, order.id + K]) / rider.speed + rider.service_time)
            delivery_time = order.ready_time + travel
            if delivery_time <= order.deadline:
                cost = rider.fixed_cost + float(dist[order.id, order.id + K]) / 100.0 * rider.var_cost
                candidates.append((cost, rider))
        if not candidates:
            # Cars are provisioned for every order; this is only a defensive path.
            rider = min(riders, key=lambda r: r.var_cost)
        else:
            rider = min(candidates, key=lambda item: item[0])[1]
        used[rider.type] += 1
        answer.append([rider.type, [int(order.id)], [int(order.id)]])
    return answer


def solve(instances: dict, time_limit_sec: float) -> list[list[Any]]:
    """Return ``[rider_type, restaurant_order, customer_order]`` routes."""
    if not isinstance(instances, dict):
        raise TypeError("instances must be one instance dictionary")

    start = time.monotonic()
    if _ensure_engine():
        try:
            # Imported after building so the extension is discoverable on sys.path.
            from optimizer import algorithm
            from util import Order, Rider

            orders = [Order(row) for row in instances["ORDERS"]]
            riders = [Rider(row) for row in instances["RIDERS"]]
            dist = np.asarray(instances["DIST"], dtype=np.int32)
            # The verifier's wall clock includes process startup, JSON parsing,
            # native loading, and output serialization outside algorithm().
            # Leave proportional headroom so a valid result is emitted before
            # the published hard cutoff on both small and large instances.
            limit = float(time_limit_sec)
            safety_margin = max(2.0, min(10.0, 0.02 * limit))
            remaining = max(
                1.0,
                limit - safety_margin - (time.monotonic() - start),
            )
            return algorithm(int(instances["K"]), orders, riders, dist, remaining)
        except Exception:
            # The fallback preserves a valid answer if native compilation or the
            # heuristic backend is unavailable in a restricted verifier image.
            pass
    return _greedy_fallback(instances)


def _main() -> int:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("instance")
    parser.add_argument("time_limit_sec", type=float)
    parser.add_argument("--output", default="-")
    args = parser.parse_args()
    with open(args.instance, encoding="utf-8") as handle:
        instance = json.load(handle)
    result = solve(instance, args.time_limit_sec)
    payload = json.dumps(result, separators=(",", ":"))
    if args.output == "-":
        print(payload)
    else:
        with open(args.output, "w", encoding="utf-8") as handle:
            handle.write(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(_main())
