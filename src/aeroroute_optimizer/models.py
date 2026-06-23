"""Immutable value objects used by the deterministic core."""

from __future__ import annotations

import math
from dataclasses import dataclass
from enum import StrEnum


def normalize_longitude(longitude_deg: float) -> float:
    if not math.isfinite(longitude_deg):
        raise ValueError("longitude must be finite")
    normalized = (longitude_deg + 180.0) % 360.0 - 180.0
    return 180.0 if normalized == -180.0 and longitude_deg > 0 else normalized


@dataclass(frozen=True, slots=True)
class GeoPoint:
    latitude_deg: float
    longitude_deg: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.latitude_deg) or not math.isfinite(
            self.longitude_deg
        ):
            raise ValueError("coordinates must be finite")
        if not -90.0 <= self.latitude_deg <= 90.0:
            raise ValueError("latitude must be between -90 and 90 degrees")
        object.__setattr__(
            self, "longitude_deg", normalize_longitude(self.longitude_deg)
        )


@dataclass(frozen=True, slots=True)
class WindVector:
    east_mps: float
    north_mps: float

    def __post_init__(self) -> None:
        if not math.isfinite(self.east_mps) or not math.isfinite(
            self.north_mps
        ):
            raise ValueError("wind components must be finite")


class OptimizationProfile(StrEnum):
    MINIMUM_FUEL = "minimum_fuel"
    MINIMUM_TIME = "minimum_time"
    BALANCED = "balanced"
