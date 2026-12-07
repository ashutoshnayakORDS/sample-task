"""Simple deterministic baseline: cheapest feasible singleton rider per order."""


def solve(instance: dict, time_limit_sec: float = 120.0) -> list:
    K = int(instance["K"])
    riders = instance["RIDERS"]
    dist = instance["DIST"]
    used = {row[0]: 0 for row in riders}
    result = []
    for order in instance["ORDERS"]:
        order_id = int(order[0])
        ready = float(order[1]) + float(order[6])
        volume = float(order[7])
        candidates = []
        for rider in riders:
            if used[rider[0]] >= int(rider[6]) or volume > float(rider[2]):
                continue
            distance = float(dist[order_id][order_id + K])
            delivery_time = ready + round(distance / float(rider[1]) + float(rider[5]))
            if delivery_time > float(order[8]):
                continue
            cost = float(rider[4]) + distance / 100.0 * float(rider[3])
            candidates.append((cost, rider[0], rider))
        if not candidates:
            raise ValueError(f"no feasible singleton rider for order {order_id}")
        _, rider_type, rider = min(candidates, key=lambda x: (x[0], x[1]))
        used[rider_type] += 1
        result.append([rider_type, [order_id], [order_id]])
    return result
