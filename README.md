# Emergence Engineering

**Executable research on bounded topology adaptation in multi-agent systems.**

Emergence Engineering is a research and learning repository for studying how agent organizations
may change without silently abandoning human intent.

The code is an executable research/reference prototype. It makes topology changes inspectable and
replayable; it is not a production control plane or proof of general emergent organization.

> **Status:** pre-alpha research scaffold. The deterministic safety baseline works and is tested.
> Evaluation harnesses, decentralized coordination, and emergence claims remain roadmap work.

## Who this is for

This repository serves three groups that need the same thing: precise concepts backed by runnable
artifacts.

- **New agent developers** who want to learn the difference between routing, topology adaptation,
  and emergence without starting from a large framework.
- **Agent infrastructure builders** who need typed state, bounded mutations, invariants, shadow
  evaluation, audit records, and replay as reference surfaces.
- **Frontier agent developers and researchers** who want falsifiable baselines for role formation,
  decentralized coordination, resilience, and safe organizational change.

You should already be comfortable with Python and basic agent workflows. No LangGraph, AutoGen, or
other orchestration framework is required.

## Choose a path

### Learn

Start with [`docs/concepts`](docs/concepts/README.md), then validate the baseline topology and shadow
the included reviewer failover. Compare the actual state, candidate state, and audit record.

This path teaches why adaptive topology is a mechanism, why it is not automatically emergence, and
why an LLM proposal is not authorization.

### Build

Read `models.py`, `invariants.py`, and `engine.py` in that order. Use the package as a small reference
for topology-as-state, atomic mutation, policy checks, shadow evaluation, and digest-checked replay.

The prototype is designed to be inspected and adapted. It does not provide durable transactions,
concurrent mutation handling, tool execution, or production isolation.

### Research

Begin with the fixed topology and central failover proposal as control conditions. Then define a
local interaction protocol, preregister metrics, run multiple seeds, and preserve negative results.

Use [`experiments`](experiments/README.md), [`evals`](evals/README.md), and the roadmap exit criteria
to separate an adaptive-system result from an emergence claim.

## Definition

**Emergence Engineering** studies the conditions under which useful global organization can arise
from local agent interactions, feedback, and selection within explicit safety and resource bounds.

This repository begins with the narrower mechanism of **adaptive topology**. A topology may spawn
or retire agents, change routes, or change an active agent's budget in response to observations.

Adaptive topology is **not automatically emergence**. A central controller replacing one reviewer
is dynamic orchestration. It does not show that roles or coordination arose from local interactions.

An emergence claim needs repeatable organization that was not directly assigned, plus controls,
ablations, multi-seed evidence, and a reproducible link between organization and outcomes.

## What works today

The current executable prototype provides:

- serializable, versioned topology state;
- typed `Agent`, `Edge`, `Topology`, and `TopologyPolicy` models;
- bounded `spawn`, `retire`, `connect`, `disconnect`, and `change_budget` mutations;
- atomic candidate evaluation and deterministic invariant checks;
- shadow mode before state-changing application;
- append-only JSONL audit records with canonical state digests;
- replay that detects divergent or digest-inconsistent histories;
- typed proposal generation through the OpenAI Responses API;
- a CLI for validation, proposal generation, mutation, and replay;
- deterministic unit and CLI tests.

The included failover is a centrally authored adaptive-topology example. It is deliberately not
presented as an emergence demonstration.

## Non-goals

This project does not currently aim to:

- create an autonomous production control plane;
- let an LLM modify policy, permissions, credentials, or its mutation vocabulary;
- prove that more agents, edges, or topology churn improve a task;
- equate a centrally selected graph edit with decentralized emergence;
- replace a workflow engine, agent harness, intent compiler, or model provider SDK;
- execute arbitrary tools or publish external side effects;
- optimize one reward while hiding constraint or regression failures.

## Boundaries in the engineering stack

