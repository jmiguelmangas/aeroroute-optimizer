"""Proves the dominance-pruning fix (Fable 5 diagnostic finding #3).

Dominance pruning previously compared only (time_s, fuel_kg), but the
objective also weighs route_extension -- a monotonically non-decreasing
function of distance_m. A label with more distance but only marginally
better time/fuel could "dominate" a shorter label under the old two-
criteria rule while actually scoring worse once the extension penalty is
counted, causing the shorter (better) label to be pruned incorrectly.

This constructs that exact scenario directly against _dominates and score()
rather than depending on a real wind field/lattice geometry to happen to
trigger it.
"""

from aeroroute_optimizer.models import GeoPoint, OptimizationProfile
from aeroroute_optimizer.problem import (
    OptimizationProblem,
    StateNode,
    Transition,
)
from aeroroute_optimizer.solver.layered_label_setting import _dominates, _Label
from aeroroute_optimizer.solver.scoring import score


def _balanced_problem() -> OptimizationProblem:
    origin = StateNode("origin", 0, 0.0, 10_000.0, GeoPoint(0.0, 0.0))
    destination = StateNode("destination", 1, 0.0, 10_000.0, GeoPoint(0.0, 1.0))
    transition = Transition("origin", "destination", 1_000.0, 100.0, 1_000.0)
    return OptimizationProblem(
        algorithm_version="test",
        profile=OptimizationProfile.BALANCED,
        nodes=(origin, destination),
        transitions=(transition,),
        origin_id="origin",
        destination_id="destination",
        baseline_distance_m=1_000.0,
        baseline_time_s=100.0,
        baseline_fuel_kg=1_000.0,
    )


def test_marginally_better_longer_label_does_not_dominate_shorter() -> None:
    # short: at baseline distance (zero extension), 5% worse time and fuel.
    short = _Label(("origin", "destination"), 1_000.0, 105.0, 1_050.0)
    # long: 10% longer distance (10% extension), only epsilon better time
    # and fuel than `short` -- enough to "dominate" under a two-criteria
    # (time, fuel) check, but not enough to earn back the extension penalty.
    long = _Label(("origin", "destination"), 1_100.0, 104.999, 1_049.999)

    assert not _dominates(long, short), (
        "long must not dominate short: it is worse on distance, so pruning "
        "short here would discard the better-scoring candidate"
    )


def test_the_would_be_pruned_label_actually_scores_better() -> None:
    problem = _balanced_problem()
    short = _Label(("origin", "destination"), 1_000.0, 105.0, 1_050.0)
    long = _Label(("origin", "destination"), 1_100.0, 104.999, 1_049.999)

    short_score = score(problem, short.distance_m, short.time_s, short.fuel_kg)
    long_score = score(problem, long.distance_m, long.time_s, long.fuel_kg)

    # Lower score wins (score.py: negative deltas are improvements). If the
    # old two-criteria dominance check had pruned `short` in favor of
    # `long`, the solver would have returned the worse-scoring trajectory.
    assert short_score < long_score


def test_true_three_criteria_dominance_still_prunes_correctly() -> None:
    # A label that is no worse on distance, time, AND fuel, strictly better
    # on at least one, must still be recognized as dominant -- the fix only
    # narrows what counts as domination, it must not disable pruning
    # entirely.
    better = _Label(("origin", "destination"), 1_000.0, 99.0, 990.0)
    worse = _Label(("origin", "destination"), 1_000.0, 100.0, 1_000.0)

    assert _dominates(better, worse)
    assert not _dominates(worse, better)
