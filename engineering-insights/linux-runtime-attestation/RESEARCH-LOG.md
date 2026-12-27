# Linux Runtime Attestation: Identity Is Not State

**CAUSVEN | Systems Security Engineering | Experimental research note**

## Security claim

A process identity handle and a valid signature over an observation do not establish that the observed state is atomic, complete, or truthful. This laboratory separates identity continuity, observation integrity, and policy satisfaction.

```mermaid
flowchart LR
    S[Observed process] --> K[Kernel observation interfaces]
    K --> C[Collector]
    V[Verifier] -->|Fresh challenge| C
    C -->|Signed observation| V
    V --> A[Authenticity verdict]
    A --> P[Separate policy evaluation]
    P --> I[Indeterminate if evidence insufficient]
```

## Experiment 1: identity continuity versus state continuity

`lab.c` creates a cooperative child, opens a pidfd, samples NoNewPrivs, instructs the child to enable NoNewPrivs, and samples again. Pipes establish explicit ordering. The pidfd remains live across both observations. This demonstrates state drift, not PID reuse or an exploit. The parent retains its child until waitpid, avoiding PID reuse in this particular experiment. Numeric procfs paths in arbitrary-process collectors need additional identity-binding controls; pidfd alone does not bind such reads.

```mermaid
sequenceDiagram
    participant C as Collector
    participant S as Subject
    C->>S: Open pidfd and sample status
    Note over C,S: NoNewPrivs = 0
    C->>S: Pipe synchronization
    S->>S: PR_SET_NO_NEW_PRIVS
    S-->>C: Acknowledge
    C->>S: Sample status again
    Note over C,S: NoNewPrivs = 1, same live pidfd
```

NoNewPrivs is monotonic for this subject; the experiment does not demonstrate reversible policy degradation. A multithreaded process introduces additional per-thread state considerations.

## Experiment 2: signed evidence is not ground truth

`evidence.py` implements an educational Ed25519 challenge-response verifier. A successful signature yields AUTHENTIC_OBSERVATION, never a policy PASS. A deliberately false claim signed with the enrolled key verifies successfully, demonstrating the trust placed in the collector.

The verifier is single-threaded and in-memory. Production use requires atomic challenge consumption, expiration, durable replay protection where applicable, authenticated key enrollment, subject binding, bounded input validation, and an explicitly versioned evidence schema. These are not implemented here.

## Reproduction

Linux with pidfd support, GCC, Python and cryptography are required.

```sh
gcc -Wall -Wextra -Werror -O2 lab.c -o lab
./lab
python -m pip install -r requirements.txt
python evidence.py
```

Exit code 77 means the child inherited NoNewPrivs and the state-transition demonstration was skipped. No privileged operations are required.

## Observed results

Linux 6.18.64 x86_64; GCC 14.2.0; Python 3.13.5; cryptography 46.0.4.

- Same live pidfd; NoNewPrivs before=0 after=1.
- Exit observation through pidfd: PASS.
- State transition under stable identity: PASS.
- Ed25519 unit tests: 6/6 PASS (valid, tamper, replay, wrong key, wrong challenge, signed false claim).

## Threat model and limitations

The kernel is trusted. The subject may change state between observations. The verifier trusts the enrolled key, not necessarily the collector's assertions. The experiments do not establish atomic multi-attribute snapshots, resistance to a compromised kernel, hardware-backed attestation, arbitrary-process identity binding, or production readiness. An insufficient observation must not be promoted into a positive policy verdict.

## References

- Linux pidfd_open(2): https://man7.org/linux/man-pages/man2/pidfd_open.2.html
- Linux PR_SET_NO_NEW_PRIVS(2const): https://man7.org/linux/man-pages/man2/PR_SET_NO_NEW_PRIVS.2const.html
- RFC 8032: https://www.rfc-editor.org/rfc/rfc8032

## Experiment 3: descriptor-relative observations and temporal drift

