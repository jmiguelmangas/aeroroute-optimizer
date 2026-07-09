"""Pure still-air optimization orchestration with bounded mass iteration."""

from __future__ import annotations

from dataclasses import dataclass, replace

from aeroroute_optimizer.fuel_iteration import (
    FuelIterationResult,
    iterate_trip_fuel,
)
from aeroroute_optimizer.models import GeoPoint, OptimizationProfile
from aeroroute_optimizer.performance import (
    AircraftPerformancePort,
    TerminalPhaseEstimate,
    aircraft_mass_assumptions,
    estimate_fixed_terminal_phases,
)
from aeroroute_optimizer.problem import (
    LayerWindField,
    OptimizationProblem,
    build_still_air_lattice,
)
from aeroroute_optimizer.solver.layered_label_setting import (
    LayeredLabelSettingSolver,
)
from aeroroute_optimizer.solver.protocol import (
    SolverResult,
    SolverSettings,
)


@dataclass(frozen=True, slots=True)
class StillAirOptimizationResult:
    problem: OptimizationProblem
    solver_result: SolverResult
    fuel_iteration: FuelIterationResult
    terminal_phases: TerminalPhaseEstimate


def optimize_still_air_with_mass_iteration(
    origin: GeoPoint,
    destination: GeoPoint,
    performance: AircraftPerformancePort,
    aircraft_type: str,
    cruise_levels_m: tuple[float, ...],
    profile: OptimizationProfile,
    *,
    empty_and_payload_mass_kg: float | None = None,
    reserve_mass_assumption_kg: float | None = None,
    initial_trip_fuel_kg: float | None = None,
    solver_settings: SolverSettings = SolverSettings(),
    wind_field: LayerWindField | None = None,
) -> StillAirOptimizationResult:
    """Build and solve repeatedly until the trip-fuel mass input stabilizes."""
    defaults = aircraft_mass_assumptions(aircraft_type)
    empty_and_payload_mass_kg = (
        defaults.empty_and_payload_mass_kg
        if empty_and_payload_mass_kg is None
        else empty_and_payload_mass_kg
    )
    reserve_mass_assumption_kg = (
        defaults.reserve_mass_kg
        if reserve_mass_assumption_kg is None
        else reserve_mass_assumption_kg
    )
    initial_trip_fuel_kg = (
        defaults.initial_trip_fuel_kg
        if initial_trip_fuel_kg is None
        else initial_trip_fuel_kg
    )
    mass_without_trip_fuel = (
        empty_and_payload_mass_kg + reserve_mass_assumption_kg
    )

    def build_and_solve(initial_mass_kg: float) -> tuple[
        OptimizationProblem, SolverResult, TerminalPhaseEstimate
    ]:
        trip_fuel_assumption_kg = max(
            0.0, initial_mass_kg - mass_without_trip_fuel
        )
        phases = estimate_fixed_terminal_phases(
            performance,
            aircraft_type,
            cruise_levels_m[0],
            initial_mass_kg,
        )
        problem = build_still_air_lattice(
            origin,
            destination,
            performance,
            aircraft_type,
            initial_mass_kg,
            cruise_levels_m,
            profile=profile,
            trip_fuel_assumption_kg=trip_fuel_assumption_kg,
            fixed_phase_time_s=phases.total_time_s,
            fixed_phase_fuel_kg=phases.total_fuel_kg,
            mass_assumption_fuel_kg=reserve_mass_assumption_kg,
            wind_field=wind_field,
        )
        result = LayeredLabelSettingSolver().solve(problem, solver_settings)
        if result.winner is None:
            raise ValueError("mass iteration produced no feasible trajectory")
        return problem, result, phases

    def evaluate_trip_fuel(initial_mass_kg: float) -> float:
        _, result, _ = build_and_solve(initial_mass_kg)
        assert result.winner is not None
        return result.winner.fuel_kg

    fuel_iteration = iterate_trip_fuel(
        mass_without_trip_fuel,
        initial_trip_fuel_kg,
        evaluate_trip_fuel,
    )
    problem, solver_result, phases = build_and_solve(
        fuel_iteration.initial_mass_kg
    )
    # algorithm_version is metadata only -- the solver never reads it, so
    # re-solving after this replace() would be a deterministic no-op.
    problem = replace(problem, algorithm_version="0.2.0")
    return StillAirOptimizationResult(
        problem=problem,
        solver_result=solver_result,
        fuel_iteration=fuel_iteration,
        terminal_phases=phases,
    )
