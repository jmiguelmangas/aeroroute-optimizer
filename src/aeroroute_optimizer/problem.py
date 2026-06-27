"""Immutable, bounded synthetic trajectory optimization problem."""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass

from geographiclib.geodesic import Geodesic

from aeroroute_optimizer.geodesy import (
    distance_m,
    initial_bearing_deg,
    sample_baseline,
)
from aeroroute_optimizer.models import GeoPoint, OptimizationProfile, WindVector
from aeroroute_optimizer.performance import AircraftPerformancePort
from aeroroute_optimizer.physics import along_track_wind_mps

LayerWindField = Callable[[GeoPoint, float, int], WindVector]


@dataclass(frozen=True, slots=True)
class StateNode:
    identifier: str
    layer: int
    offset_m: float
    altitude_m: float
    point: GeoPoint


@dataclass(frozen=True, slots=True)
class Transition:
    source_id: str
    target_id: str
    distance_m: float
    time_s: float
    fuel_kg: float
    maneuver_penalty: float = 0.0
    representative_mass_kg: float | None = None
    tailwind_mps: float = 0.0

    def __post_init__(self) -> None:
        values = (
            self.distance_m,
            self.time_s,
            self.fuel_kg,
            self.maneuver_penalty,
            self.tailwind_mps,
        )
        if not all(math.isfinite(value) for value in values):
            raise ValueError("transition values must be finite")
        if self.distance_m <= 0 or self.time_s <= 0 or self.fuel_kg < 0:
            raise ValueError(
                "transition distance/time must be positive and fuel "
                "non-negative"
            )
        if self.representative_mass_kg is not None and (
            not math.isfinite(self.representative_mass_kg)
            or self.representative_mass_kg <= 0
        ):
            raise ValueError("representative mass must be positive and finite")


@dataclass(frozen=True, slots=True)
class OptimizationProblem:
    algorithm_version: str
    profile: OptimizationProfile
    nodes: tuple[StateNode, ...]
    transitions: tuple[Transition, ...]
    origin_id: str
    destination_id: str
    baseline_distance_m: float
    baseline_time_s: float
    baseline_fuel_kg: float
    initial_mass_kg: float | None = None
    fixed_phase_time_s: float = 0.0
    fixed_phase_fuel_kg: float = 0.0
    mass_assumption_fuel_kg: float = 0.0

    def __post_init__(self) -> None:
        if (
            self.baseline_distance_m <= 0
            or self.baseline_time_s <= 0
            or self.baseline_fuel_kg <= 0
        ):
            raise ValueError("baseline metrics must be positive")
        if self.initial_mass_kg is not None and self.initial_mass_kg <= 0:
            raise ValueError("initial mass must be positive")
        if min(
            self.fixed_phase_time_s,
            self.fixed_phase_fuel_kg,
            self.mass_assumption_fuel_kg,
        ) < 0:
            raise ValueError(
                "phase and mass-assumption values cannot be negative"
            )
        node_ids = {node.identifier for node in self.nodes}
        if len(node_ids) != len(self.nodes):
            raise ValueError("node identifiers must be unique")
        if (
            self.origin_id not in node_ids
            or self.destination_id not in node_ids
        ):
            raise ValueError("problem endpoints must be graph nodes")
        by_id = {node.identifier: node for node in self.nodes}
        for transition in self.transitions:
            if (
                transition.source_id not in by_id
                or transition.target_id not in by_id
            ):
                raise ValueError("transitions must reference graph nodes")
            if (
                by_id[transition.target_id].layer
                != by_id[transition.source_id].layer + 1
            ):
                raise ValueError(
                    "transitions must move forward exactly one layer"
                )

    @property
    def nodes_by_id(self) -> dict[str, StateNode]:
        return {node.identifier: node for node in self.nodes}

    @property
    def outgoing(self) -> dict[str, tuple[Transition, ...]]:
        result: dict[str, list[Transition]] = {}
        for transition in self.transitions:
            result.setdefault(transition.source_id, []).append(transition)
        return {
            key: tuple(sorted(value, key=lambda item: item.target_id))
            for key, value in result.items()
        }


