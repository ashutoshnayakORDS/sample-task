from __future__ import annotations

from collections import Counter
from typing import Any


def time_limit_for(instance: dict[str, Any], default: float = 120.0) -> float:
    """Resolve the published per-instance limit, with a safe default."""
    if "time_out_sec" in instance:
        return float(instance["time_out_sec"])
    if "time_limit_sec" in instance:
        return float(instance["time_limit_sec"])
    name = str(instance.get("name", ""))
    limits = {
        "STAGE2_TEST_1": 145, "STAGE2_TEST_3": 60,
        "STAGE2_TEST_4": 60, "STAGE2_TEST_5": 120, "STAGE2_TEST_6": 145,
        "STAGE3_TEST_1": 240, "STAGE3_TEST_2": 385,
        "STAGE3_TEST_5": 240,
        "STAGE3_TEST_7": 50,
        "STAGE3_HARD_1": 60, "STAGE3_HARD_2": 60,
    }
    return float(limits.get(name, default))


def evaluate_solution(instance: dict[str, Any], solution: Any) -> dict[str, Any]:
    """Validate a route list and compute the exact cost used by the task."""
    K = int(instance["K"])
    orders = instance["ORDERS"]
    riders = {row[0]: row for row in instance["RIDERS"]}
    dist = instance["DIST"]
    if not isinstance(solution, list):
        return {"feasible": False, "error": "solution must be a list", "total_cost": None}

    used = Counter()
    delivered: list[int] = []
    total_cost = 0.0
    for route in solution:
        if not isinstance(route, list) or len(route) != 3:
            return {"feasible": False, "error": f"invalid route: {route!r}", "total_cost": None}
        rider_type, pickups, deliveries = route
        if rider_type not in riders:
            return {"feasible": False, "error": f"unknown rider type: {rider_type}", "total_cost": None}
        if not isinstance(pickups, list) or not isinstance(deliveries, list):
            return {"feasible": False, "error": "visit orders must be lists", "total_cost": None}
        if not pickups or len(pickups) != len(deliveries) or Counter(pickups) != Counter(deliveries):
            return {"feasible": False, "error": "pickup/delivery orders do not match", "total_cost": None}
        if any(not isinstance(i, int) or i < 0 or i >= K for i in pickups + deliveries):
            return {"feasible": False, "error": "order id out of range", "total_cost": None}
        used[rider_type] += 1
        rider = riders[rider_type]
        volume = sum(float(orders[i][7]) for i in pickups)
        if volume > float(rider[2]):
            return {"feasible": False, "error": "capacity exceeded", "total_cost": None}

        # Source data stores pickup nodes [0,K) and delivery nodes [K,2K).
        t = float(orders[pickups[0]][1] + orders[pickups[0]][6])
        for prev, cur in zip(pickups, pickups[1:]):
            ready = float(orders[cur][1] + orders[cur][6])
            arc_time = round(float(dist[prev][cur]) / float(rider[1]) + float(rider[5]))
            t = max(t + arc_time, ready)
        prev = pickups[-1]
        for cur in deliveries:
            arc_time = round(float(dist[prev][cur + K]) / float(rider[1]) + float(rider[5]))
            t += arc_time
            if t > float(orders[cur][8]):
                return {"feasible": False, "error": f"deadline missed for order {cur}", "total_cost": None}
            delivered.append(cur)
            prev = cur + K

        distance = sum(float(dist[a][b]) for a, b in zip(pickups, pickups[1:]))
        distance += float(dist[pickups[-1]][deliveries[0] + K])
        distance += sum(float(dist[a + K][b + K]) for a, b in zip(deliveries, deliveries[1:]))
        total_cost += float(rider[4]) + distance / 100.0 * float(rider[3])

    for rider_type, rider in riders.items():
        if used[rider_type] > int(rider[6]):
            return {"feasible": False, "error": f"too many {rider_type} riders", "total_cost": None}
    if Counter(delivered) != Counter(range(K)):
        return {"feasible": False, "error": "orders are missing or assigned more than once", "total_cost": None}
    return {"feasible": True, "error": None, "total_cost": total_cost, "routes": solution}
