"""Separate-process verifier demonstration; not a separate trust domain."""
import json, subprocess, sys, secrets, unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

def canonical(nonce, samples):
    if type(nonce) is not str or len(nonce)!=64 or any(c not in '0123456789abcdef' for c in nonce):
        raise ValueError('nonce')
    if type(samples) is not list or len(samples)!=2 or any(type(x) is not int or x not in (0,1) for x in samples):
        raise ValueError('samples')
    return json.dumps({'domain':'causven-temporal-v1','nonce':nonce,'samples':samples},sort_keys=True,separators=(',',':')).encode()

def verify(key, nonce, message):
    try:
        if type(message) is not dict or set(message)!= {'nonce','samples','signature'} or message['nonce']!=nonce:
            return 'REJECT'
        key.verify(bytes.fromhex(message['signature']),canonical(nonce,message['samples']))
    except (ValueError,TypeError,InvalidSignature):
        return 'REJECT'
    if message['samples'][0]!=message['samples'][1]:
        return 'INDETERMINATE'
    return 'AUTHENTIC_CONSISTENT_SAMPLES' # not proof of continuous state

def worker():
    key=Ed25519PublicKey.from_public_bytes(bytes.fromhex(sys.argv[2]))
    nonce=secrets.token_hex(32)
    print(nonce,flush=True)
    line=sys.stdin.buffer.readline(4097)
    if len(line)>4096: print('REJECT');return
    try: message=json.loads(line)
    except (ValueError,UnicodeError): print('REJECT');return
    print(verify(key,nonce,message),flush=True)

class Tests(unittest.TestCase):
    def run_case(self,samples,expected,tamper=False,wrong_key=False,wrong_nonce=False):
        key=Ed25519PrivateKey.generate()
        with subprocess.Popen([sys.executable,__file__,'worker',key.public_key().public_bytes_raw().hex()],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as p:
            try:
                nonce=p.stdout.readline().strip()
                if wrong_nonce: nonce='0'*64
                signer=Ed25519PrivateKey.generate() if wrong_key else key
                sig=signer.sign(canonical(nonce,samples)).hex()
                msg={'nonce':nonce,'samples':[1,1] if tamper else samples,'signature':sig}
                out,_=p.communicate(json.dumps(msg)+'\n',timeout=5)
                self.assertEqual(p.returncode,0);self.assertEqual(out.strip(),expected)
            finally:
                if p.poll() is None:p.kill();p.wait()
    def test_consistent(self): self.run_case([1,1],'AUTHENTIC_CONSISTENT_SAMPLES')
    def test_drift(self): self.run_case([0,1],'INDETERMINATE')
    def test_tamper(self): self.run_case([0,1],'REJECT',tamper=True)
    def test_wrong_key(self): self.run_case([1,1],'REJECT',wrong_key=True)
    def test_wrong_nonce(self): self.run_case([1,1],'REJECT',wrong_nonce=True)
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':worker()
    else:unittest.main(verbosity=2)
