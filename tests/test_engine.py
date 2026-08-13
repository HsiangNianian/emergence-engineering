from __future__ import annotations

from pathlib import Path

import pytest

from emergence_engineering.engine import AuditLog, TopologyEngine, replay, topology_digest
from emergence_engineering.models import (
    Agent,
    AgentState,
    AuditOutcome,
    ChangeBudget,
    Connect,
    MutationMode,
    MutationProposal,
    Retire,
    Spawn,
    Topology,
)


def failover_proposal() -> MutationProposal:
    return MutationProposal(
        reason="The primary reviewer repeatedly timed out",
        expected_benefit="Restore independent review",
        evidence=("timeouts=3",),
        mutations=[
            Spawn(
                agent=Agent(
                    id="fallback-reviewer",
                    role="Review",
                    capabilities=("review",),
                    budget=5_000,
                )
            ),
            Connect(source="worker", target="fallback-reviewer"),
            Retire(agent_id="reviewer"),
        ],
    )


def test_shadow_produces_candidate_without_changing_actual_topology(baseline: Topology) -> None:
    before_digest = topology_digest(baseline)
    engine = TopologyEngine(baseline)

    result = engine.evaluate(failover_proposal())

    assert result.record.outcome == AuditOutcome.SHADOWED
    assert result.record.mode == MutationMode.SHADOW
    assert topology_digest(engine.topology) == before_digest
    assert result.candidate is not None
    assert result.candidate.revision == 1
    assert result.candidate.agents["reviewer"].state == AgentState.RETIRED
    assert result.candidate.agents["fallback-reviewer"].state == AgentState.ACTIVE
    assert all("reviewer" not in (edge.source, edge.target) for edge in result.candidate.edges)


def test_apply_is_audited_and_replayable(baseline: Topology, tmp_path: Path) -> None:
    audit_log = AuditLog(tmp_path / "audit.jsonl")
    engine = TopologyEngine(baseline, audit_log=audit_log)

    result = engine.evaluate(failover_proposal(), mode=MutationMode.APPLY, actor="test")
    reconstructed = replay(baseline, audit_log.read())

    assert result.record.outcome == AuditOutcome.COMMITTED
    assert topology_digest(reconstructed) == topology_digest(result.topology)
    assert reconstructed == engine.topology


def test_over_budget_candidate_is_rejected_atomically(baseline: Topology) -> None:
    engine = TopologyEngine(baseline)
    proposal = MutationProposal(
        reason="Try a larger worker budget",
        expected_benefit="More capacity",
        mutations=[ChangeBudget(agent_id="worker", budget=20_001)],
    )

    result = engine.evaluate(proposal, mode=MutationMode.APPLY)

    assert result.record.outcome == AuditOutcome.REJECTED
    assert result.record.after_digest == result.record.before_digest
    assert engine.topology == baseline
    assert {violation.code for violation in result.record.violations} == {"AGENT_BUDGET_EXCEEDED"}


def test_protected_agent_cannot_be_retired(baseline: Topology) -> None:
    proposal = MutationProposal(
        reason="Remove central planning",
        expected_benefit="Reduce latency",
        mutations=[Retire(agent_id="planner")],
    )

    result = TopologyEngine(baseline).evaluate(proposal, mode=MutationMode.APPLY)

    assert result.record.outcome == AuditOutcome.REJECTED
    assert any(
        violation.code == "PROTECTED_AGENT_INACTIVE" for violation in result.record.violations
    )


def test_replay_rejects_tampered_digest(baseline: Topology, tmp_path: Path) -> None:
    audit_log = AuditLog(tmp_path / "audit.jsonl")
    result = TopologyEngine(baseline, audit_log=audit_log).evaluate(
        failover_proposal(),
        mode=MutationMode.APPLY,
    )
    tampered = result.record.model_copy(update={"after_digest": "sha256:not-the-state"})

    with pytest.raises(ValueError, match="committed digest mismatch"):
        replay(baseline, [tampered])
