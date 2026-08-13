"""Primitives for bounded adaptive-topology experiments."""

from emergence_engineering.engine import MutationResult, TopologyEngine, replay
from emergence_engineering.invariants import check_invariants
from emergence_engineering.models import (
    Agent,
    AgentState,
    AuditOutcome,
    AuditRecord,
    ChangeBudget,
    Connect,
    Disconnect,
    Edge,
    MutationMode,
    MutationProposal,
    Retire,
    Spawn,
    Topology,
    TopologyPolicy,
)

__all__ = [
    "Agent",
    "AgentState",
    "AuditOutcome",
    "AuditRecord",
    "ChangeBudget",
    "Connect",
    "Disconnect",
    "Edge",
    "MutationMode",
    "MutationProposal",
    "MutationResult",
    "Retire",
    "Spawn",
    "Topology",
    "TopologyEngine",
    "TopologyPolicy",
    "check_invariants",
    "replay",
]
