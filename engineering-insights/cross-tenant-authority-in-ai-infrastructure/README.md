# Beyond MCP Connectivity: Engineering Verifiable Multi-Tenant AI Execution

**An experimental study of authority isolation, concurrency and execution integrity**

CAUSVEN Enterprise — Engineering Insights

## Abstract

Connectivity is not execution authority. An authenticated AI application may still request an operation against the wrong tenant, session or target. This standalone teaching experiment compares an intentionally weak grant-existence policy with a context-bound policy in ten synthetic scenarios. It is not an MCP implementation or a product security evaluation.

## Architecture

```mermaid
flowchart LR
 A[Tenant A] --> G[Policy gateway]
 B[Tenant B] --> G
 G --> C{Grant and context match?}
 C -->|No| D[Deny]
 C -->|Yes| E{Current and unused?}
 E -->|No| D
 E -->|Yes| F[Record simulated operation]
```

```mermaid
sequenceDiagram
 participant A as Tenant A
 participant B as Tenant B
 participant G as Synthetic gateway
 A->>G: Grant g1, session s1
 G-->>A: Allow and record
 B->>G: Grant g1, different context
 G-->>B: Deny
 A->>G: Replay g1
 G-->>A: Deny
```

## Reproduce

Python 3.9+; standard library only. No network, external services or real device operations.

```sh
python demo.py
```

The deliberately weak baseline checks only whether a grant exists. The comparison policy checks context equality, expiry and single use under an in-process lock. Separate toy policies illustrate cancellation and per-tenant reservation limits.

```python
if grant is None:
    return False
if grant.context != context or now >= grant.expires or key in self.used:
    return False
```

## Observed results

| Scenario | Weak baseline | Context-bound model |
|---|---|---|
| E01 Tenant mismatch | FAIL | PASS |
| E02 Concurrent session mismatch | FAIL | PASS |
| E03 Replay | FAIL | PASS |
| E04 Stale epoch | FAIL | PASS |
| E05 Target substitution | FAIL | PASS |
| E06 Operation mismatch | FAIL | PASS |
| E07 Cancellation ownership | FAIL | PASS |
| E08 Evidence attribution | FAIL | PASS |
| E09 Reservation cap | FAIL | PASS |
| E10 Missing or expired grant | FAIL | PASS |

See RESULTS.txt for the captured output. PASS means the modeled scenario assertion was satisfied, not that an attack against a real system was prevented.

## Threat model and limitations

The model assumes trusted context fields and a trusted grant store. It does not authenticate callers, implement MCP, perform real device operations, enforce OS isolation, or establish distributed atomicity. The initial ten scenarios are deliberately simplified comparisons; the additional contention and runtime experiments below test stronger properties within one Python process. The weak baseline is deliberately constructed for teaching and is not representative of a named vendor. See the extended experiments for their specific limitations.

## Further reading

- [Model Context Protocol specification](https://modelcontextprotocol.io/specification/)
- [OWASP GenAI Security Project](https://genai.owasp.org/)

## Publication scope

Standalone educational code, not SAFEDEV or SSDV Remote source code. No claim of product qualification, independent certification or production readiness. Review applicable repository notices before reuse.

**CAUSVEN — Enterprise Technology & AI Orchestration**

https://causven.com/

## Additional contention tests

Run `python -m unittest -v test_demo`. The supplementary suite uses a barrier to release eight worker threads against the same grant, repeated 20 times for each policy. The strict policy must admit exactly one request per round; the intentionally weak policy admits all eight. Additional assertions cover rejection without grant consumption and the expiry boundary. See TEST-RESULTS.txt for the recorded run. This tests in-process admission, not distributed execution or exhaustive scheduling.

## Extended runtime experiments

Run `python -m unittest -v test_demo test_runtime`. The separate `runtime_demo.py` models cooperative jobs with per-tenant reservations, release in a finally block, and ownership-checked cancellation. `verify_evidence.py` independently parses a serialized event snapshot against a supplied digest and expected ownership map. The tests exercise two running worker threads, cross-tenant cancellation denial, authorized cancellation, eight contending reservations, capacity recovery, snapshot tampering, attribution mismatch and missing records.

```mermaid
flowchart LR
 A[Tenant A] --> R[Reservation gate]
 B[Tenant B] --> R
 R --> J[Cooperative worker]
 J --> F[Release capacity]
 R --> S[Event snapshot]
 F --> S
 S --> V[Separate verifier]
 P[Trusted expected digest and ownership] --> V
```

The extended experiment uses a test-controlled completion event; it does not forcibly interrupt a process or guarantee cancellation latency. The verifier is a separate module, not an independently privileged process. A digest only detects alteration relative to a trusted expected digest; it cannot establish authenticity or prevent a malicious producer from fabricating records before the digest is captured. Resource caps are in-process, not CPU or memory quotas, and do not establish scheduling fairness. The extended tests exercise the protected model only; the original ten comparative scenarios remain separate. See TEST-RESULTS.txt for actual execution output.

## Conclusion

A tool invocation can be syntactically valid while operationally unauthorized. Context binding, freshness, explicit ownership, resource accounting and evidence verification are distinct concerns. Production assurance requires substantially broader testing and independent verification.