def build_still_air_lattice(
    origin: GeoPoint,
    destination: GeoPoint,
    performance: AircraftPerformancePort,
    aircraft_type: str,
    mass_kg: float,
    cruise_levels_m: tuple[float, ...],
    lateral_offsets_m: tuple[float, ...] = (-100_000.0, 0.0, 100_000.0),
    layers: int = 6,
    max_offset_step_m: float = 100_000.0,
    profile: OptimizationProfile = OptimizationProfile.BALANCED,
    trip_fuel_assumption_kg: float = 0.0,
    fixed_phase_time_s: float = 0.0,
    fixed_phase_fuel_kg: float = 0.0,
    mass_assumption_fuel_kg: float = 0.0,
    wind_field: LayerWindField | None = None,
    minimum_ground_speed_mps: float = 60.0,
) -> OptimizationProblem:
    if origin == destination:
        raise ValueError("origin and destination must be distinct")
    if layers < 2 or not cruise_levels_m or 0.0 not in lateral_offsets_m:
        raise ValueError(
            "lattice requires layers, cruise levels, and baseline offset"
        )
    if min(
        trip_fuel_assumption_kg,
        fixed_phase_time_s,
        fixed_phase_fuel_kg,
        mass_assumption_fuel_kg,
    ) < 0:
        raise ValueError("fuel and phase assumptions cannot be negative")
    if not math.isfinite(minimum_ground_speed_mps) or (
        minimum_ground_speed_mps <= 0
    ):
        raise ValueError("minimum ground speed must be positive and finite")
    baseline = sample_baseline(origin, destination, layers)
    baseline_distance = distance_m(origin, destination)
    nodes: list[StateNode] = []
    for layer, base_point in enumerate(baseline):
        offsets: tuple[float, ...]
        altitudes: tuple[float, ...]
        if layer in (0, layers):
            offsets = (0.0,)
            altitudes = (cruise_levels_m[0],)
        else:
            offsets = tuple(sorted(lateral_offsets_m))
            altitudes = tuple(sorted(cruise_levels_m))
        bearing = (
            initial_bearing_deg(base_point, baseline[min(layer + 1, layers)])
            if layer < layers
            else initial_bearing_deg(baseline[layer - 1], base_point)
        )
        for offset in offsets:
            position = Geodesic.WGS84.Direct(
                base_point.latitude_deg,
                base_point.longitude_deg,
                bearing + 90.0,
                offset,
            )
            point = GeoPoint(position["lat2"], position["lon2"])
            for altitude in altitudes:
                nodes.append(
                    StateNode(
                        f"{layer}:{offset:.0f}:{altitude:.0f}",
                        layer,
                        offset,
                        altitude,
                        point,
                    )
                )
    transitions: list[Transition] = []
    for source in nodes:
        for target in nodes:
            if (
                target.layer != source.layer + 1
                or abs(target.offset_m - source.offset_m) > max_offset_step_m
            ):
                continue
            segment_distance = distance_m(source.point, target.point)
            representative_mass_kg = mass_kg - (
                trip_fuel_assumption_kg * source.layer / layers
            )
            tas_mps = performance.cruise_tas_mps(
                aircraft_type, source.altitude_m, representative_mass_kg
            )
            tailwind_mps = _tailwind_for_segment(
                wind_field, source, target
            )
            ground_speed_mps = max(
                minimum_ground_speed_mps, tas_mps + tailwind_mps
            )
            time_s = segment_distance / ground_speed_mps
            flow = performance.fuel_flow_kg_s(
                aircraft_type,
                source.altitude_m,
                tas_mps,
                representative_mass_kg,
            )
            phase_time = 0.0
            phase_fuel = 0.0
            if source.layer == 0:
                phase_time += fixed_phase_time_s / 2
                phase_fuel += fixed_phase_fuel_kg / 2
            if target.layer == layers:
                phase_time += fixed_phase_time_s / 2
                phase_fuel += fixed_phase_fuel_kg / 2
            transitions.append(
                Transition(
                    source.identifier,
                    target.identifier,
                    segment_distance,
                    time_s + phase_time,
                    time_s * flow + phase_fuel,
                    representative_mass_kg=representative_mass_kg,
                    tailwind_mps=tailwind_mps,
                )
            )
    origin_id = next(node.identifier for node in nodes if node.layer == 0)
    destination_id = next(
        node.identifier for node in nodes if node.layer == layers
    )
    baseline_nodes = [
        node
        for node in nodes
        if node.offset_m == 0.0 and node.altitude_m == cruise_levels_m[0]
    ]
    baseline_time = 0.0
    baseline_fuel = 0.0
    for source, target in zip(baseline_nodes, baseline_nodes[1:]):
        segment_distance = distance_m(source.point, target.point)
        representative_mass_kg = mass_kg - (
            trip_fuel_assumption_kg * source.layer / layers
        )
        tas_mps = performance.cruise_tas_mps(
            aircraft_type, source.altitude_m, representative_mass_kg
        )
        tailwind_mps = _tailwind_for_segment(wind_field, source, target)
        ground_speed_mps = max(
            minimum_ground_speed_mps, tas_mps + tailwind_mps
        )
        baseline_time += segment_distance / ground_speed_mps
        baseline_fuel += (
            segment_distance / ground_speed_mps
        ) * performance.fuel_flow_kg_s(
            aircraft_type,
            source.altitude_m,
            tas_mps,
            representative_mass_kg,
        )
    baseline_time += fixed_phase_time_s
    baseline_fuel += fixed_phase_fuel_kg
    return OptimizationProblem(
        algorithm_version="0.1.0",
        profile=profile,
        nodes=tuple(sorted(nodes, key=lambda node: node.identifier)),
        transitions=tuple(
            sorted(
                transitions, key=lambda edge: (edge.source_id, edge.target_id)
            )
        ),
        origin_id=origin_id,
        destination_id=destination_id,
        baseline_distance_m=baseline_distance,
        baseline_time_s=baseline_time,
        baseline_fuel_kg=baseline_fuel,
        initial_mass_kg=mass_kg,
        fixed_phase_time_s=fixed_phase_time_s,
        fixed_phase_fuel_kg=fixed_phase_fuel_kg,
        mass_assumption_fuel_kg=mass_assumption_fuel_kg,
    )


def _tailwind_for_segment(
    wind_field: LayerWindField | None,
    source: StateNode,
    target: StateNode,
) -> float:
    if wind_field is None:
        return 0.0
    inverse = Geodesic.WGS84.Inverse(
        source.point.latitude_deg,
        source.point.longitude_deg,
        target.point.latitude_deg,
        target.point.longitude_deg,
    )
    midpoint = Geodesic.WGS84.Direct(
        source.point.latitude_deg,
        source.point.longitude_deg,
        inverse["azi1"],
        inverse["s12"] / 2,
    )
    vector = wind_field(
        GeoPoint(midpoint["lat2"], midpoint["lon2"]),
        source.altitude_m,
        source.layer,
    )
    return along_track_wind_mps(vector, inverse["azi1"])
