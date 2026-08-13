# Roadmap and exit criteria

This roadmap is organized around falsifiable capabilities, not feature volume.

## M0: deterministic safety baseline

Exit criteria:

- typed topology and closed mutation schema;
- atomic apply and default shadow evaluation;
- structural, budget, connectivity, and protected-agent invariants;
- append-only audit records and digest-checked replay;
- network-free deterministic tests and one runnable example.

## M1: experiment and evaluation harness

Planned artifacts:

- versioned run manifest and environment-signal schema;
- latency, API failure, quality degradation, tool loss, and budget-reduction injectors;
- fixed graph and central adaptive-controller baselines;
- multi-seed aggregation for task, cost, recovery, topology, and safety metrics.

Exit criterion: one benchmark can be reproduced from a committed manifest and produces a comparison
report including negative or inconclusive results.

## M2: controlled promotion and rollback

Planned artifacts:

- candidate scorer with multi-objective evidence;
- topology diff and causal trace views;
- explicit promotion policy, canary window, rollback trigger, and signed records;
- concurrency and stale-proposal handling.

Exit criterion: injected regressions are detected and rolled back without policy violations.

## M3: decentralized organization

Planned artifacts:

- local capability discovery and negotiation protocol;
- agent-authored proposals without a privileged topology planner;
- incentive and adversarial test suites;
- decentralized credit assignment.

Exit criterion: results beat central adaptive baselines under preregistered conditions without
increasing constraint violations.

## M4: replicated emergence evidence

Planned artifacts:

- preregistered emergence hypotheses and thresholds;
- ablation and recurrence studies across tasks and model families;
- external replication package;
- documented failure modes and negative results.

Exit criterion: an independent implementation reproduces a claimed organizational pattern and its
measured benefit.
