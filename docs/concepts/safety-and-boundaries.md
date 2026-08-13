# Safety and boundaries

The prototype separates proposal, authorization, execution, and evaluation:

- any actor—including an LLM—may produce a typed proposal;
- `TopologyPolicy` bounds what can be represented and committed;
- the deterministic engine creates and validates a candidate;
- shadow mode exposes the candidate without changing actual state;
- an explicit operator choice is required for apply mode;
- audit records preserve inputs, outcomes, violations, and state digests;
- replay checks that committed history still produces the recorded state.

The current engine does not execute agent tools. A production harness must separately enforce
network, filesystem, credential, and publication authority. A topologically valid candidate is not
therefore authorized to perform real-world effects.

Open questions include signed logs, concurrent proposals, durable transactions, rollback, policy
migration, provenance for signals, malicious agents, and privacy-preserving evaluation.
