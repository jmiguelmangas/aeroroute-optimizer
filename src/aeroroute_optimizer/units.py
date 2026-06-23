"""SI-first aviation-unit conversion helpers."""

from __future__ import annotations

import math

METRES_PER_NAUTICAL_MILE = 1852.0
METRES_PER_FOOT = 0.3048
METRES_PER_KNOT_SECOND = 0.5144444444444445


def _finite(value: float, name: str) -> float:
    if not math.isfinite(value):
        raise ValueError(f"{name} must be finite")
    return value


def nm_to_m(value_nm: float) -> float:
    return _finite(value_nm, "nautical miles") * METRES_PER_NAUTICAL_MILE


def m_to_nm(value_m: float) -> float:
    return _finite(value_m, "metres") / METRES_PER_NAUTICAL_MILE


def ft_to_m(value_ft: float) -> float:
    return _finite(value_ft, "feet") * METRES_PER_FOOT


def m_to_ft(value_m: float) -> float:
    return _finite(value_m, "metres") / METRES_PER_FOOT


def kt_to_mps(value_kt: float) -> float:
    return _finite(value_kt, "knots") * METRES_PER_KNOT_SECOND


def mps_to_kt(value_mps: float) -> float:
    return _finite(value_mps, "metres per second") / METRES_PER_KNOT_SECOND
