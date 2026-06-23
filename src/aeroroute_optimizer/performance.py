"""Provider-neutral aircraft performance boundary and deterministic profiles."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Protocol


class AircraftPerformancePort(Protocol):
    def supports(self, aircraft_type: str) -> bool: ...

    def cruise_tas_mps(
        self, aircraft_type: str, altitude_m: float, mass_kg: float
    ) -> float: ...

    def fuel_flow_kg_s(
        self,
        aircraft_type: str,
        altitude_m: float,
        tas_mps: float,
        mass_kg: float,
    ) -> float: ...


@dataclass(frozen=True, slots=True)
class AircraftProfile:
    aircraft_type: str
    reference_tas_mps: float
    reference_fuel_flow_kg_s: float
    minimum_mass_kg: float
    maximum_mass_kg: float
    minimum_altitude_m: float
    maximum_altitude_m: float


@dataclass(frozen=True, slots=True)
class SegmentEstimate:
    airborne_time_s: float
    cruise_fuel_kg: float
    climb_descent_fuel_kg: float

    @property
    def total_fuel_kg(self) -> float:
        return self.cruise_fuel_kg + self.climb_descent_fuel_kg


class CuratedPerformance:
    """Transparent, non-operational estimates for deterministic development."""

    _profiles = {
        "A320": AircraftProfile(
            "A320", 230.0, 0.68, 45_000, 77_000, 8_000, 12_500
        ),
        "B738": AircraftProfile(
            "B738", 235.0, 0.72, 45_000, 79_000, 8_000, 12_500
        ),
    }

    def supports(self, aircraft_type: str) -> bool:
        return aircraft_type.upper() in self._profiles

    def cruise_tas_mps(
        self, aircraft_type: str, altitude_m: float, mass_kg: float
    ) -> float:
        profile = self._validated_profile(aircraft_type, altitude_m, mass_kg)
        altitude_factor = 1.0 + 0.015 * (altitude_m - 10_500) / 2_000
        mass_factor = 1.0 - 0.01 * (mass_kg - profile.minimum_mass_kg) / (
            profile.maximum_mass_kg - profile.minimum_mass_kg
        )
        return profile.reference_tas_mps * altitude_factor * mass_factor

    def fuel_flow_kg_s(
        self,
        aircraft_type: str,
        altitude_m: float,
        tas_mps: float,
        mass_kg: float,
    ) -> float:
        profile = self._validated_profile(aircraft_type, altitude_m, mass_kg)
        if not math.isfinite(tas_mps) or tas_mps <= 0:
            raise ValueError("true airspeed must be positive and finite")
        speed_factor = 1.0 + 0.3 * abs(
            tas_mps / profile.reference_tas_mps - 1.0
        )
        mass_factor = 0.9 + 0.2 * (mass_kg - profile.minimum_mass_kg) / (
            profile.maximum_mass_kg - profile.minimum_mass_kg
        )
        return profile.reference_fuel_flow_kg_s * speed_factor * mass_factor

    def _validated_profile(
        self, aircraft_type: str, altitude_m: float, mass_kg: float
    ) -> AircraftProfile:
        profile = self._profiles.get(aircraft_type.upper())
        if profile is None:
            raise ValueError(f"unsupported aircraft type: {aircraft_type}")
        if not math.isfinite(altitude_m) or not math.isfinite(mass_kg):
            raise ValueError("altitude and mass must be finite")
        if (
            not profile.minimum_altitude_m
            <= altitude_m
            <= profile.maximum_altitude_m
        ):
            raise ValueError("altitude is outside the supported profile range")
        if not profile.minimum_mass_kg <= mass_kg <= profile.maximum_mass_kg:
            raise ValueError("mass is outside the supported profile range")
        return profile


def estimate_still_air_segment(
    performance: AircraftPerformancePort,
    aircraft_type: str,
    distance_m: float,
    altitude_m: float,
    mass_kg: float,
    climb_descent_fuel_kg: float,
) -> SegmentEstimate:
    if not math.isfinite(distance_m) or distance_m <= 0:
        raise ValueError("distance must be positive and finite")
    if not math.isfinite(climb_descent_fuel_kg) or climb_descent_fuel_kg < 0:
        raise ValueError("climb/descent fuel must be finite and non-negative")
    tas_mps = performance.cruise_tas_mps(aircraft_type, altitude_m, mass_kg)
    fuel_flow_kg_s = performance.fuel_flow_kg_s(
        aircraft_type, altitude_m, tas_mps, mass_kg
    )
    airborne_time_s = distance_m / tas_mps
    return SegmentEstimate(
        airborne_time_s=airborne_time_s,
        cruise_fuel_kg=airborne_time_s * fuel_flow_kg_s,
        climb_descent_fuel_kg=climb_descent_fuel_kg,
    )
