# When All Tests Pass, What Was Actually Tested?
## Beyond Green Dashboards: Evidence Completeness in AI-Driven Engineering

**CAUSVEN Engineering Insights — December 2026**  
**Publication type:** Reproducible educational experiment

A report containing only successful results may be perfectly consistent with an incomplete test campaign. If a dashboard derives its denominator from the results it receives, a missing mandatory test can disappear from both the failure count and the coverage calculation.

This is a practical qualification problem in AI-assisted engineering: the evaluation must distinguish the declared test plan, the reported outcomes and the evidence of actual execution.

At CAUSVEN, this distinction informs our approach to governed engineering. The demonstration below is an original, standalone teaching example. It uses fictional inputs and is not a description of SAFEDEV internals or evidence of product qualification.

## 1. The denominator problem

Suppose a fictional component requires four test cases. The submitted report contains three successful results.

| Required test | Reported outcome |
| --- | --- |
| T01 | PASS |
| T02 | PASS |
| T03 | PASS |
| T04 | Not reported |

A dashboard may display **3/3 reported tests passed (100%)**. That statement is not necessarily false. But it is insufficient to establish qualification: only **3/4 required tests have reported passing outcomes (75%)**. The missing result is not proof of failure, but it is also not proof of success.

```mermaid
flowchart LR
    A[Required test plan: T01 T02 T03 T04] --> C[Compare expected and reported identifiers]
    B[Report: T01 PASS T02 PASS T03 PASS] --> C
    C --> D{Exact mandatory roster?}
    D -->|No: T04 missing| E[HOLD: incomplete report]
    D -->|Yes| F[Evaluate reported outcomes]
    B --> G[Count passing reported rows]
    G --> H[3 of 3: green dashboard]
```

Coverage is meaningful only in relation to a specified denominator. Counting rows is insufficient: repeating T01 four times does not establish that T02, T03 or T04 were evaluated.

## 2. Three distinct assurance questions

| Question | Required evidence or check | What it cannot establish alone |
| --- | --- | --- |
| Was the report complete? | Fixed mandatory roster, unique identifiers and valid statuses | Whether the reported tests actually ran |
| Did it concern the intended qualification? | Binding to the expected plan, run and scope | Whether those identifiers were authenticated |
| Did the tests run and evaluate the intended conditions? | Trustworthy execution evidence, independently evaluated against the actual criteria | Universal safety or absence of unknown defects |

A report validator must not silently transform evidence about report structure into evidence about execution.

## 3. A reproducible report-gate experiment

The included Python example compares two deterministic policies. Both receive the same fictional reports. The first is an intentionally weak baseline that checks whether all supplied rows say PASS. The second compares the reported results against a fixed four-test teaching plan before evaluating the statuses.

```python
from demo import PLAN, evaluate, naive_green

report = {
    "plan_id": "example-plan-v1",
    "run_id": "example-run-42",
    "scope": "fictional-component-v1",
    "results": [
        {"id": "T01", "status": "PASS"},
        {"id": "T02", "status": "PASS"},
        {"id": "T03", "status": "PASS"},
    ],
}

print(naive_green(report))  # True
print(evaluate(PLAN, report)[0])  # HOLD
```

The report gate checks plan, run and scope labels; validates the row schema; compares the exact multiset of mandatory identifiers; and distinguishes reported failure, skipped mandatory tests and complete passing reports. It does not execute the fictional tests.

The core decision sequence is deliberately small:

```python
counts = Counter(row['id'] for row in rows)
if counts != Counter(plan['required']):
    return 'HOLD', 'missing, repeated or unexpected test identifier'
if any(row['status'] == 'FAIL' for row in rows):
    return 'FAIL', 'reported failure in complete roster'
if any(row['status'] == 'SKIP' for row in rows):
    return 'HOLD', 'mandatory test skipped'
return 'REPORT_ACCEPTED', 'complete matching report; truth not established'
```

This excerpt assumes the preceding schema and context checks in [demo.py](demo.py). HOLD and FAIL are report-level outcomes. A report containing a failure and an invalid roster is held as structurally incomplete; the example is not an operational failure-response policy.

