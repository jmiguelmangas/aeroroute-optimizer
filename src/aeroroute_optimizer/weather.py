"""Provider-neutral wind-field contracts and segment evaluation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from aeroroute_optimizer.geodesy import distance_m, initial_bearing_deg
from aeroroute_optimizer.models import GeoPoint, WindVector
from aeroroute_optimizer.performance import AircraftPerformancePort
from aeroroute_optimizer.physics import along_track_wind_mps


@dataclass(frozen=True, slots=True)
class WindSampleRequest:
    point: GeoPoint
    altitude_m: float
    at_utc: datetime


@dataclass(frozen=True, slots=True)
class WindSample:
    vector: WindVector
    source: str
    observed_at_utc: datetime
    stale: bool = False


class WindField(Protocol):
    def wind_at(self, request: WindSampleRequest) -> WindSample: ...


@dataclass(frozen=True, slots=True)
class WindAdjustedSegmentEstimate:
    distance_m: float
    true_airspeed_mps: float
    tailwind_mps: float
    ground_speed_mps: float
    time_s: float
    fuel_kg: float


def evaluate_wind_adjusted_segment(
    performance: AircraftPerformancePort,
    aircraft_type: str,
    start: GeoPoint,
    end: GeoPoint,
    altitude_m: float,
    mass_kg: float,
    wind: WindVector,
    minimum_ground_speed_mps: float = 60.0,
) -> WindAdjustedSegmentEstimate:
    distance = distance_m(start, end)
    if distance <= 0:
        raise ValueError("segment endpoints must be distinct")
    track = initial_bearing_deg(start, end)
    tas = performance.cruise_tas_mps(aircraft_type, altitude_m, mass_kg)
    tailwind = along_track_wind_mps(wind, track)
    ground_speed = tas + tailwind
    if ground_speed < minimum_ground_speed_mps:
        raise ValueError(
            "wind-adjusted ground speed is below the safe lower bound"
        )
    time_s = distance / ground_speed
    fuel_kg = time_s * performance.fuel_flow_kg_s(
        aircraft_type, altitude_m, tas, mass_kg
    )
    return WindAdjustedSegmentEstimate(
        distance, tas, tailwind, ground_speed, time_s, fuel_kg
    )
