# Food-delivery routing task proposal

## Contract and data

The agent writes `/app/submission/solve.py` with:

```python
def solve(instance: dict, time_limit_sec: float) -> list:
    ...
```

The `tests/test_state.py` verifier calls this once per JSON instance. There are
eight private instances, each with its own timeout. Each instance contains `name`,
`time_out_sec` (seconds), `K`, `ORDERS`, `RIDERS`, and `DIST`. An order row is
`[id, occurrence_time, pickup_lat, pickup_lon, dropoff_lat, dropoff_lon,
preparation_time, volume, deadline]`; times are minutes and `deadline` is an
absolute delivery deadline. A rider row is
`[type, speed_m_per_min, capacity, variable_cost_per_100m, fixed_cost,
service_time, available_count]`. `DIST` is a `2K x 2K` matrix: pickup node `i`
is `i` and delivery node `i` is `K+i`.

The result is a flat list of `[rider_type, pickup_order_ids, delivery_order_ids]`.
Every order must appear exactly once in each list on the same route. All
pickups on a route precede all deliveries. The verifier checks identifiers and
structure, coverage, precedence, ready times (`occurrence_time +
preparation_time`), capacity, rider availability, and absolute deadlines in
that order. A violation, exception, missing result, or timeout makes that
instance infeasible and contributes score zero.

## Cost and reward

For each non-empty rider route `k`, let `d_k` be its complete route distance,
including every consecutive pickup and delivery arc. The cost is:

```text
C = sum_r [ riders_used_r * fixed_cost_r
            + sum_k_in_riders_of_type_r(d_k / 100) * variable_cost_per_100m_r ]
```

The route distance is charged once for that rider, including bundle detours.
For instance `i`, `B_i` is the deterministic singleton-car baseline and `F_i`
is the precomputed reference anchor recorded in `references.json`. The
verifier uses:

```text
s_i = clamp((B_i - C_i) / (B_i - F_i), 0, 1)
R = mean(s_i over all verifier instances)
```

Thus `C_i == B_i` scores 0, `C_i == F_i` scores 1, and every score is in
`[0, 1]`. The denominator is required to be positive; calibration records are
kept in `evidence/scores.json` and include repeated-run tolerance metadata.

## Runtime and isolation

Public development instances and the baseline are available in the agent
image. Hidden Stage 3 instances, references, and the verifier are copied only
into the separate verifier image built from `tests/Dockerfile`. The agent image
does not contain the grading evaluator or hidden data. The verifier runs the
candidate through an unprivileged `nobody` subprocess, protects
`/logs/verifier`, and emits a CTRF report at `/logs/verifier/ctrf.json` using
`pytest-json-ctrf`. The per-instance `time_out_sec` field controls each solver
call; the verifier timeout in `task.toml` covers the complete verifier run.
The call timer excludes startup/imports and output serialization, each bounded
separately at 30 seconds. Each worker has a 3-GiB virtual-memory limit, a fresh
temporary working/cache directory, and no access to root-only hidden fixtures
or score anchors. Worker crashes and malformed output score zero for that
instance without aborting grading.

All images use the pinned Python base digest and exact dependency versions in
their requirements files. No network access is permitted during trials.
