"""Typed deterministic solver boundary."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from aeroroute_optimizer.problem import OptimizationProblem
from aeroroute_optimizer.solver.diagnostics import SolverDiagnostics
from aeroroute_optimizer.solver.scoring import ObjectiveBreakdown


@dataclass(frozen=True, slots=True)
class SolverSettings:
    max_wall_time_s: float = 3.0
    max_expanded_labels: int = 10_000
    max_labels_per_state: int = 3
    deterministic_seed: int = 0


@dataclass(frozen=True, slots=True)
class CandidateTrajectory:
    path: tuple[str, ...]
    distance_m: float
    time_s: float
    fuel_kg: float
    score: float
    objective_breakdown: ObjectiveBreakdown | None = None


@dataclass(frozen=True, slots=True)
class SolverResult:
    status: str
    winner: CandidateTrajectory | None
    alternatives: tuple[CandidateTrajectory, ...]
    diagnostics: SolverDiagnostics


class SolverPort(Protocol):
    def solve(
        self, problem: OptimizationProblem, settings: SolverSettings
    ) -> SolverResult: ...
