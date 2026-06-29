"""Transparent, non-operational fuel planning arithmetic."""

from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FuelPolicy:
    """Configurable subset of the EASA planning structure used by the MVP."""

    identifier: str = "easa_simplified_v1"
    contingency_percent: float = 5.0
    final_reserve_minutes: float = 30.0

    def __post_init__(self) -> None:
        _require_finite_non_negative(
            "contingency percent", self.contingency_percent
        )
        _require_finite_non_negative(
            "final reserve minutes", self.final_reserve_minutes
        )
        if self.contingency_percent > 100.0:
            raise ValueError("contingency percent cannot exceed 100")


@dataclass(frozen=True, slots=True)
class FuelPlan:
    policy_identifier: str
    taxi_fuel_kg: float
    trip_fuel_kg: float
    contingency_fuel_kg: float
    alternate_fuel_kg: float
    final_reserve_fuel_kg: float
    extra_fuel_kg: float
    block_fuel_kg: float
    takeoff_fuel_kg: float
    estimated_landing_fuel_kg: float
    estimated_alternate_arrival_fuel_kg: float
    ramp_mass_kg: float
    takeoff_mass_kg: float
    estimated_landing_mass_kg: float
    operationally_approved: bool = False


@dataclass(frozen=True, slots=True)
class FuelPlanningAssumptions:
    operating_empty_mass_kg: float
    taxi_fuel_kg: float
    holding_fuel_flow_kg_s: float
    minimum_runway_length_ft: float


_PLANNING_ASSUMPTIONS = {
    "A320": FuelPlanningAssumptions(42_000.0, 250.0, 0.45, 7_000.0),
    "B738": FuelPlanningAssumptions(41_500.0, 270.0, 0.48, 7_000.0),
    "B77W": FuelPlanningAssumptions(168_000.0, 800.0, 1.55, 9_500.0),
    "B788": FuelPlanningAssumptions(120_000.0, 650.0, 1.20, 8_500.0),
    "A359": FuelPlanningAssumptions(142_000.0, 700.0, 1.30, 8_500.0),
    "A388": FuelPlanningAssumptions(277_000.0, 1_100.0, 2.10, 9_500.0),
}


def fuel_planning_assumptions(
    aircraft_type: str,
) -> FuelPlanningAssumptions:
    try:
        return _PLANNING_ASSUMPTIONS[aircraft_type.upper()]
    except KeyError as error:
        raise ValueError(
            f"unsupported aircraft type: {aircraft_type}"
        ) from error


def build_fuel_plan(
    *,
    empty_and_payload_mass_kg: float,
    trip_fuel_kg: float,
    alternate_fuel_kg: float,
    holding_fuel_flow_kg_s: float,
    taxi_fuel_kg: float,
    extra_fuel_kg: float = 0.0,
    policy: FuelPolicy | None = None,
) -> FuelPlan:
    """Calculate a reproducible educational fuel plan.

    Contingency is applied to modeled trip fuel. Final reserve is the supplied
    holding flow multiplied by the policy duration. No dispatch minima,
    commander discretion, MEL/CDL, NOTAM or ETOPS/EDTO logic is implied.
    """

    values = {
        "empty and payload mass": empty_and_payload_mass_kg,
        "trip fuel": trip_fuel_kg,
        "alternate fuel": alternate_fuel_kg,
        "holding fuel flow": holding_fuel_flow_kg_s,
        "taxi fuel": taxi_fuel_kg,
        "extra fuel": extra_fuel_kg,
    }
    for name, value in values.items():
        _require_finite_non_negative(name, value)
    if empty_and_payload_mass_kg <= 0.0:
        raise ValueError("empty and payload mass must be positive")

    selected_policy = policy or FuelPolicy()
    contingency = trip_fuel_kg * (
        selected_policy.contingency_percent / 100.0
    )
    final_reserve = (
        holding_fuel_flow_kg_s
        * selected_policy.final_reserve_minutes
        * 60.0
    )
    takeoff_fuel = (
        trip_fuel_kg
        + contingency
        + alternate_fuel_kg
        + final_reserve
        + extra_fuel_kg
    )
    block_fuel = taxi_fuel_kg + takeoff_fuel
    landing_fuel = takeoff_fuel - trip_fuel_kg
    alternate_arrival_fuel = landing_fuel - alternate_fuel_kg
    ramp_mass = empty_and_payload_mass_kg + block_fuel
    takeoff_mass = ramp_mass - taxi_fuel_kg
    landing_mass = takeoff_mass - trip_fuel_kg

    return FuelPlan(
        policy_identifier=selected_policy.identifier,
        taxi_fuel_kg=taxi_fuel_kg,
        trip_fuel_kg=trip_fuel_kg,
        contingency_fuel_kg=contingency,
        alternate_fuel_kg=alternate_fuel_kg,
        final_reserve_fuel_kg=final_reserve,
        extra_fuel_kg=extra_fuel_kg,
        block_fuel_kg=block_fuel,
        takeoff_fuel_kg=takeoff_fuel,
        estimated_landing_fuel_kg=landing_fuel,
        estimated_alternate_arrival_fuel_kg=alternate_arrival_fuel,
        ramp_mass_kg=ramp_mass,
        takeoff_mass_kg=takeoff_mass,
        estimated_landing_mass_kg=landing_mass,
    )


def _require_finite_non_negative(name: str, value: float) -> None:
    if not math.isfinite(value) or value < 0.0:
        raise ValueError(f"{name} must be finite and non-negative")
