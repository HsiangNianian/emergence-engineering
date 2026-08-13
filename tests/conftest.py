from __future__ import annotations

import pytest

from emergence_engineering.models import Agent, Edge, Topology, TopologyPolicy


@pytest.fixture
def baseline() -> Topology:
    return Topology(
        topology_id="test-team",
        objective="Complete and independently verify a task",
        agents={
            "planner": Agent(
                id="planner",
                role="Plan",
                capabilities=("planning",),
                budget=4_000,
            ),
            "worker": Agent(
                id="worker",
                role="Implement",
                capabilities=("coding",),
                budget=12_000,
            ),
            "reviewer": Agent(
                id="reviewer",
                role="Review",
                capabilities=("review",),
                budget=4_000,
            ),
        },
        edges=[
            Edge(source="planner", target="worker"),
            Edge(source="worker", target="reviewer"),
        ],
        policy=TopologyPolicy(
            min_active_agents=2,
            max_active_agents=4,
            max_total_agents=6,
            max_edges=8,
            max_mutations_per_proposal=4,
            max_budget_per_agent=20_000,
            max_total_active_budget=40_000,
            protected_agents=("planner",),
        ),
    )
