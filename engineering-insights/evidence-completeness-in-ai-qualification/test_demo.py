import unittest
from demo import PLAN, evaluate, fixtures, naive_green, run


class ReportGateTests(unittest.TestCase):
    def test_fixture_decisions_and_baseline(self):
        for name, report, expected, expected_naive in fixtures():
            with self.subTest(name=name):
                self.assertEqual(evaluate(PLAN, report)[0], expected)
                self.assertIs(naive_green(report), expected_naive)

    def test_indistinguishable_reports(self):
        by_name = {name: report for name, report, _, _ in fixtures()}
        self.assertEqual(by_name['complete'], by_name['fabricated_complete_report'])
        self.assertEqual(evaluate(PLAN, by_name['complete']),
                         evaluate(PLAN, by_name['fabricated_complete_report']))

    def test_metrics(self):
        m = run()['metrics']
        self.assertEqual(m['fixtures'], 15)
        self.assertEqual(m['naive_green_for_hold_or_fail'], 7)
        self.assertEqual(m['report_gate_matches_expected'], 15)


if __name__ == '__main__':
    unittest.main(verbosity=2)
