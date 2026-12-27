# Linux Runtime Attestation: Identity Is Not State

**CAUSVEN — Systems Security Engineering | Experimental laboratory**

A stable process identity and a valid signature are not proof of atomic runtime state or policy compliance. This reproducible Linux laboratory separates process identity, bounded observation, evidence authenticity and transactional freshness.

## Architecture

```mermaid
flowchart LR
    S[Linux subject] --> P[pidfd and procfs]
    P --> C[Collector]
    V[Verifier] -->|Nonce and subject identity| C
    C -->|Ed25519 signed observation| V
    V --> L[(SQLite challenge ledger)]
    L --> A[Authentic bounded sample or reject]
    A -.-> Q[Separate policy evaluation not implemented]
```

## Experimental findings

| Experiment | Demonstrated property |
|---|---|
| `lab.c` | NoNewPrivs changes while pidfd remains live |
| `temporal.c` | Sequential observations can describe different states |
| `exec_transition.c` | Executable identity changes across exec under stable process identity |
| `thread_state.c` | Security attributes can differ between threads |
| `evidence.py`, `verify_process.py` | Signature validation does not establish truth; separate verifier process |
| `identity_probe.py`, `live_evidence.py` | Bounded procfs sampling and signed live observations |
| `freshness.py`, `test_freshness.py` | Expiration, contextual identity and single-use challenges |
| `test_multiprocess.py` | Concurrent consumption and SQLite transaction interruption |

## Example: signed observation and replay rejection

```python
import os
import tempfile
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from freshness import Ledger, collect

with tempfile.TemporaryDirectory() as directory:
    key = Ed25519PrivateKey.generate()
    ledger = Ledger(str(Path(directory) / 'ledger.db'), key.public_key())
    nonce, identity = ledger.issue(os.getpid())
    observation, signature = collect(key, nonce, identity)
    assert ledger.verify(nonce, identity, observation, signature) == 'AUTHENTIC_BOUNDED_SAMPLE'
    assert ledger.verify(nonce, identity, observation, signature) == 'REJECT'
```

This example uses one process for convenience; it does not demonstrate independent administrative authority.

```mermaid
stateDiagram-v2
    [*] --> Issued
    Issued --> Uncommitted: Conditional UPDATE
    Uncommitted --> Issued: Process exits before commit
    Uncommitted --> Consumed: Commit
    Consumed --> Consumed: Replay rejected
```

## Reproduce

Use an unprivileged Linux environment with pidfd support, GCC, Python 3.12 or newer and access to procfs. Some container policies may prevent the native experiments from running.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
bash run-tests.sh
```

The V10 local regression recorded four native experiments and 35 Python tests passing. Individual suite logs are in `v10-results.txt`; the outer command exit status was not captured. The first integrated hosted CI runs succeeded, including the [Node.js 24 workflow run](https://github.com/causven/engineering-case-studies/actions/runs/52150236899). The research log preserves historical observations made before hosted CI was executed. See `RESEARCH-LOG.md` for the experimental history and references.

## Security boundary

The kernel, procfs, collector, verifier key enrollment, clock and ledger storage are trusted. A compromised collector can sign false claims. The ledger provides conditional single-use consumption, not exactly-once response delivery. Boot and namespace mismatches were tested using altered identities, not actual reboot or namespace creation. PID reuse, power-loss durability, storage rollback, independent administrative custody, atomic multi-attribute snapshots and continuous policy enforcement are not qualified. The identity check precedes the ledger transaction; it does not establish subject liveness at commit. This is a research demonstration, not production attestation software.

---

<p>
  <a href="https://causven.com/"><img align="right" alt="causven.com" src="https://img.shields.io/badge/causven.com-00000000?style=flat&amp;labelColor=00000000&amp;color=00000000"></a>
  <strong>CAUSVEN — Enterprise Technology &amp; AI Orchestration</strong>
</p>
