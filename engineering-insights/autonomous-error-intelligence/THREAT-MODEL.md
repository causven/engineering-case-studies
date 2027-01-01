# Threat model — public teaching prototype

## Assets and boundary

The assets are advisory decision integrity, the relationship between a fictional failure and its proposed correction, and the distinction between active and withdrawn evidence. Input events are data. The prototype has no network access, execution endpoint, secret storage, production database or permission-management interface. Actor and context labels are assumed input strings, not identities verified by a trusted infrastructure.

## Threats and controls

| Threat / failure mode | Implemented demonstration | Residual risk |
|---|---|---|
| Replay or identifier collision | Reject repeated event ID, even if content matches | No durable replay ledger; whole-history replay is normal |
| Dangling or cross-scope references | Reject missing, future, wrong-type or cross-context/method links | Labels themselves can be forged |
| Self-approval | Reject author or observer label as reviewer within scope | Distinct labels do not establish distinct principals |
| Withdrawal ignored | Retain revoked review IDs; current review must not be revoked | Trusted source must actually deliver withdrawals |
| Old verdict resurrected | Only latest review per proposal can support eligibility | Event order is trusted, not attested |
| Wrong revision reused | Exact revision string must match request | Revision label is not a code digest |
| New incident hidden by old success | Every matching failure must have active support | Missing or truncated history is not detectable here |
| Unknown outcome mistaken for failure/recovery | HOLD; no recovery path in prototype | External reconciliation needed |
| Malformed input | Reject invalid shape, fields and verdicts | No production input limits or hostile-parser qualification |
| Forged independent reviewer | Deliberate indistinguishability counterexample AEI-39 | Both policies make the same unsupported recommendation |
| Advice mistaken for permission | Explicit advisory status; no command or authority interface | Integration may misuse the result |

## Required controls outside this model

A deployment would need an independently established policy and authority model, authenticated actors and provenance, protected and complete evidence custody, freshness and scope binding, bounded resources, transactional consistency and independent review of the actual remedial behavior. These are engineering requirements, not implemented or certified features. A system must also define how conflicting valid proposals are adjudicated and how an uncertain external effect is reconciled.

## Verification scope

The fixture oracle is authored for a teaching corpus, not empirical ground truth about production systems. One explicit counterexample includes an external fact absent from the input. The tests verify known expected behavior and this limitation; they do not prove general security or measure a live model's trustworthiness.

No proprietary topology, credentials, operational records or source code is included. This article is not a security certification or assurance of SAFEDEV or JAXON.