`temporal.c` opens a procfs directory descriptor for a cooperative child and reads `status` relative to that descriptor. A pipe-controlled transition changes NoNewPrivs between samples while the pidfd remains live. The child is retained until reaped, so numeric PID reuse is not exercised. The experiment demonstrates that descriptor-relative access does not freeze process attributes. It does not establish a general arbitrary-process identity-binding algorithm or an atomic snapshot. Inconsistent samples cannot describe a single instant; equal samples do not prove absence of intervening changes.

```mermaid
sequenceDiagram
    participant C as Collector
    participant K as Kernel
    participant S as Subject
    C->>K: Open pidfd and proc directory
    C->>K: Read status relative to directory fd
    K-->>C: NoNewPrivs = 0
    C->>S: Synchronize transition
    S->>K: Set NoNewPrivs
    C->>K: Read status again
    K-->>C: NoNewPrivs = 1
    Note over C: INDETERMINATE for a single-state claim
```

## Experiment 4: separate-process verification

`verify_process.py` launches a fresh verifier subprocess with an enrolled public key, obtains a random challenge, and sends a signed, domain-separated sample pair. The verifier distinguishes rejection, authenticated inconsistent samples, and authenticated consistent samples. None is a proof of continuous policy compliance. The subprocess accepts only one message per challenge; this is not durable replay protection. Key enrollment is simulated by the parent and both processes share the same OS identity. This is process separation, not independent administrative authority. The sample values in these protocol tests are synthetic and are not automatically imported from the C experiment.

```mermaid
flowchart TD
    A[Signed sample pair] --> B{Schema, nonce and signature valid?}
    B -->|No| R[REJECT]
    B -->|Yes| C{Samples agree?}
    C -->|No| I[INDETERMINATE]
    C -->|Yes| D[AUTHENTIC_CONSISTENT_SAMPLES]
    D --> E[No continuous-state guarantee]
```

```sh
gcc -Wall -Wextra -Werror -O2 temporal.c -o temporal
./temporal
python verify_process.py
```

Observed results: both C demonstrations passed; original signature tests 6/6 and subprocess tests 5/5 passed. See `results.txt` for the actual execution transcript. No privileged operations were used. This is a bounded laboratory, not production attestation software. Remaining research: arbitrary-process identity binding across exit and exec, multi-thread observations, actual PID reuse qualification, and a separately administered verifier.

## Experiment 5: executable identity across exec

`exec_transition.c` synchronizes a child before and after `exec` into `/bin/sh`. A live pidfd survives the transition, but the device/inode pair of the executable changes. An already opened executable descriptor retains the original file identity. This is not a content immutability guarantee or a measurement of mapped executable pages. A process identity is not an executable identity.

```mermaid
sequenceDiagram
    participant C as Collector
    participant S as Subject
    C->>S: Open pidfd and executable descriptor A
    S->>S: exec into a different executable
    C->>S: Open executable descriptor B
    Note over C: Same live pidfd; different executable inode
```

## Experiment 6: thread-local security state

`thread_state.c` uses barriers to observe a leader and a worker simultaneously alive, after the worker sets NoNewPrivs. The leader retains zero while the worker reports one. A leader-only sample cannot establish a thread-wide policy. Thread enumeration itself is not atomic; this experiment does not solve concurrent thread creation or exit.

```sh
gcc -Wall -Wextra -Werror -O2 exec_transition.c -o exec_transition
./exec_transition
gcc -Wall -Wextra -Werror -O2 -pthread thread_state.c -o thread_state
./thread_state
```

Both experiments use cooperative subjects and require no privileged operations. Actual numeric PID reuse, arbitrary-subject binding and independent administrative custody remain unqualified. See the appended V3 transcript for observed results.

## Experiment 7: bounded observation and stale descriptors

