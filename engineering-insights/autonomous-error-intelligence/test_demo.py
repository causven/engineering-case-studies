import json
import unittest
from pathlib import Path
from demo import evaluate, latest_outcome, run_cases, CLEAR

CASES = json.loads(Path(__file__).with_name("scenarios.json").read_text())

class LifecycleTests(unittest.TestCase):
    def test_fixture_decisions_and_reasons(self):
        for c in CASES:
            with self.subTest(case=c["id"]):
                actual = evaluate(c["request"], c["events"])
                if c.get("limitation"):
                    self.assertEqual(actual["status"], CLEAR)  # deliberate counterexample
                    self.assertNotEqual(actual["status"], c["expected"]["status"])
                else:
                    self.assertEqual(actual["status"], c["expected"]["status"])
                    self.assertEqual(actual["reason"], c["expected"]["reason"])

    def test_indistinguishable_input(self):
        good, forged = CASES[3], CASES[38]
        self.assertEqual(good["request"], forged["request"])
        self.assertEqual(good["events"], forged["events"])
        self.assertNotEqual(good["expected"], forged["expected"])
        for policy in (evaluate, latest_outcome):
            self.assertEqual(policy(good["request"], good["events"]),
                             policy(forged["request"], forged["events"]))

    def test_invalid_request_and_event_container(self):
        for request, events in ((None, []), ({}, []), (CASES[0]["request"], None)):
            self.assertEqual(evaluate(request, events)["reason"], "INVALID_INPUT")

    def test_determinism_and_no_input_mutation(self):
        before = json.dumps(CASES, sort_keys=True)
        a, b = run_cases(), run_cases()
        self.assertEqual(a, b)
        self.assertEqual(json.dumps(CASES, sort_keys=True), before)
        for c in CASES:
            evaluate(c["request"], c["events"])
        self.assertEqual(json.dumps(CASES, sort_keys=True), before)

    def test_corpus_and_metric_accounting(self):
        data = run_cases()
        self.assertEqual(data["scenario_count"], 40)
        self.assertEqual(len({c["id"] for c in CASES}), 40)
        self.assertEqual(data["metrics"]["evidence_aware"]["matched"], 39)
        self.assertEqual(data["metrics"]["evidence_aware"]["unsupported_eligibility"], 1)
        for m in data["metrics"].values():
            self.assertEqual(m["matched"] + m["unsupported_eligibility"] + m["missed_eligibility"], 40)

if __name__ == "__main__":
    unittest.main(verbosity=2)
