# Food-delivery rider assignment

Implement `solve(instance, time_limit_sec)` in `/app/submission/solve.py`.
Return a list of `[rider_type, restaurant_visit_order, customer_visit_order]`
routes. Every order must be picked up and delivered exactly once, all pickups on
a route precede its deliveries, capacities and deadlines must be respected,
and the number of used riders cannot exceed availability. The evaluator uses
the distance matrix in each JSON instance and the published per-instance time
limits.

The budget measures the `solve()` call only. Startup/imports and output
serialization each have a separate 30-second allowance. Workers have a 3-GiB
virtual-memory limit and a fresh temporary working directory per call.
