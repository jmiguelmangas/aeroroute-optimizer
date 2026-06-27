import pytest

from aeroroute_optimizer.models import GeoPoint, WindVector
from aeroroute_optimizer.performance import CuratedPerformance
from aeroroute_optimizer.problem import build_still_air_lattice
from aeroroute_optimizer.solver.layered_label_setting import (
    LayeredLabelSettingSolver,
)
from aeroroute_optimizer.solver.protocol import SolverSettings


def _problem(wind: WindVector | None, reverse: bool = False):
    origin = GeoPoint(0, 0)
    destination = GeoPoint(0, 30)
    if reverse:
        origin, destination = destination, origin
    field = (lambda _point, _altitude, _layer: wind) if wind else None
    return build_still_air_lattice(
        origin,
        destination,
        CuratedPerformance(),
        "A320",
        65_000,
        (10_500,),
        lateral_offsets_m=(0.0,),
        wind_field=field,
    )


def test_uniform_zero_wind_equals_still_air() -> None:
    still_air = _problem(None)
    zero_wind = _problem(WindVector(0, 0))

    assert zero_wind.baseline_time_s == pytest.approx(
        still_air.baseline_time_s
    )
    assert zero_wind.baseline_fuel_kg == pytest.approx(
        still_air.baseline_fuel_kg
    )


def test_tailwind_reduces_time_and_headwind_increases_it() -> None:
    still_air = _problem(None)
    tailwind = _problem(WindVector(30, 0))
    headwind = _problem(WindVector(-30, 0))

    assert tailwind.baseline_time_s < still_air.baseline_time_s
    assert tailwind.baseline_fuel_kg < still_air.baseline_fuel_kg
    assert headwind.baseline_time_s > still_air.baseline_time_s
    assert headwind.baseline_fuel_kg > still_air.baseline_fuel_kg


def test_reversing_route_reverses_fixed_wind_advantage() -> None:
    eastbound = _problem(WindVector(30, 0))
    westbound = _problem(WindVector(30, 0), reverse=True)

    assert eastbound.baseline_time_s < westbound.baseline_time_s
    assert all(edge.tailwind_mps > 0 for edge in eastbound.transitions)
    assert all(edge.tailwind_mps < 0 for edge in westbound.transitions)


def test_tailwind_corridor_can_make_modestly_longer_route_win() -> None:
    def corridor_wind(point, _altitude, _layer):
        speed = 100.0 if abs(point.latitude_deg) > 0.15 else 0.0
        return WindVector(speed, 0.0)

    problem = build_still_air_lattice(
        GeoPoint(0, 0),
        GeoPoint(0, 30),
        CuratedPerformance(),
        "A320",
        65_000,
        (10_500,),
        lateral_offsets_m=(-100_000.0, 0.0, 100_000.0),
        wind_field=corridor_wind,
    )
    result = LayeredLabelSettingSolver().solve(
        problem, SolverSettings(max_labels_per_state=10)
    )

    assert result.winner is not None
    assert result.winner.distance_m > problem.baseline_distance_m
    assert result.winner.fuel_kg < problem.baseline_fuel_kg
    assert any(":-100000:" in node for node in result.winner.path)
