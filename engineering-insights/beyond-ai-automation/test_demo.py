"""Reproducible, local tests; no network, disk database or product dependencies."""
import json
from demo import apply_change, new_database, snapshot


def run():
    cases = [
        ("authorized", False, "a", 1, 2, True, False, "COMMITTED", (2, 1)),
        ("injected_failure", False, "a", 1, 2, True, True, "ROLLED_BACK", (1, 0)),
        ("unauthorized", False, "a", 1, 2, False, False, "DENIED", (1, 0)),
        ("duplicate", True, "a", 1, 2, True, False, "NOOP", (2, 1)),
        ("stale_baseline", True, "b", 1, 3, True, False, "HOLD", (2, 1)),
        ("conflicting_intent", True, "a", 1, 3, True, False, "HOLD", (2, 1)),
    ]
    results = []
    for name, seed, intent, expected, desired, allowed, fail, terminal, state in cases:
        db = new_database()
        try:
            if seed:
                assert apply_change(db, "a", 1, 2, authorized=True) == "COMMITTED"
            before = snapshot(db)
            observed = apply_change(db, intent, expected, desired, authorized=allowed, fail=fail)
            after = snapshot(db)
            if observed != terminal or after != state or db.in_transaction:
                raise AssertionError((name, observed, after))
            results.append({"case": name, "before": list(before), "after": list(after), "terminal": observed, "result": "PASS"})
        finally:
            db.close()
    return {"scope": "in-memory SQLite teaching example only", "passed": len(results), "total": len(cases), "cases": results}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
