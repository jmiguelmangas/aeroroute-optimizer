import pytest

from aeroroute_optimizer.physics import (
    along_track_wind_mps,
    wind_from_direction,
)


def test_wind_from_north_moves_south() -> None:
    wind = wind_from_direction(0.0, 10.0)
    assert wind.north_mps == pytest.approx(-10.0)
    assert wind.east_mps == pytest.approx(0.0)


def test_tailwind_and_headwind_signs() -> None:
    eastward = wind_from_direction(270.0, 15.0)
    westward = wind_from_direction(90.0, 15.0)
    assert along_track_wind_mps(eastward, 90.0) == pytest.approx(15.0)
    assert along_track_wind_mps(westward, 90.0) == pytest.approx(-15.0)
