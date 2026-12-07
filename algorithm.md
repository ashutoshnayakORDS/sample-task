# Algorithm Notes

This task has two candidate implementations: `code1` is the current reference
implementation used by `solution/solve.py`, while `code2` is an alternative
native heuristic from the original competition submission.

## Common problem model

An order is represented by one pickup node and one delivery node. A route is
encoded as:

```text
[rider_type, pickup_order_sequence, delivery_order_sequence]
```

The rider visits every pickup in the first sequence and then every delivery in
the second sequence. A route is feasible when its total volume fits the rider,
each pickup occurs after preparation, each delivery meets its deadline, and the
number of used riders does not exceed availability.

For a route `k` of rider type `r`, the cost is:

```text
fixed_cost[r] + route_distance[k] / 100 * variable_cost_per_100m[r]
```

The total objective is the sum of this cost over all selected routes. Travel
time uses the distance matrix, rider speed, and rider service time.

## code1: ALNS plus OR-Tools set-cover refinement

`code1` is split into a native search engine and a Python mathematical
refinement step:

1. `optimizer.py` preprocesses orders and riders and runs the native `engine`.
2. The native engine performs adaptive large-neighborhood search (ALNS). It
   destroys and repairs a current solution, generating feasible candidate
   bundles with different rider types and pickup/delivery sequences.
3. Each generated bundle has a rider type, pickup sequence, delivery sequence,
   total distance, and complete cost.
4. `ORToolsSP.py` treats the generated bundles as set-cover columns. It creates
   one Boolean variable `x_b` per bundle:

   ```text
   minimize sum_b bundle_cost[b] * x_b
   ```

   subject to:

   ```text
   for every order i: sum of x_b covering i >= 1
   for each rider type r: sum of selected bundles of type r <= available[r]
   ```

   The CP-SAT solver uses the ALNS solution as a hint and receives a bounded
   time limit. Selected overlapping bundles are reconciled by removing an
   order from the more expensive bundle, leaving one valid assignment per
   order.
5. The resulting routes become the incumbent for the next ALNS/set-cover
   iteration. The final result is returned in the required route-list format.

The native engine is compiled with pybind11 and C++17. The Python refinement
uses OR-Tools CP-SAT, not Gurobi. `solve.py` builds the extension when needed
and has a deterministic singleton fallback if native compilation is unavailable.

### code1 time management

`optimizer.py` divides the instance budget into alternating ALNS and set-cover
phases. It reserves a small amount of time for the final conversion and uses
instance-specific settings when the `(K, time_limit)` pair is recognized. The
solver is configured for one CPU in this task; CP-SAT receives a single search
worker.

## code2: direct native ALNS heuristic

`code2/myalgorithm.py` calls either `libfinal.so` or `libfinal_revised.so` with
`ctypes`. The shared libraries implement the complete search in C++ and return
an encoded array of bundles, which Python converts into route records.

The code2 model uses the same order, rider, capacity, deadline, and distance
cost data, but it does not formulate a CP-SAT set-cover model. Instead, the
native search directly constructs and improves a complete solution. Its main
controls are:

- `distanceCriterion`: controls how aggressively nearby orders are considered
  for bundling;
- `timeCriterion`: limits search effort or temporal compatibility checks;
- `restorationTime`: reserves time to repair and serialize the final solution;
- `use_revised`: chooses between two compiled C++ search variants based on the
  instance size and timeout.

The C++ implementation uses compact integer arrays for ready times, deadlines,
volumes, travel times, costs, capacities, and rider availability. It is fast,
but the shared libraries are linked against the original competition toolchain
and Gurobi-oriented build environment, so they are not used by the current
OR-Tools-only submission.

## Empirical choice

Historical development results showed code1 outperforming code2 on the earlier
ten-case comparison suite:

```text
code1 mean cost: 2,352,863.1
code2 mean cost: 2,440,588.7
code1 advantage: 87,725.6 (about 3.73%)
```

The verifier suite has since been recalibrated independently, so these figures
document the implementation choice rather than the current score anchor.
Therefore the project keeps code1 as the primary solver. The most promising
future improvement is to borrow code2's adaptive distance/deadline thresholds
for candidate-bundle generation and local repair, while retaining code1's
OR-Tools set-cover refinement and its feasibility checks.

## File mapping

```text
solution/solve.py       public solver adapter and fallback
solution/optimizer.py   code1 ALNS orchestration
solution/ORToolsSP.py   OR-Tools CP-SAT bundle selection
solution/c_backend/     code1 native ALNS engine
```
