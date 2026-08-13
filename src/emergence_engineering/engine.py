"""Atomic mutation, audit, shadow, and replay machinery."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from emergence_engineering.invariants import check_invariants
from emergence_engineering.models import (
    AgentState,
    AuditOutcome,
    AuditRecord,
    ChangeBudget,
    Connect,
    Disconnect,
    Edge,
    InvariantViolation,
    Mutation,
    MutationMode,
    MutationProposal,
    Retire,
    Spawn,
    Topology,
)


class MutationError(ValueError):
    """Raised when a mutation cannot be interpreted against current state."""


@dataclass(frozen=True, slots=True)
class MutationResult:
    """One evaluated proposal and both actual and candidate state."""

    record: AuditRecord
    topology: Topology
    candidate: Topology | None


class AuditLog:
    """A deliberately small JSONL audit store."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, record: AuditRecord) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(record.model_dump_json() + "\n")

    def read(self) -> list[AuditRecord]:
        records: list[AuditRecord] = []
        with self.path.open(encoding="utf-8") as stream:
            for line_number, line in enumerate(stream, start=1):
                if line.strip():
                    try:
                        records.append(AuditRecord.model_validate_json(line))
                    except ValueError as error:
                        raise ValueError(
                            f"invalid audit record at {self.path}:{line_number}: {error}"
                        ) from error
        return records


class TopologyEngine:
    """Evaluate bounded changes without permitting proposals to rewrite policy."""

    def __init__(self, topology: Topology, audit_log: AuditLog | None = None) -> None:
        violations = check_invariants(topology)
        if violations:
            details = "; ".join(item.message for item in violations)
            raise ValueError(f"initial topology violates invariants: {details}")
        self._topology = topology.model_copy(deep=True)
        self._audit_log = audit_log

    @property
    def topology(self) -> Topology:
        return self._topology.model_copy(deep=True)

    def evaluate(
        self,
        proposal: MutationProposal,
        *,
        mode: MutationMode = MutationMode.SHADOW,
        actor: str = "operator",
    ) -> MutationResult:
        before = self._topology.model_copy(deep=True)
        before_digest = topology_digest(before)
        violations: list[InvariantViolation] = []
        candidate: Topology | None = None

        if len(proposal.mutations) > before.policy.max_mutations_per_proposal:
            violations.append(
                InvariantViolation(
                    code="MUTATION_BATCH_EXCEEDED",
                    message=(
                        f"proposal contains {len(proposal.mutations)} mutations; maximum is "
                        f"{before.policy.max_mutations_per_proposal}"
                    ),
                    path="proposal.mutations",
                )
            )
        else:
            try:
                candidate = _apply_proposal(before, proposal)
            except MutationError as error:
                violations.append(
                    InvariantViolation(
                        code="MUTATION_INVALID",
                        message=str(error),
                        path="proposal.mutations",
                    )
                )

        if candidate is not None:
            violations.extend(check_invariants(candidate))

        if violations:
            outcome = AuditOutcome.REJECTED
            actual = before
        elif mode == MutationMode.APPLY:
            assert candidate is not None
            outcome = AuditOutcome.COMMITTED
            self._topology = candidate
            actual = candidate
        else:
            outcome = AuditOutcome.SHADOWED
            actual = before

        record = AuditRecord(
            actor=actor,
            mode=mode,
            outcome=outcome,
            policy_version=before.policy.version,
            proposal=proposal,
            before_digest=before_digest,
            candidate_digest=topology_digest(candidate) if candidate is not None else None,
            after_digest=topology_digest(actual),
            violations=violations,
        )
        if self._audit_log is not None:
            self._audit_log.append(record)

        return MutationResult(
            record=record,
            topology=actual.model_copy(deep=True),
            candidate=candidate.model_copy(deep=True) if candidate is not None else None,
        )


