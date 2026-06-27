import pytest

from aeroroute_optimizer.performance import (
    CuratedPerformance,
    OpenAPPerformance,
    aircraft_mass_assumptions,
    estimate_fixed_terminal_phases,
    estimate_still_air_segment,
)
from aeroroute_optimizer.units import m_to_ft, mps_to_kt


class FakeOpenAPFuelFlow:
    def __init__(self, aircraft_type: str) -> None:
        if aircraft_type not in {
            "A320",
            "B738",
            "B77W",
            "B788",
            "A359",
            "A388",
        }:
            raise ValueError("unsupported")
        self.calls: list[dict[str, object]] = []

    def enroute(self, **kwargs: object) -> float:
        self.calls.append(kwargs)
        return 0.71


@pytest.mark.parametrize(
    ("aircraft_type", "mass_kg"),
    [
        ("A320", 65_000),
        ("B738", 65_000),
        ("B77W", 290_000),
        ("B788", 205_000),
        ("A359", 245_000),
        ("A388", 400_000),
    ],
)
def test_curated_profile_returns_positive_finite_outputs(
    aircraft_type: str, mass_kg: float
) -> None:
    performance = CuratedPerformance()
    tas = performance.cruise_tas_mps(aircraft_type, 10_500, mass_kg)
    flow = performance.fuel_flow_kg_s(
        aircraft_type, 10_500, tas, mass_kg
    )

    assert tas > 0
    assert flow > 0


@pytest.mark.parametrize("aircraft_type", ["B77W", "B788", "A359", "A388"])
def test_widebody_mass_assumptions_fit_supported_profile(
    aircraft_type: str,
) -> None:
    assumptions = aircraft_mass_assumptions(aircraft_type)
    initial_mass = (
        assumptions.empty_and_payload_mass_kg
        + assumptions.reserve_mass_kg
        + assumptions.initial_trip_fuel_kg
    )

    assert CuratedPerformance().cruise_tas_mps(
        aircraft_type, 10_500, initial_mass
    ) > 0


def test_still_air_segment_has_transparent_fuel_breakdown() -> None:
    estimate = estimate_still_air_segment(
        CuratedPerformance(), "B738", 1_000_000, 10_500, 65_000, 1_200
    )

    assert estimate.airborne_time_s > 0
    assert estimate.total_fuel_kg == estimate.cruise_fuel_kg + 1_200


def test_openap_adapter_converts_si_inputs_and_records_version() -> None:
    models: dict[str, FakeOpenAPFuelFlow] = {}

    def factory(aircraft_type: str) -> FakeOpenAPFuelFlow:
        models[aircraft_type] = FakeOpenAPFuelFlow(aircraft_type)
        return models[aircraft_type]

    performance = OpenAPPerformance(factory, package_version="2.5.0")
    tas_mps = performance.cruise_tas_mps("A320", 10_500, 65_000)

    assert performance.fuel_flow_kg_s(
        "A320", 10_500, tas_mps, 65_000
    ) == pytest.approx(0.71)
    assert models["A320"].calls == [
        {
            "mass": 65_000,
            "tas": mps_to_kt(tas_mps),
            "alt": m_to_ft(10_500),
            "limit": True,
        }
    ]
    assert performance.provenance.provider == "openap"
    assert performance.provenance.version == "2.5.0"


def test_openap_adapter_rejects_invalid_provider_output() -> None:
    class InvalidFuelFlow(FakeOpenAPFuelFlow):
        def enroute(self, **kwargs: object) -> float:
            return float("nan")

    performance = OpenAPPerformance(InvalidFuelFlow, package_version="test")
    tas_mps = performance.cruise_tas_mps("A320", 10_500, 65_000)

    with pytest.raises(ValueError, match="invalid fuel flow"):
        performance.fuel_flow_kg_s("A320", 10_500, tas_mps, 65_000)


def test_fixed_terminal_phases_are_explicit_and_deterministic() -> None:
    estimate = estimate_fixed_terminal_phases(
        CuratedPerformance(), "B738", 10_500, 65_000
    )

    assert estimate.climb_time_s == 1_200
    assert estimate.descent_time_s == 900
    assert estimate.total_time_s == 2_100
    assert estimate.total_distance_m == 270_000
    assert estimate.climb_fuel_kg > estimate.descent_fuel_kg > 0
    assert estimate.total_fuel_kg == pytest.approx(
        estimate.climb_fuel_kg + estimate.descent_fuel_kg
    )


@pytest.mark.parametrize("aircraft_type", ["UNKNOWN", "A320X"])
def test_unsupported_aircraft_fails_predictably(aircraft_type: str) -> None:
    with pytest.raises(ValueError, match="unsupported aircraft"):
        CuratedPerformance().cruise_tas_mps(aircraft_type, 10_500, 65_000)