`identity_probe.py` samples a normal, unmodified `/bin/sleep` process using a pidfd and a procfs directory descriptor, checking liveness before and after the read. It also demonstrates that after reaping a child, its retained pidfd reports exit and a retained procfs directory descriptor cannot read the old status. The observer assumes a trusted kernel and procfs mount aligned with its PID namespace. It does not claim atomic security-state capture, durable liveness, arbitrary permissions, or protection against a compromised observer. The liveness bracket rejects an observed exit; it cannot establish continuous policy compliance. The sample is leader-only. Actual numeric PID reuse was not forced or observed; no kernel settings were changed. The unmodified subject is still a child of the test harness, not a qualification of arbitrary unrelated processes.

```mermaid
sequenceDiagram
    participant O as Observer
    participant K as Kernel
    O->>K: pidfd_open and proc directory open
    O->>K: Check pidfd liveness
    O->>K: Read status relative to directory
    O->>K: Check pidfd liveness again
    Note over O: Bounded sample or INDETERMINATE
```

Run `python identity_probe.py`. Four tests cover self observation, an unmodified child, stale descriptors after reaping, and invalid identifiers. See V4 transcript. Earlier results are retained, not rerun in V4.

## Experiment 8: signed live runtime evidence

`live_evidence.py` integrates the bounded procfs observation with an Ed25519 envelope and a one-message verifier subprocess. The verifier generates a fresh challenge and receives a configured expected numeric PID and public key. The collector reads a live unmodified child, validates the schema and signs a domain-separated canonical JSON representation. The verifier rejects changed observations, mismatched PID, wrong challenge, extra fields and unauthorized signing keys. Its positive verdict is deliberately `AUTHENTIC_BOUNDED_SAMPLE`, not policy compliance.

```mermaid
sequenceDiagram
    participant V as Verifier subprocess
    participant C as Trusted collector
    participant K as Linux kernel
    V->>C: Fresh nonce (expected PID configured)
    C->>K: pidfd and descriptor-relative status sample
    K-->>C: Bounded observation
    C->>V: Signed nonce, PID and observation
    V->>V: Verify schema, challenge and signature
    Note over V: Authentic bounded sample or reject
```

Run `python live_evidence.py`. Six integration tests passed in V5; previous experiments were not rerun. The challenge is single-session, not a durable replay ledger; no explicit freshness deadline is enforced. The expected numeric PID does not bind the verifier to a particular process incarnation. The verifier trusts the collector's key and sampling implementation and is not separately administered. The test subject is a child of the collector. No claim is made about unrelated processes, actual PID reuse, kernel compromise, or continuous compliance. This remains a research demonstration, not production attestation.

## V6 — Freshness and persistent single-use challenges

`freshness.py` binds the signed observation to a verifier-issued nonce and a contextual process instance tuple (boot ID, PID, start-time ticks). A SQLite conditional update inside `BEGIN IMMEDIATE` consumes the challenge only after signature and identity checks. Run `python test_freshness.py` to reproduce seven tests, including eight concurrent submissions with exactly one acceptance, expiry, reopening the ledger, and signed incorrect identity.

```mermaid
sequenceDiagram
    participant V as Verifier
    participant D as SQLite ledger
    participant C as Collector
    V->>D: Store nonce, instance, monotonic deadline
    V->>C: Challenge and instance
    C->>V: Signed bounded observation
    V->>V: Verify signature and current instance
    V->>D: Conditional atomic consumption
    D-->>V: One acceptance or rejection
```

Limitations: the test reopens the ledger in the same process, not a separate restarted OS process. The monotonic deadline is meaningful within the same boot; boot ID is bound to the instance. The ledger, verifier clock, kernel and collector are trusted. Database rollback, administrative isolation, actual PID reuse, namespace mismatch, suspend semantics and continuous compliance are not qualified. The instance tuple is not a globally unique identifier. Separate reads are not atomic and the subject may exit or change immediately after the final check. No hardware attestation is claimed. Earlier tests were preserved, not rerun in V6.

## V7 — Multiprocess replay and transaction interruption

