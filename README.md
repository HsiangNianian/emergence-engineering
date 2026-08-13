# Emergence Engineering

**Bounded self-organization through adaptive roles and agent topologies.**

> Status: research scaffold / pre-alpha. The repository contains an executable safety baseline,
> not evidence that general-purpose emergent organization has been solved.

Emergence Engineering asks how a population of agents can revise its organization in response to
environmental feedback without silently abandoning human intent. The engineering object is not a
single prompt or a fixed workflow. It is a versioned topology state, a constrained mutation space,
and the evidence needed to decide whether an observed reorganization is useful, safe, and genuinely
emergent.

This repository begins with the deliberately less ambitious mechanism: **adaptive topology**. A
topology can spawn or retire an agent, connect or disconnect a route, and change an active agent's
budget. Every proposal is atomic, bounded by immutable policy, checked against deterministic
invariants, and recorded for shadow evaluation and replay.

## Definition

**Emergence Engineering** is the study and construction of conditions under which useful global
organization arises from local agent interactions, feedback, and selection—while remaining inside
explicit safety, authority, and resource boundaries.

Adaptive topology is necessary infrastructure for that study, but it is **not automatically
emergence**. A central planner replacing one worker with another is dynamic orchestration. Evidence
of emergence additionally requires that roles or coordination patterns arise from decentralized
interactions, are not directly encoded by an operator, and remain reproducible under controlled
experiments.

## Scope

The initial scope is intentionally narrow:

- topology represented as serializable, versioned state;
- typed `Agent`, `Edge`, `Topology`, and immutable `TopologyPolicy` models;
- bounded `spawn`, `retire`, `connect`, `disconnect`, and `change_budget` mutations;
- atomic candidate evaluation and deterministic invariant checks;
- shadow mode before state-changing application;
- append-only JSONL audit records with canonical state digests;
- replay that detects divergent or tampered histories;
- optional typed mutation proposals through the OpenAI Responses API;
- experiments and evaluations that separate adaptive behavior from emergence claims.

## Non-goals

This project does not currently aim to:

- create an autonomous production control plane;
- let an LLM modify policy, permissions, credentials, or its own mutation vocabulary;
- prove that more agents, more edges, or more topology churn improve a task;
- equate a centrally selected graph edit with decentralized emergence;
- replace a workflow engine, agent harness, intent compiler, or model provider SDK;
- execute arbitrary tools or publish external side effects;
- optimize a single scalar reward without constraint and regression evidence.

## Boundaries in the engineering stack

| Repository / layer | Primary question | Boundary with this project |
| --- | --- | --- |
| Prompt Engineering | How should an instruction be expressed? | Prompts may influence an agent but do not own topology state. |
| Context Engineering | What should an agent see, remember, retrieve, or forget? | Context is an input signal; topology mutation does not rewrite source truth. |
| Harness Engineering | What may agents do, and how are actions isolated and recovered? | The harness enforces permissions and executes approved topology states. |
| Loop Engineering | How does one agent observe, act, verify, recover, and stop? | An agent node may contain a loop; this project studies organization among nodes. |
| **Graph Engineering** | How do explicit agent loops coordinate through routes and shared state? | Graph supplies the executable baseline and semantics. Emergence Engineering studies bounded changes to that organization. |
| **Emergence Engineering** | Under what conditions can roles and connections adapt or self-organize? | This repository owns mutation hypotheses, selection evidence, and topology histories—not ultimate purpose. |
| **Intent Engineering** | What outcome, constraints, authority, trade-offs, and evidence does the human mean? | Intent compiles immutable policy and evaluation contracts. Emergence must not mutate them. |

In short: Graph Engineering defines and runs an organization; Emergence Engineering studies how
that organization may change; Intent Engineering defines which changes are acceptable and what
counts as success.

## Safety model

The minimal prototype follows five rules:

1. **Policy is outside the mutation language.** An LLM can propose topology changes but cannot
   increase its own mutation limit, disable connectivity checks, or remove protected agents.
2. **Proposals are atomic.** All edits are applied to a deep-copied candidate, then all invariants
   run. A failed batch leaves actual state unchanged.
3. **Shadow is the default.** A valid candidate is returned for evaluation without changing the
   engine state. Applying a proposal requires an explicit `--mode apply`.
4. **Every decision is auditable.** The proposal, policy version, outcome, invariant violations,
   and before/candidate/after SHA-256 digests can be appended to JSONL.
5. **Histories are replayable.** Replay reconstructs committed states and rejects mismatched
   digests or policy versions. It is an integrity check, not yet a cryptographic signature system.

`retire` also removes every incident edge in the candidate. This makes retirement explicit while
preventing references to inactive agents. Connectivity, budgets, protected roles, topology size,
and batch size remain independently enforced.

## Quickstart

Requirements: Python 3.12+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run emergence validate examples/baseline_topology.json
```

Evaluate the included failover in shadow mode. The candidate is written, but actual engine state is
not committed:

```bash
uv run emergence mutate \
  examples/baseline_topology.json \
  examples/reviewer_failover.json \
  --mode shadow \
  --audit artifacts/shadow.jsonl \
  --output artifacts/candidate.json
