import time

import numpy as np
from ortools.sat.python import cp_model


RIDER_INDEX = {"WALK": 0, "BIKE": 1, "CAR": 2}


class ORTOOLS_SOLVER:
    def __init__(
        self,
        initial_sol,
        helper_matrix,
        riders_available,
        bundle_costs,
        bundle_riders,
        timelimit,
        heur_time,
        verbose,
    ):
        self.verbose = verbose
        self.timelimit = max(float(timelimit), 0.1)
        self.initial_sol = initial_sol
        self.helper_matrix = helper_matrix
        self.riders_available = riders_available
        self.bundle_costs = bundle_costs
        self.bundle_riders = bundle_riders
        self.n = len(bundle_costs)
        self.K = len(helper_matrix)

        self.model = cp_model.CpModel()
        self.prepare()

    def prepare(self):
        start_time = time.time()

        self.x = [self.model.new_bool_var(f"x_{i}") for i in range(self.n)]

        for i, selected in enumerate(self.initial_sol):
            if selected:
                self.model.add_hint(self.x[i], 1)

        scaled_costs = np.rint(self.bundle_costs * 100).astype(np.int64)
        self.model.minimize(
            sum(int(scaled_costs[i]) * self.x[i] for i in range(self.n))
        )

        for idx, order_bundles in enumerate(self.helper_matrix):
            if order_bundles:
                self.model.add(sum(self.x[i] for i in order_bundles) >= 1)

        for rider_type, rider_index in RIDER_INDEX.items():
            selected = [
                self.x[i]
                for i in range(self.n)
                if int(self.bundle_riders[i]) == rider_index
            ]
            if selected:
                self.model.add(
                    sum(selected)
                    <= int(self.riders_available[rider_index])
                )

        setup_time = time.time() - start_time
        remaining_time = max(self.timelimit - setup_time, 0.1)

        self.solver = cp_model.CpSolver()
        self.solver.parameters.max_time_in_seconds = remaining_time
        # The verifier allocates one CPU; avoid oversubscribing it.
        self.solver.parameters.num_search_workers = 1
        self.solver.parameters.random_seed = 42
        self.solver.parameters.log_search_progress = self.verbose == 2

    def solve(self):
        status = self.solver.solve(self.model)

        if status in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            solution = np.array(
                [self.solver.value(self.x[i]) > 0.5 for i in range(self.n)],
                dtype=bool,
            )
            objective = self.solver.objective_value / 100.0
        else:
            if self.verbose:
                print("OR-Tools found no feasible solution; using initial solution")
            solution = np.array(self.initial_sol, dtype=bool)
            objective = float(
                sum(
                    self.bundle_costs[i]
                    for i in range(self.n)
                    if solution[i]
                )
            )

        if self.verbose:
            print(f"OR-Tools status: {self.solver.status_name(status)}")

        return solution, objective


