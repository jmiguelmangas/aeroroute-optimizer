import pytest

from aeroroute_optimizer.performance import (
    CuratedPerformance,
    estimate_still_air_segment,
)


def test_curated_profile_returns_positive_finite_outputs() -> None:
    performance = CuratedPerformance()
    tas = performance.cruise_tas_mps("A320", 10_500, 65_000)
    flow = performance.fuel_flow_kg_s("A320", 10_500, tas, 65_000)

    assert tas > 0
    assert flow > 0


def test_still_air_segment_has_transparent_fuel_breakdown() -> None:
    estimate = estimate_still_air_segment(
        CuratedPerformance(), "B738", 1_000_000, 10_500, 65_000, 1_200
    )

    assert estimate.airborne_time_s > 0
    assert estimate.total_fuel_kg == estimate.cruise_fuel_kg + 1_200


@pytest.mark.parametrize("aircraft_type", ["UNKNOWN", "A320X"])
def test_unsupported_aircraft_fails_predictably(aircraft_type: str) -> None:
    with pytest.raises(ValueError, match="unsupported aircraft"):
        CuratedPerformance().cruise_tas_mps(aircraft_type, 10_500, 65_000)
