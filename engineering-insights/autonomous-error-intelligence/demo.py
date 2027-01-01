"""Standalone synthetic advisory policy. No execution or authorization."""
from collections import Counter
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
COMMON = {"id", "kind", "context", "method", "actor"}
FIELDS = {
    "failure": set(), "unknown": set(),
    "proposal": {"incident", "revision"},
    "review": {"proposal", "verdict"},
    "revoke": {"review"},
}
CLEAR = "ELIGIBLE_FOR_REVIEW"

def result(status, reason, **details):
    return {"status": status, "reason": reason, **details}

def valid_event(e):
    if not isinstance(e, dict) or not isinstance(e.get("kind"), str):
        return False
    extra = FIELDS.get(e["kind"])
    if extra is None or set(e) != COMMON | extra:
        return False
    if not all(type(v) is str and v.strip() == v and v for v in e.values()):
        return False
    return e["kind"] != "review" or e["verdict"] in {"PASS", "FAIL"}

def latest_outcome(request, events):
    """Deliberately weak comparator: ignores linkage, independence and revocation."""
    last = None
    for e in events:
        if not isinstance(e, dict):
            continue
        if (e.get("context"), e.get("method")) != (request["context"], request["method"]):
            continue
        if e.get("kind") in {"failure", "unknown"}:
            last = "HOLD"
        elif e.get("kind") == "review":
            last = CLEAR if e.get("verdict") == "PASS" else "HOLD"
    return result(last or CLEAR, "LATEST_OUTCOME_ONLY")

def evaluate(request, events):
    """Replay ordered fixture events; return advisory eligibility, not permission."""
    if (not isinstance(request, dict) or set(request) != {"context", "method", "revision"}
            or not all(type(v) is str and v and v.strip() == v for v in request.values())
            or not isinstance(events, list)):
        return result("HOLD", "INVALID_INPUT")
    seen = {}
    incidents, proposals, reviews, latest, revoked = {}, {}, {}, {}, set()
    for e in events:
        if not valid_event(e) or e["id"] in seen:
            return result("HOLD", "INVALID_OR_DUPLICATE_EVENT")
        key = (e["context"], e["method"])
        kind, eid = e["kind"], e["id"]
        # Validate causal links before filtering by the requested context.
        target_field = {"proposal": "incident", "review": "proposal", "revoke": "review"}.get(kind)
        if target_field:
            target = seen.get(e[target_field])
            allowed = {"proposal": {"failure"}, "review": {"proposal"}, "revoke": {"review"}}[kind]
            if (target is None or target["kind"] not in allowed
                    or (target["context"], target["method"]) != key):
                return result("HOLD", "INVALID_CAUSAL_LINK")
        seen[eid] = e
        if key != (request["context"], request["method"]):
            continue
        if kind in {"failure", "unknown"}:
            incidents[eid] = e
        elif kind == "proposal":
            proposals[eid] = e
        elif kind == "review":
            p = proposals[e["proposal"]]
            # Actor labels model pre-established identities; no authentication here.
            if e["actor"] in {p["actor"], incidents[p["incident"]]["actor"]}:
                return result("HOLD", "NON_INDEPENDENT_REVIEW")
            reviews[eid] = e
            latest[p["id"]] = eid
        elif kind == "revoke":
            r = reviews[e["review"]]
            if e["actor"] not in {r["actor"], "governance"}:
                return result("HOLD", "INVALID_REVOCATION_ACTOR")
            revoked.add(r["id"])
    unknown = [i for i, e in incidents.items() if e["kind"] == "unknown"]
    if unknown:
        return result("HOLD", "UNRECONCILED_OUTCOME", open_incidents=unknown)
    supported = {}
    for pid, p in proposals.items():
        rid = latest.get(pid)
        if (p["revision"] == request["revision"] and rid is not None
                and rid not in revoked and reviews[rid]["verdict"] == "PASS"):
            supported.setdefault(p["incident"], []).append(rid)
    pending = [i for i in incidents if i not in supported]
    if pending:
        return result("HOLD", "OPEN_FAILURE", open_incidents=pending,
                      supported_incidents=supported)
    return result(CLEAR, "ALL_RECORDED_FAILURES_ADDRESSED" if incidents else "NO_RECORDED_FAILURE",
                  supported_incidents=supported)

def run_cases():
    scenarios = json.loads((HERE / "scenarios.json").read_text())
    rows = []
    for case in scenarios:
        request, events = case["request"], case["events"]
        rows.append({"id": case["id"], "title": case["title"], "category": case["category"],
                     "expected": case["expected"], "baseline": latest_outcome(request, events),
                     "evidence_aware": evaluate(request, events)})
    metrics = {}
    for policy in ("baseline", "evidence_aware"):
        metrics[policy] = {
            "matched": sum(r[policy]["status"] == r["expected"]["status"] for r in rows),
            "unsupported_eligibility": sum(r[policy]["status"] == CLEAR and r["expected"]["status"] == "HOLD" for r in rows),
            "missed_eligibility": sum(r[policy]["status"] == "HOLD" and r["expected"]["status"] == CLEAR for r in rows),
            "decisions": dict(Counter(r[policy]["status"] for r in rows)),
        }
    return {"experiment": "synthetic advisory lifecycle comparison", "scenario_count": len(rows),
            "metrics": metrics, "scenarios": rows}

if __name__ == "__main__":
    print(json.dumps(run_cases(), indent=2))
