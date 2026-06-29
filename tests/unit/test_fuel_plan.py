import pytest

from aeroroute_optimizer.fuel_plan import (
    FuelPolicy,
    build_fuel_plan,
    fuel_planning_assumptions,
)


def test_builds_easa_simplified_fuel_plan_and_conserves_mass() -> None:
    plan = build_fuel_plan(
        empty_and_payload_mass_kg=180_000,
        trip_fuel_kg=40_000,
        alternate_fuel_kg=4_000,
        holding_fuel_flow_kg_s=1.5,
        taxi_fuel_kg=800,
        extra_fuel_kg=1_000,
    )

    assert plan.contingency_fuel_kg == 2_000
    assert plan.final_reserve_fuel_kg == 2_700
    assert plan.takeoff_fuel_kg == 49_700
    assert plan.block_fuel_kg == 50_500
    assert plan.estimated_landing_fuel_kg == 9_700
    assert plan.estimated_alternate_arrival_fuel_kg == 5_700
    assert plan.ramp_mass_kg == 230_500
    assert plan.takeoff_mass_kg == plan.ramp_mass_kg - plan.taxi_fuel_kg
    assert plan.estimated_landing_mass_kg == (
        plan.takeoff_mass_kg - plan.trip_fuel_kg
    )
    assert not plan.operationally_approved


def test_policy_is_configurable() -> None:
    plan = build_fuel_plan(
        empty_and_payload_mass_kg=50_000,
        trip_fuel_kg=10_000,
        alternate_fuel_kg=1_000,
        holding_fuel_flow_kg_s=0.5,
        taxi_fuel_kg=200,
        policy=FuelPolicy(
            identifier="test",
            contingency_percent=3.0,
            final_reserve_minutes=45.0,
        ),
    )

    assert plan.policy_identifier == "test"
    assert plan.contingency_fuel_kg == 300
    assert plan.final_reserve_fuel_kg == 1_350


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("trip_fuel_kg", -1.0),
        ("alternate_fuel_kg", float("nan")),
        ("holding_fuel_flow_kg_s", float("inf")),
    ],
)
def test_rejects_invalid_inputs(field: str, value: float) -> None:
    arguments = {
        "empty_and_payload_mass_kg": 50_000.0,
        "trip_fuel_kg": 10_000.0,
        "alternate_fuel_kg": 1_000.0,
        "holding_fuel_flow_kg_s": 0.5,
        "taxi_fuel_kg": 200.0,
    }
    arguments[field] = value

    with pytest.raises(ValueError):
        build_fuel_plan(**arguments)


def test_rejects_invalid_policy() -> None:
    with pytest.raises(ValueError, match="cannot exceed"):
        FuelPolicy(contingency_percent=101)


@pytest.mark.parametrize(
    "aircraft_type", ["A320", "B738", "B77W", "B788", "A359", "A388"]
)
def test_supported_aircraft_have_planning_assumptions(
    aircraft_type: str,
) -> None:
    assumptions = fuel_planning_assumptions(aircraft_type)

    assert assumptions.operating_empty_mass_kg > 40_000
    assert assumptions.taxi_fuel_kg > 0
    assert assumptions.holding_fuel_flow_kg_s > 0
    assert assumptions.minimum_runway_length_ft >= 7_000


def test_rejects_unknown_aircraft_planning_assumptions() -> None:
    with pytest.raises(ValueError, match="unsupported aircraft"):
        fuel_planning_assumptions("UNKNOWN")
