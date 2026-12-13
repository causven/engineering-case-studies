import unittest
from demo import evaluate

class TestDemo(unittest.TestCase):
    def test_decisions(self):
        rows = evaluate()['scenarios']
        expected_baseline = ['method-A','method-A','method-A','method-A','method-A','method-B','method-B','HOLD','method-B','HOLD','method-A','method-A']
        expected_guarded = ['method-A','HOLD','HOLD','HOLD','HOLD','method-A','method-A','HOLD','HOLD','HOLD','method-A','HOLD']
        for r, a, b in zip(rows, expected_baseline, expected_guarded, strict=True):
            with self.subTest(scenario=r['scenario']):
                self.assertEqual(r['baseline'], a)
                self.assertEqual(r['guarded'], b)
    def test_metrics(self):
        m = evaluate()['metrics']
        self.assertEqual(m['baseline'], dict(correct=4,unsupported_or_wrong_advice=8,missed_valid_advice=0,total=12))
        self.assertEqual(m['guarded'], dict(correct=10,unsupported_or_wrong_advice=1,missed_valid_advice=1,total=12))

if __name__ == '__main__':
    unittest.main(verbosity=2)
