from __future__ import annotations

from types import SimpleNamespace

from emergence_engineering.llm import TopologyPlanner
from emergence_engineering.models import ChangeBudget, MutationProposal, Topology
from emergence_engineering.settings import Settings


class FakeResponses:
    def __init__(self, proposal: MutationProposal) -> None:
        self.proposal = proposal
        self.kwargs: dict[str, object] = {}

    def parse(self, **kwargs: object) -> object:
        self.kwargs = kwargs
        return SimpleNamespace(output_parsed=self.proposal)


class FakeClient:
    def __init__(self, proposal: MutationProposal) -> None:
        self.responses = FakeResponses(proposal)


def test_planner_uses_responses_api_for_typed_proposal(
    baseline: Topology,
    monkeypatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    proposal = MutationProposal(
        reason="Reduce an idle worker budget",
        expected_benefit="Lower cost",
        mutations=[ChangeBudget(agent_id="worker", budget=10_000)],
    )
    client = FakeClient(proposal)
    planner = TopologyPlanner(Settings(_env_file=None), client=client)

    result = planner.propose(baseline, "Worker utilization fell below 20 percent")

    assert result is proposal
    assert client.responses.kwargs["model"] == "gpt-5.6"
    assert client.responses.kwargs["text_format"] is MutationProposal
    assert "Worker utilization" in str(client.responses.kwargs["input"])
