# Food-delivery rider assignment

Deliver a module with solution codes at `/app/submission/solve.py`, defining:

```python
def solve(instance, time_limit_sec)
```

## Input (instance file)

Each instance is raw JSON dictionary for one delivery-planning problem. It contains `name`, `time_out_sec`, `K`, `ORDERS`, `RIDERS`, and `DIST`. `time_out_sec` is the maximum time available to solve that instance. Return one flat list of rider routes.

Each rider route is a three-item list:

```python
[rider_type, restaurant_visit_order, customer_visit_order]
```

- `rider_type` is the assigned rider type from the instance, typically `"WALK"`, `"BIKE"`, or `"CAR"`.
- Both visit orders are lists of order IDs. For example, `[1, 3, 2]` means visit the locations associated with orders 1, then 3, then 2.

For example:

```python
[
    ["BIKE", [1, 3, 2], [2, 3, 1]],
]
```

This bundles orders 1, 2, and 3 onto one bike rider. The rider visits restaurant pickup locations in order 1, 3, 2, then customer delivery locations in order 2, 3, 1.

## Output

Return a list of `[rider_type, restaurant_visit_order, customer_visit_order]`
routes. Every order must be picked up and delivered exactly once, all pickups on a route precede its deliveries, capacities and deadlines must be respected, and the number of used riders cannot exceed availability. The evaluator uses
the distance matrix in each JSON instance and the published per-instance time limits.

## Feasibility (checked independently by the verifier)

Checks are applied in this order: route structure and identifiers, exact order
coverage, pickup-before-delivery precedence, pickup readiness, rider capacity
and availability, then delivery deadlines. The deadline in each order row is
an absolute time in minutes; readiness is occurrence time plus preparation
time. A failed check, exception, missing output, or timeout scores zero.

## Time out

The budget measures the `solve()` call only. Startup/imports and output
serialization each have a separate 30-second allowance. Workers have a 3-GiB
virtual-memory limit and a fresh temporary working directory per call.

`solve()` must solve the problem within the `time_limit_sec` (different for each instance, given in the instance). Exceeding it gives a score of 0, same floor as any infeasilbe solution.

## Cost

The cost is computed as:
\[
C = \sum_{r \in R}\left(|K_r| \cdot fixed\_cost_r + \sum_{k \in K_r} d_k \cdot \frac{variable\_cost\_per\_100m_r}{100}\right).
\]

where `K_r` be the set of selected riders of type `r`, and let `d_k` be the total distance over all consecutive stops of rider `k`'s route.

## Scoring

For instance `i`, `B_i` is the precomputed baseline cost and `F_i` is the
precomputed reference anchor in `references.json`. The per-instance score is
`clamp((B_i - C_i) / (B_i - F_i), 0, 1)`, and the final reward is the mean of
those scores. `B_i > F_i`; therefore a baseline plan scores 0 and a
reference-quality result scores 1. The numeric calibration records are in `references.json` and
`evidence/scores.json`.
