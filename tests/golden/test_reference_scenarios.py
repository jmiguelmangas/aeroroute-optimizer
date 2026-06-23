import json
from pathlib import Path

import pytest

from aeroroute_optimizer.models import GeoPoint, OptimizationProfile
from aeroroute_optimizer.performance import CuratedPerformance
from aeroroute_optimizer.problem import build_still_air_lattice
from aeroroute_optimizer.solver.layered_label_setting import (
    LayeredLabelSettingSolver,
)
from aeroroute_optimizer.solver.protocol import SolverSettings


@pytest.mark.parametrize("fixture_name", ["mad-jfk", "lhr-dxb", "nrt-sfo"])
def test_frozen_still_air_reference_scenario(fixture_name: str) -> None:
    fixture_path = (
        Path(__file__).parents[1]
        / "fixtures"
        / "golden"
        / f"{fixture_name}.json"
    )
    fixture = json.loads(fixture_path.read_text())
    problem = build_still_air_lattice(
        GeoPoint(*fixture["origin"]),
        GeoPoint(*fixture["destination"]),
        CuratedPerformance(),
        "A320",
        65_000,
        (10_000.0, 11_000.0),
        lateral_offsets_m=(-50_000.0, 0.0, 50_000.0),
        layers=3,
        profile=OptimizationProfile.MINIMUM_FUEL,
    )
    result = LayeredLabelSettingSolver().solve(
        problem, SolverSettings(max_labels_per_state=10)
    )

    assert problem.algorithm_version == fixture["algorithm_version"]
    assert result.status == fixture["expected"]["status"]
    assert result.winner is not None
    assert result.winner.fuel_kg == pytest.approx(
        fixture["expected"]["winner_fuel_kg"]
    )
