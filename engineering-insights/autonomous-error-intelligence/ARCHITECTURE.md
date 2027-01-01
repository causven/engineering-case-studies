# Architecture — incident-centred advisory lifecycle

## Conceptual boundaries

The planner proposes a fictional method and revision. An independent evidence source supplies an ordered history. A deterministic evaluator produces an advisory result with reason codes. A separate authority boundary (not implemented) is responsible for any operational approval. No output of the evaluator is an execution token.

![Conceptual boundaries](diagrams/architecture.svg)

## Event envelope and causality

Each event has a unique nonempty string ID, a type, context, method, and actor label. Exact type-specific fields are required. Context labels represent a pre-established scope, not authenticated tenant identifiers.

| Event | Additional fields | Meaning |
|---|---|---|
| failure | none | A recorded failure under the context and method |
| unknown | none | A recorded operation with unreconciled outcome |
| proposal | incident, revision | A correction candidate linked to one preceding failure |
| review | proposal, verdict | PASS or FAIL about an earlier candidate |
| revoke | review | Withdrawal of a preceding verdict |

The event list determines sequence, not a network timestamp. Links must target earlier events of the appropriate type in the same context and method. Duplicate IDs, including exact duplicates, are rejected rather than deduplicated. The complete supplied stream is structurally checked even for unrelated scopes; independence and revocation-actor checks apply only to the requested context/method.

## Evaluation sequence

1. Validate the request envelope and event list.
2. Replay event order, validate schema, unique IDs and causal links.
3. Filter the requested contextual scope.
4. Reject review by the proposal author or incident observer. Revocation must come from the reviewer label or the designated fictional governance label.
5. For each proposal, retain its latest review ID; never resurrect a superseded review. Revoked review IDs remain revoked.
6. If any matching unknown incident exists, HOLD. A separate reconciliation process would be needed; it is deliberately not provided.
7. For each matching failure, require at least one proposal for the exact requested revision with a current PASS review that has not been revoked.
8. Return HOLD with open incident identifiers, or ELIGIBLE_FOR_REVIEW with supporting review references. No matching incident gives the weaker NO_RECORDED_FAILURE reason.

![Lifecycle](diagrams/lifecycle.svg)

A different valid proposal for the same failure can continue to support the requested revision if another proposal is withdrawn. The policy does not adjudicate competing remedial hypotheses or compare code semantics; this is a stated modelling choice. A fresh review event after revocation is accepted only as a distinct new observation, not a retry or restoration of the withdrawn event. There is no actual execution to retry.

## Comparator

The latest-outcome comparator observes matching failure/unknown and review events, then returns the latest outcome, or eligibility if no matching outcome exists. It intentionally ignores revision and provenance. This isolates the incremental effect of incident-specific lifecycle reasoning and is not a claim about competing commercial systems.

## Complexity and boundaries

Single replay uses dictionaries and sets; under normal hash-table behavior the processing cost is linear in event count and memory is linear in retained IDs. This is an in-memory replay, not an event database, an append-only storage guarantee or a distributed concurrency protocol. Event omission, truncation, reordered valid histories, context label collisions, forged labels, stale external evidence and malicious resource exhaustion require controls not implemented here.

The demo reads fixed local fixtures, never runs a proposed operation, and does not import or depend on a proprietary CAUSVEN component. The diagrams are independent educational sketches.