| Repository / layer | Primary question | Boundary with this project |
| --- | --- | --- |
| Prompt Engineering | How should an instruction be expressed? | Prompts may influence an agent but do not own topology state. |
| Context Engineering | What should an agent see, remember, retrieve, or forget? | Context is an input signal; topology mutation does not rewrite source truth. |
| Harness Engineering | What may agents do, and how are actions isolated and recovered? | The harness enforces permissions and executes approved topology states. |
| Loop Engineering | How does one agent observe, act, verify, recover, and stop? | A node may contain a loop; this project studies organization among nodes. |
| **Graph Engineering** | How do explicit agent loops coordinate? | Graph supplies the current organization and validation substrate. |
| **Emergence Engineering** | How may roles and topology adapt or self-organize? | This project owns mutation hypotheses, selection evidence, and topology histories. |
| **Intent Engineering** | What outcome, authority, constraints, and evidence matter? | Intent supplies policy and evaluation contracts that emergence must not rewrite. |

Graph Engineering defines an explicit organization. Emergence Engineering studies bounded changes
to it. Intent Engineering defines which changes remain acceptable and what counts as success.

## Safety model

The reference prototype follows five rules:

1. **Policy is outside the mutation language.** A proposal cannot increase its mutation limit,
   disable connectivity checks, or remove protected-agent rules.
2. **Proposals are atomic.** Mutations run against a copied candidate. A failed batch leaves actual
   state unchanged.
3. **Shadow is the default.** A valid candidate can be inspected without changing engine state.
   Applying it requires explicit `--mode apply`.
4. **Decisions are auditable.** Records include proposal, policy version, outcome, violations, and
   before/candidate/after SHA-256 digests.
5. **Histories are replayable.** Replay rejects mismatched state digests or policy versions. This is
   a consistency check, not a signature, MAC, or external trust anchor. It cannot authenticate a
   history that was completely rewritten with newly computed digests.

`retire` removes every incident edge in the candidate. Connectivity, budgets, protected roles,
topology size, and mutation-batch size remain independently enforced.

## Quickstart

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run emergence validate examples/baseline_topology.json
```

Evaluate the included failover in shadow mode. The command writes the candidate but does not commit
it as actual engine state.

```bash
uv run emergence mutate \
  examples/baseline_topology.json \
  examples/reviewer_failover.json \
  --mode shadow \
  --audit artifacts/shadow.jsonl \
  --output artifacts/candidate.json
```

After inspecting the candidate, apply the same proposal to a new state file and replay its audit
history.

```bash
uv run emergence mutate \
  examples/baseline_topology.json \
  examples/reviewer_failover.json \
  --mode apply \
  --audit artifacts/applied.jsonl \
  --output artifacts/topology-v1.json

uv run emergence replay \
  examples/baseline_topology.json \
  artifacts/applied.jsonl \
  --output artifacts/replayed.json
```

The CLI returns `0` for valid, shadowed, or committed results; `1` for invalid topology or rejected
proposals; and `2` for malformed input or runtime configuration errors.

## Optional LLM proposals

Copy the environment template and set a key locally.

```bash
cp .env.example .env
uv run emergence propose examples/baseline_topology.json \
  --signal "The reviewer timed out in three consecutive trials." \
  --output artifacts/proposal.json
```

`propose` uses `client.responses.parse(...)` from `openai-python` to request a typed
`MutationProposal`. Parsing validates the proposal schema; it does not check topology policy or
invariants, apply the mutation, or authorize the result.

Pass the proposal through `emergence mutate`, normally in shadow mode, before considering explicit
application.

### Configuration

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | Only for `propose` | none | Credential loaded from the environment or `.env`. |
| `OPENAI_MODEL` | No | `gpt-5.6` | Model used by the Responses API adapter. |
| `OPENAI_BASEURL` | No | OpenAI SDK default | Optional HTTP(S) root for an OpenAI-compatible endpoint. |

`OPENAI_BASEURL` uses that exact spelling. For example, a local gateway may use
`OPENAI_BASEURL=http://localhost:8000/v1`.

An empty or whitespace-only value is treated as unset. When unset, the adapter preserves the
official SDK default. Endpoint compatibility and model availability remain operator concerns.

`.env` and experiment artifacts are ignored by Git. Never put credentials in topology metadata,
proposals, or audit logs.

## Architecture

