
# Designing food delivery rider assignment solution

## Download and run this sample

This repository contains the task instructions, environment, verifier, scoring
code, author solution, and all 12 instance JSON files:

- Four public development instances: [`environment/workspace/instances/`](environment/workspace/instances/).
- Eight grading instances: [`tests/instances/`](tests/instances/).

A normal clone includes the complete dataset; no separate download is needed.
GitHub may not preview the largest JSON files, but they are included in the
repository. The complete ZIP is also available under
[Releases](https://github.com/ashutoshnayakORDS/sample-task/releases).
If using that ZIP, its files are under `filesystem/`; use that directory as
the task root.

Per-instance costs and scores are included in the repository:

- [`evidence/instance_scores.json`](evidence/instance_scores.json): baseline costs, LP lower bounds, score anchors, and available measured solver scores for all 12 instances.
- [`tests/references.json`](tests/references.json): the eight grading instances' authoritative scoring anchors.
- [`evidence/scores.json`](evidence/scores.json): the recorded benchmark runs and aggregate rewards.

Public instances without a recorded solver run are explicitly marked
`not_measured`; their baseline and LP reference costs are provided.

From the complete task root, build the development and verifier images:

```bash
docker build --platform linux/amd64 -t sample-task-agent environment/
docker build --platform linux/amd64 -t sample-task-verifier tests/
```

To verify the included author solution:

```bash
docker run --rm --network none --cpus 1 --memory 4g \
  -v "$PWD/solution:/app/submission:ro" \
  sample-task-verifier
```

The complete sample includes grading fixtures and the author solution for
review. They must remain outside the model's development container; the
environment Dockerfile copies only the public development workspace.

This task asks an engineer to assign food orders to heterogeneous riders and
return restaurant pickup and customer delivery visit sequences. The verifier
loads JSON instances from `environment/workspace/instances` (public) or
`tests/instances` (hidden) and imports `/app/submission/solve.py`.

## Task Metadata

- Author: Ashutosh Nayak
- Category: Operations / Logistics
- Tags: assignment optimization, integer programmaing, vehicle routing, heterogenour rider assignemnt
- Expert Time Estimate: 8 hours (`28800`)
- CPUs: 1
- Memory: 4 GB

## Difficulty explanation

This models work done by operations-research and delivery-logistics engineers:
they assign a heterogeneous courier fleet, bundle compatible orders, and keep
service-level deadlines while controlling operating cost. The benchmark data
is synthetic but generated in the same matrix-and-time format used by a
delivery dispatch system, with fixed coordinates, release times, capacities,
and deadlines so runs are reproducible.

The problem is difficult because:

- It combines assignment, vehicle routing, pickup-and-delivery precedence, capacity constraints, release times, and delivery deadlines, yielding a difficult combinatorial optimization problem.
- Bundling of orders creates many possible order groups and route sequences, while the all-pickups-before-any-dropoff rule narrows feasible routes in a nontrivial way, often breaking the dynamic programming approach to avoid the explosion of combinatorial options.
- The fleet is heterogeneous: the cheap, slow, and low-capacity options must be traded off against faster or higher-capacity riders under strict per-instance runtime limits.

Google OR-Tools Routing and CP-SAT, PyVRP, and ALNS heuristics are useful
starting points, but they do not directly solve this task: the route format,
pickup-bundle precedence, rider availability, and tight per-instance limits
still require task-specific modeling and engineering.

## What success looks like

- The required artifact is `/app/submission/solve.py`.
- A baseline-quality result uses feasible singleton routes.
- A strong result bundles compatible orders onto fewer riders, remains feasible
  under readiness, capacity, precedence, and deadline checks, and approaches
  the best known quality. The verifier evaluates each hidden instance
  independently, so a timeout or infeasible route affects only that instance.
- The current measured private-suite oracle is `0.6688349479200659`; the baseline and
  reference anchors are `0.0` and `1.0` respectively.

Any missing submission, timeout, malformed output, or infeasible route receives
zero for that instance.

## Verification explanation

The verifier runs in a separate container built from the verifier image (with
`environment_mode = "separate"`). It evaluates eight private instances whose
JSON data and
per-instance timeouts are versioned in the verifier image. Candidate code is
executed as an unprivileged subprocess and the verifier emits
`/logs/verifier/ctrf.json`.

The instance limit measures only the `solve()` call. Startup/input parsing and
output serialization each have a separate 30-second allowance. The trusted
parent enforces the call deadline and converts candidate exceptions, malformed
output, memory failures, and worker exits into a zero for that instance.
Workers have a 3-GiB virtual-memory limit. Hidden fixtures, references and
verifier code are root-only; only the worker entry point is readable by the
candidate. Each call uses a fresh temporary working/cache directory and its
process group is terminated afterward.

The public helper scripts document the input format and baseline route
construction. The baseline uses deterministic cheapest feasible singleton
routes. For each hidden instance, the verifier computes:

$$
s_i = \operatorname{clamp}\left(\frac{B_i-C_i}{B_i-F_i}, 0, 1\right)
$$

where `B_i` is the singleton baseline cost, `C_i` is the submitted route cost,
and `F_i` is the relaxed fleet-assignment LP lower bound. The final reward is
the unweighted arithmetic mean of `s_i` over all 8 private instances. Invalid,
infeasible, or timed-out submissions receive `0` for that instance; verifier or
infrastructure failures do not become numeric rewards. The baseline records
come from `/app/starter.py`; trusted reference records are regenerated by the
`tests/calibrate.py` workflow.

Each `F_i` is computed by `tests/lp_lower_bound.py` with the OR-Tools GLOP
linear solver. The relaxation fractionally assigns every order to rider types,
enforces aggregate order-volume capacity, rider availability, and a fractional
rider-use link, and minimizes fixed rider cost. It deliberately omits route
distance and variable distance cost, integral route construction,
pickup-delivery sequencing, preparation/readiness times, and delivery
deadlines. Consequently, `F_i` is an optimistic theoretical lower bound on
fleet cost, not a claimed attainable route cost. The feasible singleton value
`B_i` supplies the opposite, conservative anchor. Together they bracket the
cost reduction from a known feasible construction toward an optimistic fleet
floor, while the per-instance clamp prevents either unusually weak solutions
or solutions approaching the relaxation from dominating the aggregate. The
scale was checked with the singleton baseline, invalid/no-op submissions, and
the packaged bundling heuristic across all private instances; these approaches
exercise feasibility failure, unbundled routing, and bundled routing rather
than calibrating the constants to one solver alone.

Two complete calibration passes over the retained 8-instance suite measured a score spread
of `0.00019919396225509534`; this measured spread is the configured regrade
tolerance. The hidden JSON files are frozen
official OGC 2024 instances and reproducible deadline-tightened derivatives
selected by measured code1-to-LP optimality gap;
their sizes, rider fleets, distances, deadlines, and
`time_out_sec` values are versioned with the verifier.

## Calibration evidence

The public baseline implementation is `/app/starter.py` in the agent image;
trusted calibration records and regeneration code are kept with the verifier.

## Package layout

- `environment/`: the planning data available to the agent along with sample instances with code to understand how to load and score instances.
- `tests/`: hidden instances and the isolated verifier
- `evidence/`: reviewer-only calibration measurements and anchor metadata.
- `solution/`: the OR-Tools-based candidate solver and its `solve.sh` launcher.

The verifier environment has no network access. Candidate-caused overflow or infeasible solution is scored with reward `0`.

## Relevant Experience

Combinatorial optimization, integer programming, last mile delivery routing, heterogeneous rider assignment, meeting SLAs for production, OR-TOOLS CPSAT in practice.
