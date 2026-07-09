"""Tiny-graph exhaustive oracle; not intended for production-size lattices."""

from time import perf_counter

from aeroroute_optimizer.problem import OptimizationProblem
from aeroroute_optimizer.solver.diagnostics import SolverDiagnostics
from aeroroute_optimizer.solver.protocol import (
    CandidateTrajectory,
    SolverResult,
    SolverSettings,
)
from aeroroute_optimizer.solver.scoring import score_breakdown


class ExhaustiveSmallGraphSolver:
    implementation = "exhaustive-small-graph"
    version = "1.0.0"

    def solve(
        self, problem: OptimizationProblem, settings: SolverSettings
    ) -> SolverResult:
        started = perf_counter()
        outgoing = problem.outgoing
        paths: list[CandidateTrajectory] = []
        expanded = generated = 0
        exhausted = False

        def visit(
            path: tuple[str, ...], distance: float, time_s: float, fuel: float
        ) -> None:
            nonlocal expanded, generated, exhausted
            if expanded >= settings.max_expanded_labels:
                exhausted = True
                return
            expanded += 1
            if path[-1] == problem.destination_id:
                breakdown = score_breakdown(problem, distance, time_s, fuel)
                paths.append(
                    CandidateTrajectory(
                        path,
                        distance,
                        time_s,
                        fuel,
                        breakdown.total_score,
                        breakdown,
                    )
                )
                return
            for edge in outgoing.get(path[-1], ()):
                generated += 1
                visit(
                    path + (edge.target_id,),
                    distance + edge.distance_m,
                    time_s + edge.time_s,
                    fuel + edge.fuel_kg,
                )

        visit((problem.origin_id,), 0.0, 0.0, 0.0)
        paths.sort(
            key=lambda candidate: (
                candidate.score,
                candidate.fuel_kg,
                candidate.time_s,
                candidate.path,
            )
        )
        status = (
            "infeasible"
            if not paths
            else "feasible_budget_limited"
            if exhausted
            else "optimal"
        )
        diagnostics = SolverDiagnostics(
            self.implementation,
            self.version,
            "budget_exhausted"
            if exhausted
            else "optimal"
            if paths
            else "no_path",
            status,
            expanded,
            0,
            generated,
            round((perf_counter() - started) * 1000),
        )
        return SolverResult(
            status, paths[0] if paths else None, tuple(paths[1:3]), diagnostics
        )
