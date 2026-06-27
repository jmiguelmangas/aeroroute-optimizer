import pytest

from aeroroute_optimizer.models import GeoPoint, OptimizationProfile
from aeroroute_optimizer.optimization import (
    optimize_still_air_with_mass_iteration,
)
from aeroroute_optimizer.performance import CuratedPerformance


def _result():
    return optimize_still_air_with_mass_iteration(
        GeoPoint(40.4722, -3.5608),
        GeoPoint(40.6413, -73.7781),
        CuratedPerformance(),
        "A320",
        (10_000.0, 11_000.0),
        OptimizationProfile.MINIMUM_FUEL,
    )


def test_production_use_case_converges_with_bounded_iterations() -> None:
    result = _result()
    winner = result.solver_result.winner

    assert result.fuel_iteration.converged
    assert result.fuel_iteration.iterations <= 3
    assert result.fuel_iteration.warning_code is None
    assert result.problem.algorithm_version == "0.2.0"
    assert winner is not None
    assert winner.fuel_kg == pytest.approx(
        result.fuel_iteration.trip_fuel_kg, rel=0.01
    )


@pytest.mark.parametrize("aircraft_type", ["B77W", "B788", "A359", "A388"])
def test_widebody_use_cases_converge_with_aircraft_specific_mass(
    aircraft_type: str,
) -> None:
    result = optimize_still_air_with_mass_iteration(
        GeoPoint(40.4722, -3.5608),
        GeoPoint(40.6413, -73.7781),
        CuratedPerformance(),
        aircraft_type,
        (10_000.0, 11_000.0),
        OptimizationProfile.MINIMUM_FUEL,
    )

    assert result.fuel_iteration.converged
    assert result.solver_result.winner is not None
    assert result.fuel_iteration.initial_mass_kg > 100_000


def test_representative_mass_decreases_monotonically_by_layer() -> None:
    result = _result()
    masses_by_layer = [
        {
            edge.representative_mass_kg
            for edge in result.problem.transitions
            if edge.source_id.startswith(f"{layer}:")
        }
        for layer in range(6)
    ]

    assert all(len(masses) == 1 for masses in masses_by_layer)
    masses = [next(iter(layer_masses)) for layer_masses in masses_by_layer]
    assert all(mass is not None for mass in masses)
    assert all(
        left > right
        for left, right in zip(masses, masses[1:])
        if left is not None and right is not None
    )


def test_candidate_exposes_exact_objective_and_phase_breakdown() -> None:
    result = _result()
    winner = result.solver_result.winner

    assert winner is not None
    assert winner.objective_breakdown is not None
    assert winner.score == pytest.approx(
        winner.objective_breakdown.total_score
    )
    assert result.problem.fixed_phase_fuel_kg == pytest.approx(
        result.terminal_phases.total_fuel_kg
    )
    assert result.problem.fixed_phase_time_s == pytest.approx(
        result.terminal_phases.total_time_s
    )
    assert result.problem.mass_assumption_fuel_kg == 3_000
