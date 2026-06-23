"""Deterministic diversity selection for solver alternatives."""

from __future__ import annotations

from aeroroute_optimizer.problem import OptimizationProblem
from aeroroute_optimizer.solver.protocol import CandidateTrajectory


def select_diverse_alternatives(
    problem: OptimizationProblem,
    candidates: tuple[CandidateTrajectory, ...],
    limit: int = 2,
) -> tuple[CandidateTrajectory, ...]:
    """Prefer candidates with a distinct lateral side or level strategy."""
    if limit < 1:
        return ()
    selected: list[CandidateTrajectory] = []
    selected_signatures: set[tuple[int, tuple[float, ...]]] = set()
    for candidate in sorted(
        candidates,
        key=lambda value: (
            value.score,
            value.fuel_kg,
            value.time_s,
            value.path,
        ),
    ):
        signature = _signature(problem, candidate)
        if signature in selected_signatures:
            continue
        selected.append(candidate)
        selected_signatures.add(signature)
        if len(selected) == limit:
            break
    return tuple(selected)


def _signature(
    problem: OptimizationProblem,
    candidate: CandidateTrajectory,
) -> tuple[int, tuple[float, ...]]:
    nodes = problem.nodes_by_id
    offsets = tuple(nodes[node_id].offset_m for node_id in candidate.path)
    altitudes = tuple(nodes[node_id].altitude_m for node_id in candidate.path)
    dominant_side = (max(offsets) > 0) - (min(offsets) < 0)
    return dominant_side, altitudes
