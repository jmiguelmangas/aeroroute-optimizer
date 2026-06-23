"""Bounded deterministic mass/fuel fixed-point iteration."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FuelIterationResult:
    trip_fuel_kg: float
    initial_mass_kg: float
    iterations: int
    converged: bool
    warning_code: str | None


def iterate_trip_fuel(
    empty_and_payload_mass_kg: float,
    initial_trip_fuel_kg: float,
    evaluate_trip_fuel: Callable[[float], float],
    max_iterations: int = 3,
    relative_tolerance: float = 0.01,
) -> FuelIterationResult:
    """Solve the mass/fuel dependency without treating reserves as trip fuel."""
    if (
        not math.isfinite(empty_and_payload_mass_kg)
        or empty_and_payload_mass_kg <= 0
    ):
        raise ValueError("empty and payload mass must be positive and finite")
    if not math.isfinite(initial_trip_fuel_kg) or initial_trip_fuel_kg < 0:
        raise ValueError("initial trip fuel must be finite and non-negative")
    if max_iterations < 1 or not 0 < relative_tolerance < 1:
        raise ValueError("iteration limits are invalid")
    fuel = initial_trip_fuel_kg
    for iteration in range(1, max_iterations + 1):
        mass = empty_and_payload_mass_kg + fuel
        updated_fuel = evaluate_trip_fuel(mass)
        if not math.isfinite(updated_fuel) or updated_fuel < 0:
            raise ValueError("fuel evaluator returned an invalid value")
        difference = abs(updated_fuel - fuel)
        scale = max(fuel, 1.0)
        if difference / scale < relative_tolerance:
            return FuelIterationResult(
                updated_fuel,
                empty_and_payload_mass_kg + updated_fuel,
                iteration,
                True,
                None,
            )
        fuel = updated_fuel
    return FuelIterationResult(
        fuel,
        empty_and_payload_mass_kg + fuel,
        max_iterations,
        False,
        "fuel_not_converged",
    )
