"""Domain models for topology-as-state and bounded mutations."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, JsonValue, StringConstraints, field_validator

Identifier = Annotated[
    str,
    StringConstraints(pattern=r"^[a-z][a-z0-9_-]{0,62}$"),
]


class StrictModel(BaseModel):
    """Base model that rejects undeclared input rather than silently ignoring it."""

    model_config = ConfigDict(extra="forbid")


class AgentState(StrEnum):
    ACTIVE = "active"
    RETIRED = "retired"


class Agent(StrictModel):
    """A role-bearing participant in the current topology."""

    id: Identifier
    role: str = Field(min_length=1, max_length=120)
    capabilities: tuple[Identifier, ...] = ()
    budget: int = Field(default=8_000, gt=0)
    state: AgentState = AgentState.ACTIVE
    metadata: dict[str, JsonValue] = Field(default_factory=dict)

    @field_validator("capabilities")
    @classmethod
    def capabilities_are_unique(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("capabilities must be unique")
        return value


class Edge(StrictModel):
    """A directed communication or handoff path between two agents."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    source: Identifier
    target: Identifier
    channel: Identifier = "handoff"

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.source, self.target, self.channel)


class TopologyPolicy(StrictModel):
    """Non-self-modifiable bounds supplied by the surrounding intent/harness layer."""

    version: str = "1"
    min_active_agents: int = Field(default=1, ge=1)
    max_active_agents: int = Field(default=8, ge=1)
    max_total_agents: int = Field(default=32, ge=1)
    max_edges: int = Field(default=24, ge=0)
    max_mutations_per_proposal: int = Field(default=5, ge=1)
    max_budget_per_agent: int = Field(default=32_000, gt=0)
    max_total_active_budget: int = Field(default=96_000, gt=0)
    allow_self_edges: bool = False
    require_weak_connectivity: bool = True
    protected_agents: tuple[Identifier, ...] = ()

    @field_validator("protected_agents")
    @classmethod
    def protected_agents_are_unique(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("protected_agents must be unique")
        return value


class Topology(StrictModel):
    """The complete, serializable organization state at one revision."""

    topology_id: Identifier
    objective: str = Field(min_length=1)
    revision: int = Field(default=0, ge=0)
    agents: dict[str, Agent]
    edges: list[Edge] = Field(default_factory=list)
    policy: TopologyPolicy = Field(default_factory=TopologyPolicy)
    metadata: dict[str, JsonValue] = Field(default_factory=dict)


class Spawn(StrictModel):
    kind: Literal["spawn"] = "spawn"
    agent: Agent


class Retire(StrictModel):
    kind: Literal["retire"] = "retire"
    agent_id: Identifier


class Connect(StrictModel):
    kind: Literal["connect"] = "connect"
    source: Identifier
    target: Identifier
    channel: Identifier = "handoff"


class Disconnect(StrictModel):
    kind: Literal["disconnect"] = "disconnect"
    source: Identifier
    target: Identifier
    channel: Identifier = "handoff"


class ChangeBudget(StrictModel):
    kind: Literal["change_budget"] = "change_budget"
    agent_id: Identifier
    budget: int = Field(gt=0)


Mutation = Annotated[
    Spawn | Retire | Connect | Disconnect | ChangeBudget,
    Field(discriminator="kind"),
]


class MutationProposal(StrictModel):
    """An atomic, bounded request to revise topology state."""

    reason: str = Field(min_length=1)
    expected_benefit: str = Field(min_length=1)
    evidence: tuple[str, ...] = ()
    mutations: list[Mutation] = Field(min_length=1)


class MutationMode(StrEnum):
    SHADOW = "shadow"
    APPLY = "apply"


class AuditOutcome(StrEnum):
    SHADOWED = "shadowed"
    COMMITTED = "committed"
    REJECTED = "rejected"


class InvariantViolation(StrictModel):
    code: str
    message: str
    path: str | None = None


class AuditRecord(StrictModel):
    """Append-only evidence for a mutation decision."""

    event_id: UUID = Field(default_factory=uuid4)
    recorded_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    actor: str = "unknown"
    mode: MutationMode
    outcome: AuditOutcome
    policy_version: str
    proposal: MutationProposal
    before_digest: str
    candidate_digest: str | None = None
    after_digest: str
    violations: list[InvariantViolation] = Field(default_factory=list)
