"""Stable diagnostics emitted by all solver implementations."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SolverDiagnostics:
    implementation: str
    version: str
    termination_reason: str
    optimality_status: str
    expanded_labels: int
    pruned_dominated_labels: int
    generated_transitions: int
    elapsed_ms: int