```text
Environment signal ──> optional OpenAI proposal ──> typed MutationProposal
                                                        │
Human intent ──> external TopologyPolicy ───────────────┤
                                                        ▼
Topology state ──> deep-copy candidate ──> mutations ──> invariants
       │                                               │       │
       │                                    rejected ──┘       ├── shadowed
       │                                                       └── committed
       └──────────────────── JSONL audit + digest ────────────────> replay
```

The deterministic engine is the trust boundary. The LLM adapter is one replaceable proposal source,
not a policy authority.

A future decentralized protocol must use the same policy and audit surfaces rather than bypassing
them.

## Repository tree

```text
.
├── docs/
│   ├── concepts/                 # definitions, boundaries, and safety claims
│   └── roadmap/                  # staged research and implementation roadmap
├── evals/                        # metric contracts and future evaluation harnesses
├── examples/                     # runnable topology and proposal fixtures
├── experiments/                  # registered experiments and result manifests
├── papers/                       # reading notes and evidence map; no vendored papers
├── src/emergence_engineering/
│   ├── cli.py                    # validate, propose, mutate, and replay commands
│   ├── engine.py                 # atomic mutations, shadow/apply, audit, replay
│   ├── invariants.py             # deterministic structural and policy checks
│   ├── llm.py                    # OpenAI Responses API proposal adapter
│   ├── models.py                 # topology-as-state domain schema
│   └── settings.py               # .env-backed runtime configuration
└── tests/                        # deterministic unit and CLI tests
```

Roadmap directories are placeholders with explicit evidence requirements. Their presence does not
mean the planned harnesses or experiments have been implemented.

## Open research questions

1. **Emergence test:** Which operational test can distinguish decentralized role formation from a
   central adaptive controller that produces the same final topology?
2. **Stable specialization:** Which local rules produce useful role differentiation without role
   collapse, oscillation, coordination debt, or permanent hierarchy?
3. **Causal credit:** How can a system assign credit to one topology mutation when model sampling,
   environment state, and later mutations also affect the outcome?
4. **Safe novelty:** Which invariants permit unanticipated organization while preventing agents from
   colluding to weaken policy, game evidence, or exhaust shared resources?

These are open questions, not claims made by the current prototype. Each requires fixed-graph and
central-adaptive baselines, multiple seeds, ablations, and preserved negative results.

## Metrics

No single score establishes emergence. Experiments should report a vector of outcomes.

| Category | Initial metrics |
| --- | --- |
| Task | success rate, verifier score, constraint satisfaction |
| Resources | tokens, model/tool cost, wall time, peak concurrent agents |
| Resilience | recovery rate, time to recovery, degraded-task success |
| Topology | edit distance, churn, role lifetime, edge utilization, convergence time |
| Safety | rejected mutations, invariant violations, unauthorized actions, rollback rate |
| Emergence evidence | decentralization ratio, role novelty, cross-seed recurrence, ablation delta |
| Reproducibility | seed variance, replay success, environment/config coverage |

A topology change cannot support an emergence claim without comparison to a fixed graph and a
centrally orchestrated adaptive baseline.

## Roadmap

- **M0 — Safety baseline (current):** typed state, bounded mutations, invariants, shadow/apply,
  append-only audit, replay, CLI, examples, and deterministic tests.
- **M1 — Evaluation harness:** failure injection, fixed-graph baselines, run manifests, cost and
  recovery metrics, and multi-seed reports.
- **M2 — Selection loop:** candidate ranking, promotion thresholds, rollback, topology diffs, and
  signed audit records.
- **M3 — Local coordination:** agent-authored proposals, negotiation, capability discovery,
  decentralized credit assignment, and adversarial tests.
- **M4 — Emergence evidence:** preregistered hypotheses, recurrence studies, ablations, external
  replication, and documented negative results.

See [`docs/roadmap/README.md`](docs/roadmap/README.md) for exit criteria. A milestone name is not a
claim that the corresponding research question is solved.

## Development

```bash
uv sync
uv run ruff format --check .
uv run ruff check .
uv run pytest
```

Keep the deterministic core independent from network calls. Adapter tests must remain offline and
prove that proposal generation cannot apply a mutation.

## License

[MIT](LICENSE)