Run `python test_multiprocess.py` on Linux. Eight spawned verifier processes share a disposable SQLite ledger and receive the same signed observation. Exactly one accepts. A fresh verifier process rejects a previously consumed challenge. Two additional workers terminate with `os._exit(73)` immediately before or after committing a direct ledger update. SQLite integrity is checked after each interruption. The uncommitted update rolls back; the committed update survives and blocks replay.

```mermaid
stateDiagram-v2
    [*] --> Issued
    Issued --> Uncommitted: conditional UPDATE
    Uncommitted --> Issued: process exits before commit
    Uncommitted --> Consumed: commit
    Consumed --> Consumed: restart / replay rejected
```

The crash workers exercise the database transaction boundary directly, not an injected crash inside the complete verifier. This is process interruption, not power-loss testing. A crash after commit but before returning a verdict can consume a challenge without delivering an acceptance; the protocol does not guarantee exactly-once delivery. Workers share the same administrative trust domain. Prior test results are historical, not rerun in V7.

## V8 — Regression and security review

Run `bash run-tests.sh` from the laboratory directory. The script compiles all four C experiments with strict warnings, uses a disposable build directory and runs all six Python suites with bounded execution time. A standalone-repository GitHub Actions workflow is supplied; its paths must be adapted before integration into a larger repository. Hosted CI has not yet been executed.

The local V8 transcript records four successful native experiments and 28 successful Python tests. The multiprocess suite did not complete within the outer execution budget; its previous V7 result is historical, not a fresh V8 pass.

### Open security findings

- Monotonic deadlines are boot-relative. The process identity includes a boot ID, which rejects a different boot under the assumed trusted procfs, but the ledger should explicitly bind its clock epoch to boot identity and define stale-row cleanup. Clock suspend semantics also require an explicit policy.
- PID/start ticks/boot ID are contextual, not a globally unique identity across PID namespaces or hosts. Actual PID reuse has not been forced or qualified.
- Liveness is checked before the database transaction; the subject can exit or change state before commit. Acceptance means authentic bounded evidence, not current compliance.
- The collector and verifier are not independently administered. A trusted signing key can sign false observations. The database and key custody are outside the demonstrated adversarial boundary.
- SQLite process-crash tests do not establish power-loss durability, storage rollback resistance or exactly-once response delivery.
- The historical protocol examples are laboratory stages, not interchangeable production APIs.

Publication status: candidate; full regression and hosted CI remain open. No production attestation claim is made.

## V9 — Boot and PID namespace binding

The v2 freshness protocol binds the subject and observer PID namespace device/inode pairs, boot ID, numeric PID and start ticks. This is a contextual identifier, not a globally unique or atomic identity. The ledger uses a new `challenges_v2` table; legacy challenges are not accepted by the new protocol. Expiry is checked against the current boot as part of the conditional update. The three additional tests simulate a boot mismatch, a signed namespace mismatch, and a mismatched persisted boot marker. They do not perform a real reboot or create a new PID namespace. A trusted procfs mount aligned with the observer PID namespace remains an assumption.

V9 regression: four native programs and 31 Python tests completed successfully. The multiprocess suite did not complete within the execution budget; its V9 qualification remains open. See `v9-results.txt`. No claim of production-grade attestation is made.

## V10 — Full local regression

All four native experiments and all 35 Python tests completed successfully on Linux 6.18.64, GCC 14.2.0 and Python 3.13.5. The multiprocess suite completed all four cases, including eight competing verifier processes and both transaction interruption boundaries. See `v10-results.txt` for the actual output. The outer command exceeded its execution budget; individual suite completion is recorded, but a top-level exit status was not captured. No security implementation changes were made in V10.

This is a research laboratory, not production attestation. Actual PID reuse, real cross-namespace and cross-boot experiments, independent administrative key custody, power-loss durability and hosted CI remain outside the qualified scope. The workflow is a standalone template and requires path adaptation for a nested publication.
