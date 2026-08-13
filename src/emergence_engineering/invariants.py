"""Safety invariants for candidate topology states."""

from __future__ import annotations

from collections import Counter

from emergence_engineering.models import AgentState, InvariantViolation, Topology


def check_invariants(topology: Topology) -> list[InvariantViolation]:
    """Return every policy or structural violation found in ``topology``."""

    policy = topology.policy
    violations: list[InvariantViolation] = []
    active = {
        agent_id: agent
        for agent_id, agent in topology.agents.items()
        if agent.state == AgentState.ACTIVE
    }

    for key, agent in topology.agents.items():
        if key != agent.id:
            violations.append(
                InvariantViolation(
                    code="AGENT_KEY_MISMATCH",
                    message=f"agent map key {key!r} does not match agent id {agent.id!r}",
                    path=f"agents.{key}",
                )
            )

    if len(active) < policy.min_active_agents:
        violations.append(
            InvariantViolation(
                code="TOO_FEW_ACTIVE_AGENTS",
                message=f"{len(active)} active agents is below minimum {policy.min_active_agents}",
                path="agents",
            )
        )
    if len(active) > policy.max_active_agents:
        violations.append(
            InvariantViolation(
                code="TOO_MANY_ACTIVE_AGENTS",
                message=f"{len(active)} active agents exceeds maximum {policy.max_active_agents}",
                path="agents",
            )
        )
    if len(topology.agents) > policy.max_total_agents:
        violations.append(
            InvariantViolation(
                code="TOO_MANY_TOTAL_AGENTS",
                message=f"{len(topology.agents)} agents exceeds maximum {policy.max_total_agents}",
                path="agents",
            )
        )

    total_budget = sum(agent.budget for agent in active.values())
    if total_budget > policy.max_total_active_budget:
        violations.append(
            InvariantViolation(
                code="ACTIVE_BUDGET_EXCEEDED",
                message=(
                    f"active budget {total_budget} exceeds maximum {policy.max_total_active_budget}"
                ),
                path="agents",
            )
        )
    for agent_id, agent in active.items():
        if agent.budget > policy.max_budget_per_agent:
            violations.append(
                InvariantViolation(
                    code="AGENT_BUDGET_EXCEEDED",
                    message=(
                        f"agent {agent_id!r} budget {agent.budget} exceeds maximum "
                        f"{policy.max_budget_per_agent}"
                    ),
                    path=f"agents.{agent_id}.budget",
                )
            )

    if len(topology.edges) > policy.max_edges:
        violations.append(
            InvariantViolation(
                code="TOO_MANY_EDGES",
                message=f"{len(topology.edges)} edges exceeds maximum {policy.max_edges}",
                path="edges",
            )
        )

    counts = Counter(edge.key for edge in topology.edges)
    for index, edge in enumerate(topology.edges):
        if counts[edge.key] > 1:
            violations.append(
                InvariantViolation(
                    code="DUPLICATE_EDGE",
                    message=f"edge {edge.key!r} appears more than once",
                    path=f"edges.{index}",
                )
            )
        if edge.source == edge.target and not policy.allow_self_edges:
            violations.append(
                InvariantViolation(
                    code="SELF_EDGE_FORBIDDEN",
                    message=f"self-edge on {edge.source!r} is forbidden",
                    path=f"edges.{index}",
                )
            )
        for endpoint_name, endpoint in (("source", edge.source), ("target", edge.target)):
            agent = topology.agents.get(endpoint)
            if agent is None:
                violations.append(
                    InvariantViolation(
                        code="DANGLING_EDGE",
                        message=f"edge {endpoint_name} {endpoint!r} does not exist",
                        path=f"edges.{index}.{endpoint_name}",
                    )
                )
            elif agent.state != AgentState.ACTIVE:
                violations.append(
                    InvariantViolation(
                        code="EDGE_TO_INACTIVE_AGENT",
                        message=f"edge {endpoint_name} {endpoint!r} is not active",
                        path=f"edges.{index}.{endpoint_name}",
                    )
                )

    for agent_id in policy.protected_agents:
        agent = topology.agents.get(agent_id)
        if agent is None or agent.state != AgentState.ACTIVE:
            violations.append(
                InvariantViolation(
                    code="PROTECTED_AGENT_INACTIVE",
                    message=f"protected agent {agent_id!r} must exist and remain active",
                    path=f"agents.{agent_id}",
                )
            )

    if policy.require_weak_connectivity and len(active) > 1:
        _check_weak_connectivity(topology, set(active), violations)

    return _deduplicate(violations)


def _check_weak_connectivity(
    topology: Topology,
    active_ids: set[str],
    violations: list[InvariantViolation],
) -> None:
    neighbors = {agent_id: set() for agent_id in active_ids}
    for edge in topology.edges:
        if edge.source in active_ids and edge.target in active_ids:
            neighbors[edge.source].add(edge.target)
            neighbors[edge.target].add(edge.source)

    start = next(iter(active_ids))
    visited: set[str] = set()
    pending = [start]
    while pending:
        current = pending.pop()
        if current in visited:
            continue
        visited.add(current)
        pending.extend(neighbors[current] - visited)

    unreachable = sorted(active_ids - visited)
    if unreachable:
        violations.append(
            InvariantViolation(
                code="TOPOLOGY_DISCONNECTED",
                message=f"active agents are not weakly connected: {', '.join(unreachable)}",
                path="edges",
            )
        )


def _deduplicate(violations: list[InvariantViolation]) -> list[InvariantViolation]:
    seen: set[tuple[str, str, str | None]] = set()
    result: list[InvariantViolation] = []
    for violation in violations:
        key = (violation.code, violation.message, violation.path)
        if key not in seen:
            result.append(violation)
            seen.add(key)
    return result
