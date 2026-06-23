from aeroroute_optimizer.alternatives import select_diverse_alternatives
from aeroroute_optimizer.models import GeoPoint
from aeroroute_optimizer.performance import CuratedPerformance
from aeroroute_optimizer.problem import build_still_air_lattice
from aeroroute_optimizer.solver.layered_label_setting import (
    LayeredLabelSettingSolver,
)
from aeroroute_optimizer.solver.protocol import SolverSettings


def test_alternative_selection_deduplicates_same_lateral_level_strategy() -> (
    None
):
    problem = build_still_air_lattice(
        GeoPoint(40.4722, -3.5608),
        GeoPoint(40.6413, -73.7781),
        CuratedPerformance(),
        "A320",
        65_000,
        (10_000.0, 11_000.0),
        layers=3,
    )
    result = LayeredLabelSettingSolver().solve(
        problem, SolverSettings(max_labels_per_state=10)
    )
    candidates = (result.winner,) + result.alternatives if result.winner else ()

    diverse = select_diverse_alternatives(problem, candidates, limit=2)

    assert len(diverse) <= 2
    assert len({candidate.path for candidate in diverse}) == len(diverse)
