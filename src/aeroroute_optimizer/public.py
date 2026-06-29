"""Stable public API for aeroroute-optimizer."""

from aeroroute_optimizer.fuel_iteration import (
    FuelIterationResult,
    iterate_trip_fuel,
)
from aeroroute_optimizer.fuel_plan import (
    FuelPlan,
    FuelPlanningAssumptions,
    FuelPolicy,
    build_fuel_plan,
    fuel_planning_assumptions,
)
from aeroroute_optimizer.geodesy import (
    distance_m,
    initial_bearing_deg,
    sample_baseline,
)
from aeroroute_optimizer.models import GeoPoint, OptimizationProfile, WindVector
from aeroroute_optimizer.optimization import (
    StillAirOptimizationResult,
    optimize_still_air_with_mass_iteration,
)
from aeroroute_optimizer.performance import (
    AircraftMassAssumptions,
    AircraftPerformancePort,
    CuratedPerformance,
    OpenAPPerformance,
    PerformanceProvenance,
    SegmentEstimate,
    TerminalPhaseEstimate,
    aircraft_mass_assumptions,
    estimate_fixed_terminal_phases,
    estimate_still_air_segment,
)
from aeroroute_optimizer.physics import (
    along_track_wind_mps,
    wind_from_direction,
)
from aeroroute_optimizer.problem import (
    LayerWindField,
    OptimizationProblem,
    StateNode,
    Transition,
    build_still_air_lattice,
)
from aeroroute_optimizer.solver.layered_label_setting import (
    LayeredLabelSettingSolver,
)
from aeroroute_optimizer.solver.protocol import (
    CandidateTrajectory,
    SolverSettings,
)
from aeroroute_optimizer.solver.scoring import (
    ObjectiveBreakdown,
    score_breakdown,
)
from aeroroute_optimizer.weather import (
    WindAdjustedSegmentEstimate,
    WindField,
    WindSample,
    WindSampleRequest,
    evaluate_wind_adjusted_segment,
)

__all__ = [
    "GeoPoint",
    "OptimizationProfile",
    "OptimizationProblem",
    "ObjectiveBreakdown",
    "StateNode",
    "Transition",
    "AircraftPerformancePort",
    "AircraftMassAssumptions",
    "CuratedPerformance",
    "OpenAPPerformance",
    "PerformanceProvenance",
    "CandidateTrajectory",
    "FuelIterationResult",
    "FuelPlan",
    "FuelPlanningAssumptions",
    "FuelPolicy",
    "SegmentEstimate",
    "TerminalPhaseEstimate",
    "WindVector",
    "WindAdjustedSegmentEstimate",
    "LayerWindField",
    "WindField",
    "WindSample",
    "WindSampleRequest",
    "along_track_wind_mps",
    "aircraft_mass_assumptions",
    "build_still_air_lattice",
    "build_fuel_plan",
    "distance_m",
    "estimate_still_air_segment",
    "estimate_fixed_terminal_phases",
    "evaluate_wind_adjusted_segment",
    "fuel_planning_assumptions",
    "initial_bearing_deg",
    "iterate_trip_fuel",
    "LayeredLabelSettingSolver",
    "sample_baseline",
    "score_breakdown",
    "SolverSettings",
    "StillAirOptimizationResult",
    "wind_from_direction",
    "optimize_still_air_with_mass_iteration",
]
