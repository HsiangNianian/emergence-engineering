# Adaptive topology

Adaptive topology means the runtime organization is represented as state and may be revised in
response to observations. This repository models revisions as bounded, typed mutations over agents,
directed edges, and per-agent budgets.

The initial mutation vocabulary is deliberately closed:

- `spawn`: add a new active agent with a declared role, capabilities, and budget;
- `retire`: make an agent inactive and remove its incident edges;
- `connect`: add one typed directed route between active agents;
- `disconnect`: remove one exact typed route;
- `change_budget`: replace one active agent's budget.

A proposal is evaluated atomically against `TopologyPolicy`. Policy is part of the topology snapshot
for reproducibility but is not a legal mutation target. Expanding this vocabulary requires a threat
model, invariant coverage, and replay compatibility.

Adaptive topology alone says nothing about who proposed the edit or whether it improved the task.
It is a mechanism, not a success metric and not an emergence claim.
