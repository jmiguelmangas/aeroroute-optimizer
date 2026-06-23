import pytest

from aeroroute_optimizer.fuel_iteration import iterate_trip_fuel


def test_trip_fuel_iteration_converges() -> None:
    result = iterate_trip_fuel(50_000, 10_000, lambda mass: 9_000 + mass * 0.02)

    assert result.converged
    assert result.warning_code is None
    assert result.initial_mass_kg == pytest.approx(60_224.49, rel=0.01)


def test_trip_fuel_iteration_warns_when_not_converged() -> None:
    result = iterate_trip_fuel(
        50_000,
        10_000,
        lambda mass: mass * 0.5,
        max_iterations=2,
    )

    assert not result.converged
    assert result.warning_code == "fuel_not_converged"
