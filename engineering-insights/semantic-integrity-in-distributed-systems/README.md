# When HTTP 200 Lies
## Semantic Integrity in Enterprise Distributed Systems

**Engineering Insights | Reproducible educational laboratory**

HTTP success and business-state correctness are different propositions. This standalone experiment uses a fictional inventory database, simulated response envelopes and a separate real loopback HTTP experiment. No proprietary implementation, production data or product qualification is included.

## 1. Experimental architecture

```mermaid
flowchart LR
 A[Scenario driver] --> B[SQLite mutation]
 A --> C[Simulated response envelope]
 B --> D[(Temporary inventory database)]
 D --> E[Post-operation query]
 C --> F[Compare observations]
 E --> F
```

Each fixture starts with 100 units of A and B. One reservation requests ten units of A; concurrency fixtures request two reservations. The observer reads both rows after the mutation.

## 2. False success

```mermaid
sequenceDiagram
 participant C as Client model
 participant S as Service model
 participant D as Database
 C->>S: Reserve ten units
 Note over S,D: Write omitted by fixture
 S-->>C: Simulated 200, remaining 90
 C->>D: Observe persisted state
 D-->>C: A = 100
```

```python
from demo import run_case
r = run_case('false_success')
assert r['transport_2xx']
assert not r['state_matches']
```

## 3. Ambiguous completion

```mermaid
flowchart TD
 A[Request] --> B{Commit happened?}
 B -->|Yes| C[Stock 90]
 B -->|No| D[Stock 100]
 C --> E[No response]
 D --> E
```

A missing response is not evidence that a retry is safe. Operation identifiers and documented idempotency semantics can help resolve ambiguity; this lab does not implement a retry protocol.

## 4. Lost updates

```mermaid
sequenceDiagram
 participant A as Reader A
 participant D as Database
 participant B as Reader B
 A->>D: Read 100
 B->>D: Read 100
 A->>D: Write 90
 B->>D: Write 90
 Note over D: Final 90, expected 80
```

The lost-update fixture uses a deterministic interleaving. The comparison uses two threads and separate SQLite connections:

```python
from contextlib import closing
import sqlite3
with closing(sqlite3.connect(path, timeout=5)) as db, db:
    db.execute("UPDATE stock SET qty=qty-10 WHERE sku='A'")
```

This avoids the particular stale read-modify-write pattern, not all distributed concurrency failures.

## 5. Separate observations

```mermaid
flowchart TD
 R[Response] --> T[Status classification]
 R --> P[Payload comparison]
 D[Database query] --> S[Business postcondition]
 T --> X[Separate observations]
 P --> X
 S --> X
```

A 202 response may correctly describe pending work; 204 may correctly omit a body. A rollback can be correct even though the requested mutation did not happen. State matching alone is not a service correctness verdict.

## 6. Fixture expectations

| Fixture | Simulated status | Reported A | Expected A | Actual A | Actual B |
|---|---:|---:|---:|---:|---:|
| normal | 200 | 90 | 90 | 90 | 100 |
| false_success | 200 | 90 | 90 | 100 | 100 |
| duplicate | 200 | 90 | 90 | 80 | 100 |
| timeout_after_commit | None | None | 90 | 90 | 100 |
| timeout_before_commit | None | None | 90 | 100 | 100 |
| stale_read | 200 | 100 | 90 | 90 | 100 |
| partial_write | 200 | 90 | 90 | 95 | 100 |
| wrong_quantity | 200 | 90 | 90 | 85 | 100 |
| rollback | 500 | None | 90 | 100 | 100 |
| error_after_commit | 500 | None | 90 | 90 | 100 |
| wrong_item | 200 | 90 | 90 | 100 | 90 |
| no_content | 204 | None | 90 | 90 | 100 |
| accepted_pending | 202 | None | 90 | 100 | 100 |
| malformed_body | 200 | invalid | 90 | 90 | 100 |
| lost_update | 200 | 80 | 80 | 90 | 100 |
| concurrent_atomic | 200 | 80 | 80 | 80 | 100 |

```mermaid
flowchart LR
 A[Fresh fixture] --> B[Inject condition]
 B --> C[Read actual rows]
 C --> D[Assert fixture expectations]
 D --> E[Record results]
```

## 7. Reproduce

Python 3.10+ and its standard library. Run from this directory:

```sh
python -B demo.py > results.json
python -B http_lab.py > http-results.json
python -B -m unittest -v test_demo test_http_lab
```

The suite contains nine test methods. Passing tests confirm expected teaching behavior, including deliberately defective behavior. Generate reports from the checked-out revision rather than treating fixture expectations as measured results.

## 8. Real HTTP integration experiment

The separate [http_lab.py](http_lab.py) starts a temporary loopback HTTP server on an OS-assigned port and creates a fresh SQLite database per observation.

```mermaid
sequenceDiagram
 participant C as HTTP client
 participant H as Loopback server
 participant D as SQLite
 C->>H: POST /disconnect-after
 H->>D: UPDATE and commit
 D-->>H: Commit complete
 H--xC: Connection closes without response
 Note over C: Outcome unknown from HTTP alone
```

```python
from http_lab import observe
normal = observe('normal')
false_success = observe('false-success')
assert normal['http'] == false_success['http'] == 200
assert normal['actual'] == 90
assert false_success['actual'] == 100
```

| HTTP fixture | Expected status | Expected persisted quantity |
|---|---|---:|
| normal | 200 | 90 |
| false-success | 200 | 100 |
| disconnect-before | No response | 100 |
| disconnect-after | No response | 90 |

A connection closed without a response is not a measured timeout. The observer directly reads the local database; this privileged test observation is not a production client capability.

## 9. Limits and further reading

Neither experiment is a distributed deployment. Most faults are constructed database states and response envelopes; rollback and concurrent arithmetic updates execute against real temporary SQLite databases. There is no authentication, replication, durability crash test or benchmark. Counts are not empirical failure rates.

Public references: [RFC 9110](https://www.rfc-editor.org/rfc/rfc9110), [SQLite isolation](https://www.sqlite.org/isolation.html), [SQLite transactions](https://www.sqlite.org/lang_transaction.html), [Python sqlite3](https://docs.python.org/3/library/sqlite3.html).

Publication terms: [repository notice](../../NOTICE.md). No additional license or proprietary technology is supplied.