```mermaid
flowchart TD
    P[Fixed teaching plan] --> V[Validate context and row schema]
    R[Submitted report] --> V
    V --> A{Valid?}
    A -->|No| H[HOLD]
    A -->|Yes| B{Exact expected identifiers?}
    B -->|No| H
    B -->|Yes| C{Any reported FAIL?}
    C -->|Yes| F[FAIL: reported failure]
    C -->|No| D{Any mandatory SKIP?}
    D -->|Yes| H
    D -->|No| E[REPORT_ACCEPTED]
    E --> X[Actual execution still requires evidence]
```

## 4. Recorded results

Run with Python 3.10+ and the standard library only:

```sh
python -B demo.py
python -B test_demo.py
```

Local verification used Python 3.13.5. The three unittest methods passed, including assertions for the paired decisions on all 15 fixtures, aggregate metrics and an indistinguishability counterexample. See [results.json](results.json) and [test-output.txt](test-output.txt).

| Scenario | Weak green check | Report gate |
| --- | --- | --- |
| Complete report | Green | REPORT_ACCEPTED |
| Missing test | Green | HOLD |
| Duplicate replaces required test | Green | HOLD |
| Unexpected test replaces required test | Green | HOLD |
| Extra unplanned test | Green | HOLD |
| Wrong plan label | Green | HOLD |
| Stale run label | Green | HOLD |
| Wrong scope label | Green | HOLD |
| Mandatory test skipped | Not green | HOLD |
| Reported failure | Not green | FAIL |
| Empty report | Not green | HOLD |
| Malformed status | Not green | HOLD |
| Missing status | Not green | HOLD |
| Reordered valid results | Green | REPORT_ACCEPTED |
| Fabricated complete report | Green | REPORT_ACCEPTED |

**Seven intentionally incomplete or mismatched reports appear green under the weak baseline.** The report gate matches the specified report-level decisions in 15/15 synthetic scenarios. The last row is a deliberate counterexample, not a successful detection of fabricated evidence.

The fixtures are constructed illustrations, not a statistical sample. The counts do not estimate the frequency of false results in real systems or prove superiority over a production test framework.

## 5. The counterexample: completeness is not authenticity

A complete report may be generated without running any tests. In the example, the genuine-looking report and the fabricated report have exactly the same visible data. Neither evaluator can distinguish them.

```mermaid
flowchart LR
    G[Tests actually executed] --> R1[Complete PASS report]
    F[No tests executed] --> R2[Identical complete PASS report]
    R1 --> V[Report validator]
    R2 --> V
    V --> A[Same report acceptance]
    E[Separate trustworthy execution evidence] -. required for stronger assurance .-> Q[Qualification decision]
    A --> Q
```

A digest of a report can support integrity checking against a trusted expected digest, but it does not prove that the claimed operations took place. An identifier can link a report to a named run, but the identifier itself does not authenticate its origin. Stronger assurance depends on the trust model and the independently established evidence available for that operation.

## 6. Practical design guidance

Before a qualification starts, establish the required checks and acceptance criteria independently of the submitted results. Preserve evidence of omitted, failed and skipped checks; do not silently reduce the required scope to make a run appear successful. Distinguish structural report acceptance from verified execution, and preserve the conditions under which an outcome was accepted.

For production systems, address authenticated provenance, authorized scope changes, freshness, concurrency, protected evidence, test semantics, negative controls and independent evaluation. Those properties are outside this small example.

The demonstration uses trusted, nonempty, unique plan identifiers supplied by the program, not an untrusted plan parser. It validates status labels, not their truth. It implements no authentication, cryptographic verification, external I/O, operating-system isolation, trusted timestamps or product-release authority. A scope requiring optional or parameterized tests needs its own explicit coverage model.

## 7. Engineering perspective

Green dashboards are useful summaries. They are not substitutes for evidence. A meaningful qualification must establish what was required, what was reported, what was actually observed and what remains uncertain.

**A passing report is a claim. A complete report is a stronger claim. Neither alone is proof of execution.**

This article complements our previous work on [execution failures](../when-ai-execution-fails/README.md), [governed engineering](../beyond-ai-automation/README.md) and [evidence-driven operational learning](../evidence-driven-operational-learning/README.md), focusing specifically on qualification-report coverage and the limits of report-level verification.

---

**CAUSVEN — Enterprise Technology & AI Orchestration**  
[causven.com](https://causven.com/) · [Publication and intellectual property notice](../../NOTICE.md)

This educational material follows the repository's existing publication terms. No proprietary implementation or additional license is supplied.