def topology_digest(topology: Topology | None) -> str | None:
    if topology is None:
        return None
    canonical = json.dumps(
        topology.model_dump(mode="json"),
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    return f"sha256:{hashlib.sha256(canonical).hexdigest()}"


def replay(initial: Topology, records: Iterable[AuditRecord]) -> Topology:
    """Reconstruct committed state and reject a tampered or divergent history."""

    current = initial.model_copy(deep=True)
    initial_violations = check_invariants(current)
    if initial_violations:
        raise ValueError("cannot replay from an invalid initial topology")

    for position, record in enumerate(records, start=1):
        current_digest = topology_digest(current)
        if record.before_digest != current_digest:
            raise ValueError(f"audit record {position} does not match replay state")
        if record.policy_version != current.policy.version:
            raise ValueError(f"audit record {position} used another policy version")

        if record.outcome == AuditOutcome.COMMITTED:
            candidate = _apply_proposal(current, record.proposal)
            violations = check_invariants(candidate)
            if violations:
                raise ValueError(f"audit record {position} replays to an invalid topology")
            if record.candidate_digest != topology_digest(candidate):
                raise ValueError(f"audit record {position} candidate digest mismatch")
            if record.after_digest != topology_digest(candidate):
                raise ValueError(f"audit record {position} committed digest mismatch")
            current = candidate
        elif record.after_digest != current_digest:
            raise ValueError(f"audit record {position} changed state without a commit")

    return current


def _apply_proposal(topology: Topology, proposal: MutationProposal) -> Topology:
    candidate = topology.model_copy(deep=True)
    for mutation in proposal.mutations:
        candidate = _apply_mutation(candidate, mutation)
    candidate.revision += 1
    return candidate


def _apply_mutation(topology: Topology, mutation: Mutation) -> Topology:
    agents = dict(topology.agents)
    edges = list(topology.edges)

    if isinstance(mutation, Spawn):
        if mutation.agent.id in agents:
            raise MutationError(f"agent {mutation.agent.id!r} already exists")
        if mutation.agent.state != AgentState.ACTIVE:
            raise MutationError("spawned agent must be active")
        agents[mutation.agent.id] = mutation.agent.model_copy(deep=True)
    elif isinstance(mutation, Retire):
        agent = agents.get(mutation.agent_id)
        if agent is None:
            raise MutationError(f"agent {mutation.agent_id!r} does not exist")
        if agent.state == AgentState.RETIRED:
            raise MutationError(f"agent {mutation.agent_id!r} is already retired")
        agents[mutation.agent_id] = agent.model_copy(update={"state": AgentState.RETIRED})
        edges = [
            edge
            for edge in edges
            if edge.source != mutation.agent_id and edge.target != mutation.agent_id
        ]
    elif isinstance(mutation, Connect):
        edge = Edge(source=mutation.source, target=mutation.target, channel=mutation.channel)
        for endpoint in (edge.source, edge.target):
            agent = agents.get(endpoint)
            if agent is None or agent.state != AgentState.ACTIVE:
                raise MutationError(f"cannot connect inactive or missing agent {endpoint!r}")
        if edge in edges:
            raise MutationError(f"edge {edge.key!r} already exists")
        edges.append(edge)
    elif isinstance(mutation, Disconnect):
        key = (mutation.source, mutation.target, mutation.channel)
        updated = [edge for edge in edges if edge.key != key]
        if len(updated) == len(edges):
            raise MutationError(f"edge {key!r} does not exist")
        edges = updated
    elif isinstance(mutation, ChangeBudget):
        agent = agents.get(mutation.agent_id)
        if agent is None or agent.state != AgentState.ACTIVE:
            raise MutationError(
                f"cannot change budget for inactive or missing agent {mutation.agent_id!r}"
            )
        agents[mutation.agent_id] = agent.model_copy(update={"budget": mutation.budget})
    else:  # pragma: no cover - the discriminated model union closes this branch
        raise MutationError(f"unsupported mutation {type(mutation).__name__}")

    return topology.model_copy(update={"agents": agents, "edges": edges}, deep=True)
