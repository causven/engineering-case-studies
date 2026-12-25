import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Event, Barrier
from runtime_demo import Runtime, digest
from verify_evidence import verify

class RuntimeTests(unittest.TestCase):
    def test_running_job_cancellation(self):
        r = Runtime(); a = r.reserve('A','a'); b = r.reserve('B','b'); finish = Event()
        with ThreadPoolExecutor(2) as pool:
            fa = pool.submit(r.run,'a',a,finish); fb = pool.submit(r.run,'b',b,finish)
            try:
                self.assertTrue(a.started.wait(2)); self.assertTrue(b.started.wait(2))
                self.assertFalse(r.cancel('B','a')); self.assertFalse(a.stop.is_set())
                self.assertTrue(r.cancel('A','a')); self.assertFalse(b.stop.is_set())
            finally:
                finish.set()
            self.assertEqual(fa.result(2),'cancelled'); self.assertEqual(fb.result(2),'completed')
        self.assertFalse(r.jobs)
        s = r.snapshot(); self.assertTrue(verify(s,digest(s),{'a':'A','b':'B'}))
        self.assertFalse(verify(s.replace(b'"A"',b'"B"'),digest(s),{'a':'A','b':'B'}))
        self.assertFalse(verify(s,digest(s),{'a':'B','b':'B'}))

    def test_concurrent_caps_and_release(self):
        r = Runtime(); barrier = Barrier(8)
        def reserve(i):
            barrier.wait(5); return r.reserve('A',str(i))
        with ThreadPoolExecutor(8) as pool:
            jobs = list(pool.map(reserve,range(8)))
        self.assertEqual(sum(j is not None for j in jobs),2)
        b = r.reserve('B','b'); self.assertIsNotNone(b)
        finish = Event(); finish.set()
        for i,j in enumerate(jobs):
            if j: r.run(str(i),j,finish)
        self.assertIsNotNone(r.reserve('A','new'))
        r.run('b',b,finish)
        r.run('new',r.jobs['new'],finish)
        self.assertFalse(r.jobs)

    def test_missing_evidence(self):
        s = b'[]'
        self.assertFalse(verify(s,digest(s),{'a':'A'}))

if __name__ == '__main__': unittest.main()
