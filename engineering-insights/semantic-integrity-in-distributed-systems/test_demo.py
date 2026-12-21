import unittest
from demo import CASES, run_case

class LabTests(unittest.TestCase):
    def test_all_fixtures(self):
        for name,(status,reported,target) in CASES.items():
            with self.subTest(name=name):
                r=run_case(name)
                self.assertEqual(r['actual']['A'],target)
                self.assertEqual(r['actual']['B'],90 if name=='wrong_item' else 100)
                self.assertEqual(r['http'],status)
                self.assertEqual(r['reported'],reported)
    def test_false_success(self):
        r=run_case('false_success'); self.assertTrue(r['transport_2xx']); self.assertFalse(r['state_matches'])
    def test_timeout_ambiguity(self):
        a,b=map(run_case,['timeout_after_commit','timeout_before_commit'])
        self.assertEqual(a['http'],b['http']); self.assertNotEqual(a['actual'],b['actual'])
    def test_concurrency(self):
        self.assertFalse(run_case('lost_update')['state_matches']); self.assertTrue(run_case('concurrent_atomic')['state_matches'])
    def test_wrong_item(self):
        self.assertEqual(run_case('wrong_item')['actual']['B'],90)
    def test_rollback(self):
        self.assertEqual(run_case('rollback')['actual']['A'],100)
if __name__=='__main__': unittest.main(verbosity=2)
