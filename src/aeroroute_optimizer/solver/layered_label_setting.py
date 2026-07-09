"""Deterministic layered label-setting solver for bounded DAGs."""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter

from aeroroute_optimizer.alternatives import select_diverse_alternatives
from aeroroute_optimizer.problem import OptimizationProblem
from aeroroute_optimizer.solver.diagnostics import SolverDiagnostics
from aeroroute_optimizer.solver.protocol import (
    CandidateTrajectory,
    SolverResult,
    SolverSettings,
)
from aeroroute_optimizer.solver.scoring import score, score_breakdown


@dataclass(frozen=True, slots=True)
class _Label:
    path: tuple[str, ...]
    distance_m: float
    time_s: float
    fuel_kg: float

    def candidate(self, problem: OptimizationProblem) -> CandidateTrajectory:
        breakdown = score_breakdown(
            problem, self.distance_m, self.time_s, self.fuel_kg
        )
        return CandidateTrajectory(
            self.path,
            self.distance_m,
            self.time_s,
            self.fuel_kg,
            breakdown.total_score,
            breakdown,
        )


class LayeredLabelSettingSolver:
    implementation = "layered-label-setting"
    version = "1.0.0"

    def solve(
        self, problem: OptimizationProblem, settings: SolverSettings
    ) -> SolverResult:
        started = perf_counter()
        # problem.outgoing rebuilds and re-sorts the entire adjacency map on
        # every access; it's a plain @property (the frozen+slots dataclass
        # can't use functools.cached_property), so compute it once here
        # rather than once per label expansion.
        outgoing = problem.outgoing
        labels: dict[str, list[_Label]] = {
            problem.origin_id: [_Label((problem.origin_id,), 0.0, 0.0, 0.0)]
        }
        expanded = pruned = generated = 0
        termination = "optimal"
        for node in sorted(
            problem.nodes, key=lambda item: (item.layer, item.identifier)
        ):
            for label in tuple(labels.get(node.identifier, ())):
                if (
                    expanded >= settings.max_expanded_labels
                    or perf_counter() - started >= settings.max_wall_time_s
                ):
                    termination = "budget_exhausted"
                    break
                expanded += 1
                for edge in outgoing.get(node.identifier, ()):
                    generated += 1
                    next_label = _Label(
                        label.path + (edge.target_id,),
                        label.distance_m + edge.distance_m,
                        label.time_s + edge.time_s,
                        label.fuel_kg + edge.fuel_kg,
                    )
                    bucket = labels.setdefault(edge.target_id, [])
                    if any(
                        _dominates(existing, next_label) for existing in bucket
                    ):
                        pruned += 1
                        continue
                    bucket[:] = [
                        existing
                        for existing in bucket
                        if not _dominates(next_label, existing)
                    ]
                    bucket.append(next_label)
                    bucket.sort(
                        key=lambda candidate: _label_key(problem, candidate)
                    )
                    if len(bucket) > settings.max_labels_per_state:
                        bucket.pop()
                        pruned += 1
            if termination == "budget_exhausted":
                break
        candidates = sorted(
            (
                label.candidate(problem)
                for label in labels.get(problem.destination_id, ())
            ),
            key=_candidate_key,
        )
        if not candidates:
            status = "infeasible"
        elif termination == "budget_exhausted":
            status = "feasible_budget_limited"
        else:
            status = "optimal"
        diagnostics = SolverDiagnostics(
            self.implementation,
            self.version,
            termination if candidates else "no_path",
            status,
            expanded,
            pruned,
            generated,
            round((perf_counter() - started) * 1000),
        )
        winner = candidates[0] if candidates else None
        alternatives = (
            select_diverse_alternatives(problem, tuple(candidates[1:]), limit=2)
            if winner
            else ()
        )
        return SolverResult(status, winner, alternatives, diagnostics)


def _dominates(left: _Label, right: _Label) -> bool:
    # Score is a non-negative-weighted sum of fuel_delta, time_delta, and
    # route_extension (solver/scoring.py), and route_extension is
    # max(0, distance - baseline) / baseline -- monotonically non-decreasing
    # in distance. So a label can only be safely pruned as dominated if it is
    # no worse on distance too, not just time and fuel: a shorter-but-
    # slightly-slower-or-thirstier label can still win on total score once
    # the (small, but nonzero) extension weight is counted, and a two-
    # criteria check would prune it incorrectly.
    return (
        left.distance_m <= right.distance_m
        and left.time_s <= right.time_s
        and left.fuel_kg <= right.fuel_kg
        and (
            left.distance_m < right.distance_m
            or left.time_s < right.time_s
            or left.fuel_kg < right.fuel_kg
        )
    )


def _label_key(
    problem: OptimizationProblem, label: _Label
) -> tuple[float, float, float, tuple[str, ...]]:
    return (
        score(problem, label.distance_m, label.time_s, label.fuel_kg),
        label.fuel_kg,
        label.time_s,
        label.path,
    )


def _candidate_key(
    candidate: CandidateTrajectory,
) -> tuple[float, float, float, tuple[str, ...]]:
    return candidate.score, candidate.fuel_kg, candidate.time_s, candidate.path
