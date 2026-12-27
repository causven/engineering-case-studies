"""Crash/replay tests using disposable databases and spawned processes."""
import multiprocessing as mp
import os, sqlite3, tempfile, unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from freshness import Ledger, collect


def verify_worker(path, public, message, gate, results):
    ledger = Ledger(path, Ed25519PublicKey.from_public_bytes(public))
    if not gate.wait(10): raise RuntimeError('gate timeout')
    results.put(ledger.verify(*message))


def crash_worker(path, nonce, commit):
    db = sqlite3.connect(path)
    db.execute('BEGIN IMMEDIATE')
    assert db.execute('UPDATE challenges_v2 SET used=1 WHERE nonce=? AND used=0', (nonce,)).rowcount == 1
    if commit: db.commit()
    os._exit(73)


class MultiprocessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path = os.path.join(self.tmp.name, 'ledger.db')
        self.key = Ed25519PrivateKey.generate()
        self.public = self.key.public_key().public_bytes_raw()
        self.ledger = Ledger(self.path, self.key.public_key())
        self.ctx = mp.get_context('spawn')
        n, i = self.ledger.issue(os.getpid(), 60_000_000_000)
        o, s = collect(self.key, n, i); self.message = (n, i, o, s)
    def finish(self, p, expected=0):
        p.join(15)
        if p.is_alive(): p.kill(); p.join(); self.fail('worker timeout')
        self.assertEqual(p.exitcode, expected)
    def verify_many(self, count):
        gate = self.ctx.Event(); results = self.ctx.Queue()
        workers = [self.ctx.Process(target=verify_worker, args=(self.path,self.public,self.message,gate,results)) for _ in range(count)]
        try:
            for p in workers: p.start()
            gate.set()
            for p in workers: self.finish(p)
            return [results.get(timeout=3) for _ in workers]
        finally:
            for p in workers:
                if p.is_alive(): p.kill(); p.join()
            results.close(); results.join_thread()
    def check_integrity(self):
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0], 'ok')
    def test_eight_processes(self):
        results = self.verify_many(8)
        self.assertEqual(results.count('AUTHENTIC_BOUNDED_SAMPLE'),1)
        self.assertEqual(results.count('REJECT'),7); self.check_integrity()
    def test_new_verifier_rejects_replay(self):
        self.assertEqual(self.verify_many(1),['AUTHENTIC_BOUNDED_SAMPLE'])
        self.assertEqual(self.verify_many(1),['REJECT']); self.check_integrity()
    def test_crash_before_commit(self):
        p=self.ctx.Process(target=crash_worker,args=(self.path,self.message[0],False)); p.start(); self.finish(p,73)
        self.check_integrity(); self.assertEqual(self.verify_many(1),['AUTHENTIC_BOUNDED_SAMPLE'])
    def test_crash_after_commit(self):
        p=self.ctx.Process(target=crash_worker,args=(self.path,self.message[0],True)); p.start(); self.finish(p,73)
        self.check_integrity(); self.assertEqual(self.verify_many(1),['REJECT'])

if __name__ == '__main__': unittest.main(verbosity=2)
