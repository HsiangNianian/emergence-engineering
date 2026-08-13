from emergence_engineering.invariants import check_invariants
from emergence_engineering.models import Edge, Topology


def test_valid_topology_has_no_violations(baseline: Topology) -> None:
    assert check_invariants(baseline) == []


def test_reports_dangling_duplicate_and_connectivity_violations(baseline: Topology) -> None:
    invalid = baseline.model_copy(
        update={
            "edges": [
                Edge(source="planner", target="missing"),
                Edge(source="planner", target="missing"),
            ]
        },
        deep=True,
    )

    codes = {violation.code for violation in check_invariants(invalid)}

    assert {"DANGLING_EDGE", "DUPLICATE_EDGE", "TOPOLOGY_DISCONNECTED"} <= codes


def test_agent_dictionary_key_must_match_agent_id(baseline: Topology) -> None:
    agents = dict(baseline.agents)
    agents["unexpected"] = agents.pop("reviewer")
    invalid = baseline.model_copy(update={"agents": agents}, deep=True)

    violations = check_invariants(invalid)

    assert any(violation.code == "AGENT_KEY_MISMATCH" for violation in violations)
