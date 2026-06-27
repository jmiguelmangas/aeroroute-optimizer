"""Stable public API for aeroroute-optimizer."""

from aeroroute_optimizer.fuel_iteration import (
    FuelIterationResult,
    iterate_trip_fuel,
)
from aeroroute_optimizer.geodesy import (
    distance_m,
    initial_bearing_deg,
    sample_baseline,
)
from aeroroute_optimizer.models import GeoPoint, OptimizationProfile, WindVector
from aeroroute_optimizer.performance import (
    AircraftPerformancePort,
    CuratedPerformance,
    OpenAPPerformance,
    PerformanceProvenance,
    SegmentEstimate,
    TerminalPhaseEstimate,
    estimate_fixed_terminal_phases,
    estimate_still_air_segment,
)
from aeroroute_optimizer.physics import (
    along_track_wind_mps,
    wind_from_direction,
)
from aeroroute_optimizer.problem import (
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
    "StateNode",
    "Transition",
    "AircraftPerformancePort",
    "CuratedPerformance",
    "OpenAPPerformance",
    "PerformanceProvenance",
    "CandidateTrajectory",
    "FuelIterationResult",
    "SegmentEstimate",
    "TerminalPhaseEstimate",
    "WindVector",
    "WindAdjustedSegmentEstimate",
    "WindField",
    "WindSample",
    "WindSampleRequest",
    "along_track_wind_mps",
    "build_still_air_lattice",
    "distance_m",
    "estimate_still_air_segment",
    "estimate_fixed_terminal_phases",
    "evaluate_wind_adjusted_segment",
    "initial_bearing_deg",
    "iterate_trip_fuel",
    "LayeredLabelSettingSolver",
    "sample_baseline",
    "SolverSettings",
    "wind_from_direction",
]
