**Food-delivery routing**

Implement a solver at `/app/submission/solve.py`:

```python
def solve(instance: dict, time_limit_sec: float) -> list:
    ...
```

`instance` is one JSON dictionary with `name`, `time_out_sec`, `K`, `ORDERS`,
`RIDERS`, and `DIST`. Each order row is
`[id, occurrence_time, pickup_lat, pickup_lon, dropoff_lat, dropoff_lon,
preparation_time, volume, deadline]`. Each rider row is
`[type, speed_m_per_min, capacity, variable_cost_per_100m, fixed_cost,
service_time, available_count]`. `DIST` is a `2K x 2K` matrix; pickup `i` is
node `i` and delivery `i` is node `K+i`.

Return a flat list of routes. Each route is:

```python
[rider_type, pickup_order_ids, delivery_order_ids]
```

Every order must be picked up and delivered exactly once on the same route.
All pickups on a route must precede all deliveries. Respect rider availability,
capacity, preparation/readiness times, and absolute delivery deadlines. The
route should minimize fixed rider cost plus distance cost.

For example:

```python
[["BIKE", [1, 3, 2], [2, 3, 1]]]
```

means one bike picks up orders 1, 3, 2 and then delivers 2, 3, 1.

Public development data is available at `/app/instances/`; the deterministic
baseline is `/app/starter.py`. The solver must return before the instance's
`time_out_sec` limit, measured from entry to `solve()` until it returns.
Startup/imports and output serialization have separate 30-second allowances
each. Each worker has a 3-GiB virtual-memory limit and a fresh temporary
working directory. Do not install packages at runtime.