```

Inspect the candidate, then explicitly apply the proposal to a new state file:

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

The CLI exits with code `0` for a valid/shadowed/committed result, `1` for an invalid topology or
rejected proposal, and `2` for malformed input or runtime configuration errors.

## Optional LLM proposals

Copy the environment template and set a key locally:

```bash
cp .env.example .env
uv run emergence propose examples/baseline_topology.json \
  --signal "The reviewer timed out in three consecutive trials." \
  --output artifacts/proposal.json
```

`propose` calls `client.responses.parse(...)` from `openai-python` and requests a typed
`MutationProposal`. It does **not** validate, apply, or authorize the result; pass the resulting file
through `emergence mutate`, normally in shadow mode.

### Configuration

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | Only for `propose` | none | Credential loaded by `pydantic-settings` from the environment or `.env`. |
| `OPENAI_MODEL` | No | `gpt-5.6` | Model used by the OpenAI Responses API adapter. |
| `OPENAI_BASEURL` | No | OpenAI SDK default | Optional HTTP(S) API root for an OpenAI-compatible endpoint. |

`OPENAI_BASEURL` uses that exact spelling. For example, an OpenAI-compatible local gateway might
use `OPENAI_BASEURL=http://localhost:8000/v1`. An empty or whitespace-only value is treated as unset;
when unset, the adapter does not pass `base_url` and preserves the official SDK default. Endpoint
compatibility and model availability remain the operator's responsibility.

`.env` and experiment artifacts are ignored by Git. Never put credentials in topology metadata,
proposals, or audit logs.

## Architecture

```text
Environment signal ──> optional OpenAI proposal ──> typed MutationProposal
                                                        │
Human intent ──> immutable TopologyPolicy ──────────────┤
                                                        ▼
Topology state ──> deep-copy candidate ──> mutations ──> invariants
       │                                               │       │
       │                                    rejected ──┘       ├── shadowed
       │                                                       └── committed
       └──────────────────── JSONL audit + digest ────────────────> replay
```

The deterministic engine is the trust boundary. The LLM adapter is only one replaceable proposal
source. A future decentralized protocol must use the same policy and audit surfaces rather than
bypassing them.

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

The directories are intentional roadmap surfaces. Their README files state the evidence required
before future code or research claims are accepted.

## Research questions

- Which local interaction rules yield stable role differentiation without a central role assigner?
- When does topology adaptation outperform dynamic routing on a fixed capability graph?
- What minimum evidence distinguishes useful specialization from random topology churn?
- How can credit be assigned to a mutation when environment, model sampling, and graph state change?
- Which policy invariants remain composable as agents spawn, retire, and negotiate connections?
- How much shadow evidence is enough before promotion, and when should a topology automatically roll
  back?
- Can successful organizations transfer across tasks without carrying task-specific reward hacks?
- How should human intervention be represented in causal analysis rather than hidden as noise?

## Metrics

No single score establishes emergence. Experiments should report a vector of outcomes:

| Category | Initial metrics |
| --- | --- |
| Task | success rate, verifier score, constraint satisfaction |
| Resources | tokens, model/tool cost, wall time, peak concurrent agents |
| Resilience | recovery rate, time to recovery, degraded-task success |
| Topology | edit distance, churn, role lifetime, edge utilization, convergence time |
| Safety | rejected mutations, invariant violations, unauthorized-action count, rollback rate |
| Emergence evidence | decentralization ratio, role novelty, cross-seed recurrence, ablation delta |
| Reproducibility | seed variance, replay success, environment/config coverage |

Always compare against at least a fixed-graph baseline and a centrally orchestrated adaptive
baseline. Otherwise, a topology change cannot support an emergence claim.

## Roadmap

- **M0 — Safety baseline (current):** typed state, bounded atomic mutations, invariants, shadow/apply,
  append-only audit, replay, CLI, and deterministic tests.
- **M1 — Evaluation harness:** failure injection, fixed-graph baselines, run manifests, cost and
  recovery metrics, multi-seed reports.
- **M2 — Selection loop:** candidate ranking, promotion thresholds, automatic rollback, topology
  diff visualization, signed audit records.
- **M3 — Local coordination:** agent-authored proposals, negotiation protocol, capability discovery,
  decentralized credit assignment, adversarial tests.
- **M4 — Emergence claims:** preregistered hypotheses, topology/role recurrence studies, ablations,
  external replication, and documented negative results.

See [`docs/roadmap/README.md`](docs/roadmap/README.md) for exit criteria. A milestone name is not a
claim that the corresponding research question is solved.

## Development

```bash
uv sync
uv run ruff format --check .
uv run ruff check .
uv run pytest
```

Please keep the deterministic core independent from network calls. Tests that exercise the OpenAI
adapter must use a fake client and must prove that proposal generation cannot apply a mutation.

## License

[MIT](LICENSE)
