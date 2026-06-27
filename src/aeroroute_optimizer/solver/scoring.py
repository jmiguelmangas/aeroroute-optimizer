"""Transparent normalized objective scoring."""

from dataclasses import dataclass

from aeroroute_optimizer.models import OptimizationProfile
from aeroroute_optimizer.problem import OptimizationProblem


@dataclass(frozen=True, slots=True)
class ObjectiveBreakdown:
    fuel_delta: float
    time_delta: float
    route_extension: float
    fuel_weight: float
    time_weight: float
    extension_weight: float
    fuel_component: float
    time_component: float
    extension_component: float

    @property
    def total_score(self) -> float:
        return (
            self.fuel_component
            + self.time_component
            + self.extension_component
        )


def score(
    problem: OptimizationProblem,
    distance_m: float,
    time_s: float,
    fuel_kg: float,
) -> float:
    return score_breakdown(problem, distance_m, time_s, fuel_kg).total_score


def score_breakdown(
    problem: OptimizationProblem,
    distance_m: float,
    time_s: float,
    fuel_kg: float,
) -> ObjectiveBreakdown:
    fuel_delta = (fuel_kg - problem.baseline_fuel_kg) / problem.baseline_fuel_kg
    time_delta = (time_s - problem.baseline_time_s) / problem.baseline_time_s
    extension = (
        max(0.0, distance_m - problem.baseline_distance_m)
        / problem.baseline_distance_m
    )
    weights = {
        OptimizationProfile.MINIMUM_FUEL: (0.80, 0.15, 0.05),
        OptimizationProfile.MINIMUM_TIME: (0.15, 0.80, 0.05),
        OptimizationProfile.BALANCED: (0.55, 0.40, 0.05),
    }[problem.profile]
    return ObjectiveBreakdown(
        fuel_delta=fuel_delta,
        time_delta=time_delta,
        route_extension=extension,
        fuel_weight=weights[0],
        time_weight=weights[1],
        extension_weight=weights[2],
        fuel_component=weights[0] * fuel_delta,
        time_component=weights[1] * time_delta,
        extension_component=weights[2] * extension,
    )
