import unittest, tempfile, os, time, sqlite3
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from freshness import Ledger, collect, payload
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.path=os.path.join(self.tmp.name,'ledger.db'); self.key=Ed25519PrivateKey.generate(); self.l=Ledger(self.path,self.key.public_key())
    def message(self,ttl=5_000_000_000):
        n,i=self.l.issue(os.getpid(),ttl); o,s=collect(self.key,n,i); return n,i,o,s
    def test_valid(self): self.assertEqual(self.l.verify(*self.message()),'AUTHENTIC_BOUNDED_SAMPLE')
    def test_restart_replay(self):
        m=self.message(); self.assertEqual(self.l.verify(*m),'AUTHENTIC_BOUNDED_SAMPLE'); self.assertEqual(Ledger(self.path,self.key.public_key()).verify(*m),'REJECT')
    def test_expired(self):
        m=self.message(1); self.assertEqual(self.l.verify(*m),'REJECT')
    def test_concurrent(self):
        m=self.message()
        with ThreadPoolExecutor(8) as pool: results=list(pool.map(lambda _: self.l.verify(*m),range(8)))
        self.assertEqual(results.count('AUTHENTIC_BOUNDED_SAMPLE'),1); self.assertEqual(results.count('REJECT'),7)
    def test_wrong_instance_signed(self):
        n,i,o,s=self.message(); i[2]+=1; self.assertEqual(self.l.verify(n,i,o,self.key.sign(payload(n,i,o))),'REJECT')
    def test_unknown_challenge(self):
        n,i,o,s=self.message(); n='0'*64; self.assertEqual(self.l.verify(n,i,o,self.key.sign(payload(n,i,o))),'REJECT')
    def test_tamper_no_consumption(self):
        n,i,o,s=self.message(); bad=dict(o,NoNewPrivs=str(1-int(o['NoNewPrivs']))); self.assertEqual(self.l.verify(n,i,bad,s),'REJECT'); self.assertEqual(self.l.verify(n,i,o,s),'AUTHENTIC_BOUNDED_SAMPLE')
    def test_boot_mismatch(self):
        m=self.message()
        with patch('freshness.boot_id',return_value='different-boot'):
            self.assertEqual(self.l.verify(*m),'REJECT')
        self.assertEqual(self.l.verify(*m),'AUTHENTIC_BOUNDED_SAMPLE')
    def test_namespace_mismatch(self):
        n,i,o,s=self.message(); i[4]+=1
        self.assertEqual(self.l.verify(n,i,o,self.key.sign(payload(n,i,o))),'REJECT')
    def test_ledger_boot_mismatch(self):
        m=self.message()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE challenges_v2 SET boot='old-boot'")
        self.assertEqual(self.l.verify(*m),'REJECT')
if __name__=='__main__': unittest.main(verbosity=2)
