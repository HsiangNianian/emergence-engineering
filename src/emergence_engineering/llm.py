"""Optional OpenAI Responses API adapter for mutation proposals."""

from __future__ import annotations

import json
from typing import Protocol, cast

from openai import OpenAI

from emergence_engineering.models import MutationProposal, Topology
from emergence_engineering.settings import Settings

SYSTEM_INSTRUCTIONS = """\
You propose bounded topology mutations for a multi-agent runtime.
Adaptive topology is not automatically emergence: do not claim system-level emergence from one
centrally generated edit. Treat policy as immutable. Use only the mutation operations in the output
schema. Prefer the smallest reversible proposal supported by the supplied signal. Never propose an
edit merely to appear adaptive. A separate deterministic engine will enforce all invariants and the
proposal should normally be evaluated in shadow mode before it is eligible for application.
"""


class _Responses(Protocol):
    def parse(self, **kwargs: object) -> object: ...


class _Client(Protocol):
    responses: _Responses


class TopologyPlanner:
    """Generate a typed proposal; it does not apply or authorize that proposal."""

    def __init__(self, settings: Settings, client: _Client | None = None) -> None:
        self.settings = settings
        if client is None:
            api_key = settings.require_openai_api_key()
            if settings.openai_baseurl is None:
                client = cast(_Client, OpenAI(api_key=api_key))
            else:
                client = cast(
                    _Client,
                    OpenAI(api_key=api_key, base_url=str(settings.openai_baseurl)),
                )
        self.client = client

    def propose(self, topology: Topology, signal: str) -> MutationProposal:
        payload = {
            "signal": signal,
            "topology": topology.model_dump(mode="json"),
        }
        response = self.client.responses.parse(
            model=self.settings.openai_model,
            instructions=SYSTEM_INSTRUCTIONS,
            input=json.dumps(payload, sort_keys=True),
            text_format=MutationProposal,
        )
        proposal = getattr(response, "output_parsed", None)
        if not isinstance(proposal, MutationProposal):
            raise ValueError("OpenAI response did not contain a parsed mutation proposal")
        return proposal
