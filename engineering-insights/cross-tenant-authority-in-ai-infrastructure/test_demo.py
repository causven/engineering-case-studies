import unittest
from threading import Barrier, Event, Lock
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from demo import Gateway, Context, scenarios

class LabTests(unittest.TestCase):
    def test_scenarios(self):
        self.assertTrue(all(scenarios(True).values()))
        self.assertFalse(any(scenarios(False).values()))

    def test_contended_single_use(self):
        for strict in (False, True):
            for _ in range(20):
                g = Gateway(strict)
                barrier = Barrier(8)
                def request(_):
                    barrier.wait(timeout=5)
                    return g.execute('g1', Context())
                with ThreadPoolExecutor(max_workers=8) as pool:
                    results = list(pool.map(request, range(8)))
                self.assertEqual(sum(results), 1 if strict else 8)

    def test_wrong_context_does_not_consume(self):
        g = Gateway()
        self.assertFalse(g.execute('g1', replace(Context(), tenant='B')))
        self.assertTrue(g.execute('g1', Context()))

    def test_expiry_boundary(self):
        self.assertTrue(Gateway().execute('g1', Context(), now=9))
        self.assertFalse(Gateway().execute('g1', Context(), now=10))

if __name__ == '__main__':
    unittest.main(verbosity=2)
