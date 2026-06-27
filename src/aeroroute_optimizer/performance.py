"""Provider-neutral aircraft performance boundary and deterministic profiles."""

from __future__ import annotations

import math
from dataclasses import dataclass
from importlib import import_module
from importlib.metadata import version
from typing import Protocol, cast

from aeroroute_optimizer.units import m_to_ft, mps_to_kt


@dataclass(frozen=True, slots=True)
class PerformanceProvenance:
    provider: str
    version: str


class AircraftPerformancePort(Protocol):
    @property
    def provenance(self) -> PerformanceProvenance: ...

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
class AircraftMassAssumptions:
    empty_and_payload_mass_kg: float
    reserve_mass_kg: float
    initial_trip_fuel_kg: float


@dataclass(frozen=True, slots=True)
class SegmentEstimate:
    airborne_time_s: float
    cruise_fuel_kg: float
    climb_descent_fuel_kg: float

    @property
    def total_fuel_kg(self) -> float:
        return self.cruise_fuel_kg + self.climb_descent_fuel_kg


@dataclass(frozen=True, slots=True)
class TerminalPhaseEstimate:
    climb_distance_m: float
    climb_time_s: float
    climb_fuel_kg: float
    descent_distance_m: float
    descent_time_s: float
    descent_fuel_kg: float

    @property
    def total_distance_m(self) -> float:
        return self.climb_distance_m + self.descent_distance_m

    @property
    def total_time_s(self) -> float:
        return self.climb_time_s + self.descent_time_s

    @property
    def total_fuel_kg(self) -> float:
        return self.climb_fuel_kg + self.descent_fuel_kg


class CuratedPerformance:
    """Transparent, non-operational estimates for deterministic development."""

    _profiles = {
        "A320": AircraftProfile(
            "A320", 230.0, 0.68, 45_000, 77_000, 8_000, 12_500
        ),
        "B738": AircraftProfile(
            "B738", 235.0, 0.72, 45_000, 79_000, 8_000, 12_500
        ),
        "B77W": AircraftProfile(
            "B77W", 250.0, 2.45, 180_000, 351_000, 8_000, 13_000
        ),
        "B788": AircraftProfile(
            "B788", 250.0, 1.85, 120_000, 228_000, 8_000, 13_000
        ),
        "A359": AircraftProfile(
            "A359", 250.0, 1.95, 140_000, 280_000, 8_000, 13_000
        ),
        "A388": AircraftProfile(
            "A388", 255.0, 3.20, 260_000, 575_000, 8_000, 13_000
        ),
    }

    @property
    def provenance(self) -> PerformanceProvenance:
        return PerformanceProvenance("curated", "0.2.0")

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


_MASS_ASSUMPTIONS = {
    "A320": AircraftMassAssumptions(50_000, 3_000, 7_000),
    "B738": AircraftMassAssumptions(50_000, 3_000, 7_000),
    "B77W": AircraftMassAssumptions(210_000, 10_000, 30_000),
    "B788": AircraftMassAssumptions(150_000, 8_000, 25_000),
    "A359": AircraftMassAssumptions(180_000, 9_000, 28_000),
    "A388": AircraftMassAssumptions(300_000, 12_000, 40_000),
}


def aircraft_mass_assumptions(
    aircraft_type: str,
) -> AircraftMassAssumptions:
    try:
        return _MASS_ASSUMPTIONS[aircraft_type.upper()]
    except KeyError as error:
        raise ValueError(
            f"unsupported aircraft type: {aircraft_type}"
        ) from error


class _OpenAPFuelFlow(Protocol):
    def enroute(
        self, mass: float, tas: float, alt: float, **kwargs: object
    ) -> float: ...


class _OpenAPFuelFlowFactory(Protocol):
    def __call__(self, aircraft_type: str) -> _OpenAPFuelFlow: ...


class OpenAPPerformance:
    """OpenAP fuel-flow adapter with curated cruise-speed assumptions."""

    def __init__(
        self,
        fuel_flow_factory: _OpenAPFuelFlowFactory | None = None,
        package_version: str | None = None,
    ) -> None:
        if fuel_flow_factory is None:
            module = import_module("openap")
            fuel_flow_factory = cast(
                _OpenAPFuelFlowFactory, getattr(module, "FuelFlow")
            )
        self._factory = fuel_flow_factory
        self._version = package_version or version("openap")
        self._models: dict[str, _OpenAPFuelFlow] = {}
        self._reference = CuratedPerformance()

    @property
    def provenance(self) -> PerformanceProvenance:
        return PerformanceProvenance("openap", self._version)

    def supports(self, aircraft_type: str) -> bool:
        normalized = aircraft_type.upper()
        if not self._reference.supports(normalized):
            return False
        try:
            self._model(normalized)
        except (KeyError, RuntimeError, TypeError, ValueError):
            return False
        return True

    def cruise_tas_mps(
        self, aircraft_type: str, altitude_m: float, mass_kg: float
    ) -> float:
        self._model(aircraft_type)
        return self._reference.cruise_tas_mps(
            aircraft_type, altitude_m, mass_kg
        )

    def fuel_flow_kg_s(
        self,
        aircraft_type: str,
        altitude_m: float,
        tas_mps: float,
        mass_kg: float,
    ) -> float:
        self._reference._validated_profile(
            aircraft_type, altitude_m, mass_kg
        )
        if not math.isfinite(tas_mps) or tas_mps <= 0:
            raise ValueError("true airspeed must be positive and finite")
        flow = self._model(aircraft_type).enroute(
            mass=mass_kg,
            tas=mps_to_kt(tas_mps),
            alt=m_to_ft(altitude_m),
            limit=True,
        )
        if not math.isfinite(flow) or flow <= 0:
            raise ValueError("OpenAP returned an invalid fuel flow")
        return flow

    def _model(self, aircraft_type: str) -> _OpenAPFuelFlow:
        normalized = aircraft_type.upper()
        if not self._reference.supports(normalized):
            raise ValueError(f"unsupported aircraft type: {aircraft_type}")
        if normalized not in self._models:
            self._models[normalized] = self._factory(normalized)
        return self._models[normalized]


def estimate_fixed_terminal_phases(
    performance: AircraftPerformancePort,
    aircraft_type: str,
    cruise_altitude_m: float,
    mass_kg: float,
) -> TerminalPhaseEstimate:
    """Estimate terminal phases using explicit fixed-duration assumptions."""
    tas_mps = performance.cruise_tas_mps(
        aircraft_type, cruise_altitude_m, mass_kg
    )
    cruise_flow = performance.fuel_flow_kg_s(
        aircraft_type, cruise_altitude_m, tas_mps, mass_kg
    )
    climb_time_s = 1_200.0
    descent_time_s = 900.0
    return TerminalPhaseEstimate(
        climb_distance_m=150_000.0,
        climb_time_s=climb_time_s,
        climb_fuel_kg=climb_time_s * cruise_flow * 1.15,
        descent_distance_m=120_000.0,
        descent_time_s=descent_time_s,
        descent_fuel_kg=descent_time_s * cruise_flow * 0.45,
    )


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
