"""WGS84 geodesic operations and deterministic baseline sampling."""

from __future__ import annotations

from geographiclib.geodesic import Geodesic

from aeroroute_optimizer.models import GeoPoint


def distance_m(start: GeoPoint, end: GeoPoint) -> float:
    result = Geodesic.WGS84.Inverse(
        start.latitude_deg,
        start.longitude_deg,
        end.latitude_deg,
        end.longitude_deg,
    )
    return float(result["s12"])


def initial_bearing_deg(start: GeoPoint, end: GeoPoint) -> float:
    result = Geodesic.WGS84.Inverse(
        start.latitude_deg,
        start.longitude_deg,
        end.latitude_deg,
        end.longitude_deg,
    )
    return float(result["azi1"] % 360.0)


def sample_baseline(
    start: GeoPoint, end: GeoPoint, segments: int
) -> tuple[GeoPoint, ...]:
    if segments < 1:
        raise ValueError("segments must be at least one")
    line = Geodesic.WGS84.InverseLine(
        start.latitude_deg,
        start.longitude_deg,
        end.latitude_deg,
        end.longitude_deg,
    )
    points = [start]
    for index in range(1, segments):
        position = line.Position(index * line.s13 / segments)
        points.append(GeoPoint(position["lat2"], position["lon2"]))
    points.append(end)
    return tuple(points)
