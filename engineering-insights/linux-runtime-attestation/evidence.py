"""Illustrative signed observation protocol, not hardware attestation."""
import json
import secrets
import unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.exceptions import InvalidSignature

def encode(nonce, state):
    if type(nonce) is not str or type(state) is not int or state not in (0, 1):
        raise ValueError('invalid observation')
    return json.dumps({'domain':'runtime-observation-v1','nonce':nonce,'nnp':state}, sort_keys=True, separators=(',', ':')).encode()

class Verifier:
    def __init__(self, public_key):
        self.key = public_key
        self.pending = set()
    def challenge(self):
        nonce = secrets.token_hex(32)
        self.pending.add(nonce)
        return nonce
    def verify(self, nonce, state, signature):
        if nonce not in self.pending:
            return 'REJECT'
        try:
            self.key.verify(signature, encode(nonce, state))
        except (InvalidSignature, ValueError):
            return 'REJECT'
        self.pending.remove(nonce)
        return 'AUTHENTIC_OBSERVATION'  # deliberately not a policy PASS

class Tests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.v = Verifier(self.key.public_key())
        self.n = self.v.challenge()
        self.sig = self.key.sign(encode(self.n, 1))
    def test_valid(self):
        self.assertEqual(self.v.verify(self.n, 1, self.sig), 'AUTHENTIC_OBSERVATION')
    def test_tamper(self):
        self.assertEqual(self.v.verify(self.n, 0, self.sig), 'REJECT')
    def test_replay(self):
        self.v.verify(self.n, 1, self.sig)
        self.assertEqual(self.v.verify(self.n, 1, self.sig), 'REJECT')
    def test_wrong_key(self):
        sig = Ed25519PrivateKey.generate().sign(encode(self.n, 1))
        self.assertEqual(self.v.verify(self.n, 1, sig), 'REJECT')
    def test_wrong_challenge(self):
        self.assertEqual(self.v.verify(self.v.challenge(), 1, self.sig), 'REJECT')
    def test_signed_false_claim(self):
        actual_state = 0
        self.assertNotEqual(actual_state, 1)
        self.assertEqual(self.v.verify(self.n, 1, self.sig), 'AUTHENTIC_OBSERVATION')

if __name__ == '__main__':
    unittest.main(verbosity=2)
