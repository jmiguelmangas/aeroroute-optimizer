"""Transparent normalized objective scoring."""

from aeroroute_optimizer.models import OptimizationProfile
from aeroroute_optimizer.problem import OptimizationProblem


def score(
    problem: OptimizationProblem,
    distance_m: float,
    time_s: float,
    fuel_kg: float,
) -> float:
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
    return (
        weights[0] * fuel_delta
        + weights[1] * time_delta
        + weights[2] * extension
    )
