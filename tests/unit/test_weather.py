import pytest

from aeroroute_optimizer.models import GeoPoint, WindVector
from aeroroute_optimizer.performance import CuratedPerformance
from aeroroute_optimizer.weather import evaluate_wind_adjusted_segment


def _estimate(wind: WindVector):
    return evaluate_wind_adjusted_segment(
        CuratedPerformance(),
        "A320",
        GeoPoint(40.4722, -3.5608),
        GeoPoint(40.6413, -73.7781),
        10_500,
        65_000,
        wind,
    )


def test_eastbound_tailwind_reduces_time_against_still_air() -> None:
    still_air = _estimate(WindVector(0, 0))
    tailwind = _estimate(WindVector(0, 30))

    assert tailwind.time_s < still_air.time_s
    assert tailwind.fuel_kg < still_air.fuel_kg


def test_headwind_increases_time_against_still_air() -> None:
    still_air = _estimate(WindVector(0, 0))
    headwind = _estimate(WindVector(0, -30))

    assert headwind.time_s > still_air.time_s
    assert headwind.fuel_kg > still_air.fuel_kg


def test_unsafe_ground_speed_is_rejected() -> None:
    with pytest.raises(ValueError, match="ground speed"):
        _estimate(WindVector(0, -500))
