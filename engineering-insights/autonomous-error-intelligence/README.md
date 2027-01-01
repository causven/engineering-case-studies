# Autonomous Error Intelligence
## Evidence-Driven Failure Prevention in AI Engineering Systems

**CAUSVEN Engineering Insights · January 2027**  
**Publication type:** Reproducible, standalone educational experiment

An engineering agent that remembers successful actions can still repeat a failed operation. A more useful question is not simply *what worked last time?* but *which failure remains unresolved, under which conditions, and what evidence supports reconsideration?*

This experiment introduces an **incident-centred advisory lifecycle**. A draft correction is not a resolved incident; a review is not a permanent approval; a revoked or superseded verdict cannot silently become valid again. A new incident remains open even when earlier incidents were addressed.

![Advisory architecture](diagrams/architecture.svg)

## 1. Scope and contribution

The previous CAUSVEN article [When AI Memory Becomes a Liability](https://github.com/causven/engineering-case-studies/tree/main/engineering-insights/evidence-driven-operational-learning) compared retrieval strategies against a static memory corpus. This study instead replays an ordered sequence of incident, proposal, review and revocation events. It tests causal binding, individual incident closure, revision matching, reviewer separation and the handling of unknown outcomes.

The independent teaching prototype contains **no proprietary SAFEDEV or JAXON code**, uses fictional identifiers, and makes no live change. It performs no model inference, grants no authority, and is not evidence that a CAUSVEN product has passed qualification.

## 2. Advisory contract

| State or condition | Decision |
|---|---|
| Recorded failure with no currently supported correction for the requested revision | HOLD |
| Latest positive review is revoked or superseded by a negative review | HOLD unless another independently supported proposal covers the incident |
| Outcome unknown | HOLD; this prototype has no reconciliation mechanism |
| Invalid link, duplicate identity, malformed record | HOLD |
| Every recorded failure has a matching, non-revoked positive review | ELIGIBLE_FOR_REVIEW |
| No matching failure was recorded | ELIGIBLE_FOR_REVIEW, explicitly not proof of safety |

Eligibility permits consideration by a separate reviewer in the conceptual architecture. It is not approval, authorization, a release decision or permission to execute.

![Failure lifecycle](diagrams/lifecycle.svg)

## 3. Reproduce the experiment

Requires Python 3.10+ and the standard library only. From this directory:

```sh
python -B test_demo.py
python -B demo.py
python -B benchmark.py
```

Open [interactive-demo.html](interactive-demo.html) locally to explore all 40 scenarios. It displays the recorded Python decisions and fixture events; it does not rerun Python or perform an operation. Rebuild with `python -B build_demo.py` after regenerating the results. Optional JavaScript interaction smoke test: `node test_ui.js` (Node.js 18+). Five smoke-test groups passed using a minimal DOM double; real browser launch failed because the local Chromium executable was unavailable. Visual browser layout and browser-specific behavior are therefore not qualified. A second review reproduced all 40 results byte-for-byte, all five Python tests and five DOM-double smoke groups. The cloud browser rejected local-file navigation; real-browser validation remains outstanding. The two SVG diagrams were rendered and visually inspected separately.

### Example: an accepted review is withdrawn

```python
import json
from pathlib import Path
from demo import evaluate

cases = json.loads(Path("scenarios.json").read_text())
case = next(c for c in cases if c["id"] == "AEI-06")
print(evaluate(case["request"], case["events"][:3])["status"])
# ELIGIBLE_FOR_REVIEW
print(evaluate(case["request"], case["events"])["status"])
# HOLD
```

The first prefix contains a failure, a proposed correction and an independent reviewer label with a positive verdict. The full sequence adds a withdrawal; the correction no longer supports eligibility. The original observation remains in the event stream.

### Example: no resurrection of superseded evidence

```python
case = next(c for c in cases if c["id"] == "AEI-33")
decision = evaluate(case["request"], case["events"])
assert decision["status"] == "HOLD"
assert decision["open_incidents"] == ["f1"]
```

The most recent review is revoked. The prototype does not fall back to an older verdict for that proposal.

## 4. Recorded results

Both policies receive the same 40 synthetic histories and requested context, method and revision. The intentionally weak comparator uses the most recent matching failure/unknown or review outcome; it ignores causal linkage, revision, review independence and revocation. It is not intended to represent a production AI system.

| Metric | Latest-outcome comparator | Incident-centred policy |
|---|---:|---:|
| Expected advisory decisions matched | 23/40 | 39/40 |
| Unsupported eligibility against fixture oracle | 17 | 1 |
| Missed eligibility against fixture oracle | 0 | 0 |

All five unittest methods passed, including expected status and reason checks for 39 ordinary fixtures, the explicitly anticipated mismatch for one counterexample, determinism, mutation and accounting checks. See [test-output.txt](test-output.txt) and [results.json](results.json) for the recorded evidence.

### A deliberate counterexample

AEI-04 and AEI-39 have identical visible requests and events. In AEI-39 the fixture author's external ground truth says that the reviewer identity was forged. The prototype cannot see this fact. Both policies return eligibility for both histories. The evidence-aware policy therefore matches only 39 of 40 ground-truth statuses. A successful unittest suite does not erase this known limitation.

In production, identities and event provenance must be authenticated outside such a rule evaluator. Event order also requires a trusted, complete source; a local sequence does not prove that no incident was omitted.

## 5. Runtime cost

Recorded median corpus mean: **1.13 µs/decision** for the comparator and **9.11 µs/decision** for the incident-centred policy. See [benchmark-results.json](benchmark-results.json). A separate re-run recorded medians of **1.41 µs** and **9.88 µs**, respectively; see [benchmark-reproduction.json](benchmark-reproduction.json). The benchmark makes 40,000 decisions per round per policy, seven alternating-order rounds (280,000 decisions per policy). It excludes file loading, external I/O, inference and real authorization. Values are per-round corpus means; the reported median is the median of those means. This is a local microbenchmark, not model latency, a capacity claim or an operational error-reduction estimate.

## 6. Engineering implications

- Preserve negative observations instead of overwriting them with the latest successful outcome.
- Bind remedial claims to individual incidents and exact revisions.
- Treat revocation and supersession as explicit events.
- Separate a proposal, a review verdict and any authorization to act.
- Do not infer the absence of real-world failures from the absence of recorded incidents.
- Withhold eligibility when detectable evidence is incomplete or contradictory; missing events in an otherwise valid history require external controls.

Read [ARCHITECTURE.md](ARCHITECTURE.md) for intentional model semantics and [THREAT-MODEL.md](THREAT-MODEL.md) for the trust boundary and non-goals. [PUBLICATION-REVIEW.md](PUBLICATION-REVIEW.md) documents the overlap review and public/private boundary.

**Memory supplies evidence. Review establishes eligibility. Authority remains separate.**

---

**CAUSVEN — Enterprise Technology & AI Orchestration**  
[causven.com](https://causven.com/) · [Existing publication and intellectual property notice](https://github.com/causven/engineering-case-studies/blob/main/NOTICE.md)

This educational material follows the repository's existing publication terms. No proprietary implementation or additional license is supplied.