def ortools_sol_to_answer(ortools_sol, bundle_vectors, dist_mat, riders):
    K = dist_mat.shape[0] // 2
    set_cover_sol = [
        [bundle_vectors[i][0], bundle_vectors[i][2], bundle_vectors[i][3]]
        for i in np.nonzero(ortools_sol)[0]
    ]

    cnt = np.zeros(K, dtype=int)
    for rider_type, source, dest in set_cover_sol:
        for order_id in source:
            cnt[order_id] += 1

    order_pool = np.array([i for i, count in enumerate(cnt) if count > 1])
    np.random.shuffle(order_pool)

    for order in order_pool:
        best_cost = np.inf
        where_to_keep = 0

        for bundle_id, bundle in enumerate(set_cover_sol):
            rider_type, source, dest = bundle
            if order not in source:
                continue

            _, fixed_cost, var_cost = riders[rider_type].extract()[1]
            n = len(source)

            if n == 1:
                dist_incremental = dist_mat[order, order + K]
                cost_incremental = fixed_cost + dist_incremental / 100 * var_cost

            elif source[n - 1] == order and dest[0] == order:
                bef, aft = source[n - 2], dest[1] + K
                dist_incremental = (
                    dist_mat[bef, order]
                    + dist_mat[order, order + K]
                    + dist_mat[order + K, aft]
                    - dist_mat[bef, aft]
                )
                cost_incremental = dist_incremental / 100 * var_cost

            else:
                dist_incremental = 0
                i = source.index(order)
                if i == 0:
                    dist_incremental += dist_mat[source[i], source[i + 1]]
                elif i == n - 1:
                    dist_incremental += (
                        dist_mat[source[i - 1], source[i]]
                        + dist_mat[source[i], dest[0] + K]
                        - dist_mat[source[i - 1], dest[0] + K]
                    )
                else:
                    dist_incremental += (
                        dist_mat[source[i - 1], source[i]]
                        + dist_mat[source[i], source[i + 1]]
                        - dist_mat[source[i - 1], source[i + 1]]
                    )

                i = dest.index(order)
                if i == n - 1:
                    dist_incremental += dist_mat[dest[i - 1], dest[i]]
                elif i == 0:
                    dist_incremental += (
                        dist_mat[source[n - 1], dest[i] + K]
                        + dist_mat[dest[i] + K, dest[i + 1] + K]
                        - dist_mat[source[n - 1], dest[i + 1] + K]
                    )
                else:
                    dist_incremental += (
                        dist_mat[dest[i - 1] + K, dest[i] + K]
                        + dist_mat[dest[i] + K, dest[i + 1] + K]
                        - dist_mat[dest[i - 1] + K, dest[i + 1] + K]
                    )

                cost_incremental = dist_incremental / 100 * var_cost

            if cost_incremental < best_cost:
                best_cost = cost_incremental
                where_to_keep = bundle_id

        for bundle_id, bundle in enumerate(set_cover_sol):
            rider_type, source, dest = bundle
            if order not in source or where_to_keep == bundle_id:
                continue
            source.remove(order)
            dest.remove(order)
            set_cover_sol[bundle_id] = [rider_type, source, dest]

    best_sol = []
    for rider_type, source, dest in set_cover_sol:
        if source:
            best_sol.append([rider_type, source, dest])
    return best_sol


def solveSP(
    initial_sol,
    constraint_helper,
    riders_available,
    bundle_vectors,
    timelimit,
    verbose,
    dist_mat,
    riders,
    heur_time,
):
    K = len(dist_mat) // 2
    initial_selected = np.zeros(len(bundle_vectors), dtype=bool)
    initial_selected[initial_sol] = True

    bundle_costs = np.array([bundle[1] for bundle in bundle_vectors])
    bundle_riders = np.array([
        RIDER_INDEX[bundle[0]] for bundle in bundle_vectors
    ])
    riders_available_processed = {
        RIDER_INDEX[rider_type]: available
        for rider_type, available in riders_available.items()
    }

    solver = ORTOOLS_SOLVER(
        initial_selected,
        constraint_helper,
        riders_available_processed,
        bundle_costs,
        bundle_riders,
        timelimit,
        heur_time,
        verbose,
    )
    ortools_sol, objective = solver.solve()

    best_sol = ortools_sol_to_answer(
        ortools_sol, bundle_vectors, dist_mat, riders
    )

    sol_edge = np.zeros((2 * K, 2 * K), dtype=int)
    sol_rider = np.zeros(K, dtype=int)

    for rider_type, source, dest in best_sol:
        n = len(source)
        if n:
            for i in range(n - 1):
                sol_edge[source[i], source[i + 1]] = 1
            sol_edge[source[n - 1], dest[0] + K] = 1
            for i in range(n - 1):
                sol_edge[dest[i] + K, dest[i + 1] + K] = 1
            for order_id in source:
                sol_rider[order_id] = RIDER_INDEX[rider_type]

    return best_sol, sol_edge, sol_rider, bundle_vectors, objective
