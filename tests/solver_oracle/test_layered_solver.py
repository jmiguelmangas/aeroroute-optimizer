from aeroroute_optimizer.models import GeoPoint, OptimizationProfile
from aeroroute_optimizer.performance import CuratedPerformance
from aeroroute_optimizer.problem import build_still_air_lattice
from aeroroute_optimizer.solver.exhaustive import ExhaustiveSmallGraphSolver
from aeroroute_optimizer.solver.layered_label_setting import (
    LayeredLabelSettingSolver,
)
from aeroroute_optimizer.solver.protocol import SolverSettings


def _problem():
    return build_still_air_lattice(
        GeoPoint(40.4722, -3.5608),
        GeoPoint(40.6413, -73.7781),
        CuratedPerformance(),
        "A320",
        65_000,
        (10_000.0, 11_000.0),
        lateral_offsets_m=(-50_000.0, 0.0, 50_000.0),
        layers=3,
        max_offset_step_m=50_000.0,
        profile=OptimizationProfile.MINIMUM_FUEL,
    )


def test_lattice_is_forward_only_and_represents_baseline() -> None:
    problem = _problem()

    assert any(node.offset_m == 0.0 for node in problem.nodes)
    assert all(
        problem.nodes_by_id[edge.target_id].layer
        == problem.nodes_by_id[edge.source_id].layer + 1
        for edge in problem.transitions
    )


def test_production_solver_matches_exhaustive_oracle_on_small_problem() -> None:
    problem = _problem()
    settings = SolverSettings(
        max_expanded_labels=1_000, max_labels_per_state=10
    )

    expected = ExhaustiveSmallGraphSolver().solve(problem, settings)
    actual = LayeredLabelSettingSolver().solve(problem, settings)

    assert actual.status == "optimal"
    assert actual.winner is not None and expected.winner is not None
    assert actual.winner.path == expected.winner.path
    assert actual.winner.score == expected.winner.score


def test_budget_exhaustion_reports_explicit_feasible_limited_status() -> None:
    actual = LayeredLabelSettingSolver().solve(
        _problem(), SolverSettings(max_expanded_labels=2)
    )

    assert actual.status in {"infeasible", "feasible_budget_limited"}
    assert actual.diagnostics.termination_reason in {
        "budget_exhausted",
        "no_path",
    }
