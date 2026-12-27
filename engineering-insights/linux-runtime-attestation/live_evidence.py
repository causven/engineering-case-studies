"""Signed bounded observations; trusted collector, not hardware attestation."""
import json, os, secrets, subprocess, sys, unittest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature
from identity_probe import sample

FIELDS = {'Pid', 'Uid', 'NoNewPrivs', 'Seccomp', 'CapEff'}

def canonical(nonce, pid, observation):
    if type(nonce) is not str or len(nonce) != 64 or any(c not in '0123456789abcdef' for c in nonce):
        raise ValueError('nonce')
    if type(pid) is not int or pid <= 0 or type(observation) is not dict or set(observation) != FIELDS:
        raise ValueError('schema')
    if any(type(v) is not str or len(v) > 128 for v in observation.values()):
        raise ValueError('field')
    if observation['Pid'] != str(pid) or observation['NoNewPrivs'] not in ('0','1') or observation['Seccomp'] not in ('0','1','2'):
        raise ValueError('state')
    if len(observation['Uid'].split()) != 4 or any(not v.isascii() or not v.isdecimal() for v in observation['Uid'].split()):
        raise ValueError('uid')
    if not observation['CapEff'] or any(c not in '0123456789abcdef' for c in observation['CapEff']):
        raise ValueError('capabilities')
    return json.dumps({'domain':'causven-live-v1','nonce':nonce,'pid':pid,'observation':observation},sort_keys=True,separators=(',',':')).encode()

def verify(key, nonce, pid, message):
    try:
        if type(message) is not dict or set(message) != {'nonce','pid','observation','signature'} or message['nonce'] != nonce or type(message['pid']) is not int or message['pid'] != pid:
            return 'REJECT'
        key.verify(bytes.fromhex(message['signature']), canonical(nonce,pid,message['observation']))
    except (ValueError, TypeError, InvalidSignature):
        return 'REJECT'
    return 'AUTHENTIC_BOUNDED_SAMPLE'

def worker():
    key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(sys.argv[2]))
    pid = int(sys.argv[3]); nonce = secrets.token_hex(32)
    print(nonce, flush=True)
    line = sys.stdin.buffer.readline(4097)
    try:
        if len(line)>4096: raise ValueError('size')
        message=json.loads(line)
        print(verify(key,nonce,pid,message),flush=True)
    except (ValueError, UnicodeError): print('REJECT',flush=True)

class Tests(unittest.TestCase):
    def run_case(self, mode, expected):
        key=Ed25519PrivateKey.generate()
        with subprocess.Popen(['/bin/sleep','20']) as subject:
            try:
                with subprocess.Popen([sys.executable,__file__,'worker',key.public_key().public_bytes_raw().hex(),str(subject.pid)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True) as verifier:
                    try:
                        nonce=verifier.stdout.readline().strip()
                        obs=sample(subject.pid)
                        sig=key.sign(canonical(nonce,subject.pid,obs)).hex()
                        msg={'nonce':nonce,'pid':subject.pid,'observation':obs,'signature':sig}
                        if mode=='tamper': obs['NoNewPrivs']=str(1-int(obs['NoNewPrivs']))
                        if mode=='pid': msg['pid']+=1
                        if mode=='nonce': msg['nonce']='0'*64
                        if mode=='schema': obs['extra']='unexpected'
                        if mode=='wrong_key': msg['signature']=Ed25519PrivateKey.generate().sign(canonical(nonce,subject.pid,obs)).hex()
                        out,_=verifier.communicate(json.dumps(msg)+'\n',timeout=5)
                        self.assertEqual(verifier.returncode,0); self.assertEqual(out.strip(),expected)
                    finally:
                        if verifier.poll() is None: verifier.kill(); verifier.wait()
            finally: subject.terminate()
    def test_live(self): self.run_case('live','AUTHENTIC_BOUNDED_SAMPLE')
    def test_tamper(self): self.run_case('tamper','REJECT')
    def test_pid(self): self.run_case('pid','REJECT')
    def test_nonce(self): self.run_case('nonce','REJECT')
    def test_schema(self): self.run_case('schema','REJECT')
    def test_wrong_key(self): self.run_case('wrong_key','REJECT')

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker': worker()
    else: unittest.main(verbosity=2)
