"""Command-line interface for validation, shadowing, application, and replay."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pydantic import BaseModel, ValidationError

from emergence_engineering.engine import AuditLog, TopologyEngine, replay
from emergence_engineering.invariants import check_invariants
from emergence_engineering.llm import TopologyPlanner
from emergence_engineering.models import MutationMode, MutationProposal, Topology
from emergence_engineering.settings import Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="emergence",
        description="Experiment with bounded adaptive agent topologies.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    validate_parser = subparsers.add_parser("validate", help="validate a topology")
    validate_parser.add_argument("topology", type=Path)

    mutate_parser = subparsers.add_parser("mutate", help="evaluate a mutation proposal")
    mutate_parser.add_argument("topology", type=Path)
    mutate_parser.add_argument("proposal", type=Path)
    mutate_parser.add_argument(
        "--mode",
        choices=[mode.value for mode in MutationMode],
        default=MutationMode.SHADOW.value,
    )
    mutate_parser.add_argument("--actor", default="cli-operator")
    mutate_parser.add_argument("--audit", type=Path)
    mutate_parser.add_argument(
        "--output",
        type=Path,
        help="write committed state, or the candidate state when shadowing",
    )

    propose_parser = subparsers.add_parser(
        "propose",
        help="ask the OpenAI Responses API for a typed proposal (does not apply it)",
    )
    propose_parser.add_argument("topology", type=Path)
    propose_parser.add_argument("--signal", required=True)
    propose_parser.add_argument("--output", type=Path)

    replay_parser = subparsers.add_parser("replay", help="replay a JSONL audit trail")
    replay_parser.add_argument("initial_topology", type=Path)
    replay_parser.add_argument("audit", type=Path)
    replay_parser.add_argument("--output", type=Path)

    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            return _validate(args.topology)
        if args.command == "mutate":
            return _mutate(args)
        if args.command == "propose":
            return _propose(args)
        if args.command == "replay":
            return _replay(args)
    except (OSError, ValueError, ValidationError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    raise AssertionError(f"unhandled command: {args.command}")


def _validate(path: Path) -> int:
    topology = _read_model(path, Topology)
    violations = check_invariants(topology)
    print(
        json.dumps(
            {
                "topology_id": topology.topology_id,
                "revision": topology.revision,
                "valid": not violations,
                "violations": [item.model_dump(mode="json") for item in violations],
            },
            indent=2,
        )
    )
    return 0 if not violations else 1


def _mutate(args: argparse.Namespace) -> int:
    topology = _read_model(args.topology, Topology)
    proposal = _read_model(args.proposal, MutationProposal)
    audit_log = AuditLog(args.audit) if args.audit is not None else None
    engine = TopologyEngine(topology, audit_log=audit_log)
    result = engine.evaluate(
        proposal,
        mode=MutationMode(args.mode),
        actor=args.actor,
    )
    print(result.record.model_dump_json(indent=2))

    if args.output is not None and result.candidate is not None:
        selected = result.topology if result.record.outcome == "committed" else result.candidate
        _write_model(args.output, selected)
    return 1 if result.record.outcome == "rejected" else 0


def _propose(args: argparse.Namespace) -> int:
    topology = _read_model(args.topology, Topology)
    violations = check_invariants(topology)
    if violations:
        raise ValueError("refusing to propose changes for an invalid topology")
    proposal = TopologyPlanner(Settings()).propose(topology, args.signal)
    rendered = proposal.model_dump_json(indent=2)
    if args.output is None:
        print(rendered)
    else:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 0


def _replay(args: argparse.Namespace) -> int:
    initial = _read_model(args.initial_topology, Topology)
    topology = replay(initial, AuditLog(args.audit).read())
    if args.output is None:
        print(topology.model_dump_json(indent=2))
    else:
        _write_model(args.output, topology)
    return 0


def _read_model[ModelT: BaseModel](path: Path, model: type[ModelT]) -> ModelT:
    return model.model_validate_json(path.read_text(encoding="utf-8"))


def _write_model(path: Path, model: BaseModel) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(model.model_dump_json(indent=2) + "\n", encoding="utf-8")
