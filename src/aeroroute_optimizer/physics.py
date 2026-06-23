"""Wind conversion and projection mathematics."""

from __future__ import annotations

import math

from aeroroute_optimizer.models import WindVector


def wind_from_direction(
    direction_from_deg: float, speed_mps: float
) -> WindVector:
    if not math.isfinite(direction_from_deg) or not math.isfinite(speed_mps):
        raise ValueError("wind direction and speed must be finite")
    if speed_mps < 0:
        raise ValueError("wind speed must not be negative")
    radians = math.radians(direction_from_deg % 360.0)
    return WindVector(
        -speed_mps * math.sin(radians), -speed_mps * math.cos(radians)
    )


def along_track_wind_mps(wind: WindVector, track_deg: float) -> float:
    if not math.isfinite(track_deg):
        raise ValueError("track must be finite")
    radians = math.radians(track_deg % 360.0)
    return wind.east_mps * math.sin(radians) + wind.north_mps * math.cos(
        radians
    )
