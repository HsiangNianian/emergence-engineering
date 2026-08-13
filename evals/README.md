# Evaluations

Evaluation code will turn experiment traces into comparable, versioned reports.

The first harness should measure task success, verifier score, token/cost budget, latency, recovery
time, topology edit distance, role churn, invariant violations, and replay success. Emergence studies
must additionally report decentralization, cross-seed recurrence, and an ablation delta against both
fixed and centrally adaptive baselines.

Metric definitions must specify units, aggregation, missing-data behavior, and the threshold chosen
before a run. A dashboard screenshot alone is not an evaluation artifact.
