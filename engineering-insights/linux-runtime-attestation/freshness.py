"""Local verifier ledger. Assumes trusted host clock, procfs and collector."""
import os, time, sqlite3, secrets, json, select
from contextlib import closing
from cryptography.exceptions import InvalidSignature
from live_evidence import canonical
from identity_probe import sample, exited, read_at, Indeterminate


def boot_id():
    with open("/proc/sys/kernel/random/boot_id") as f: return f.read().strip()

def instance(pid):
    if type(pid) is not int or pid <= 0: raise ValueError("pid")
    with closing_fd(os.pidfd_open(pid)) as fd:
        with closing_fd(os.open(f'/proc/{pid}', os.O_RDONLY | os.O_DIRECTORY)) as directory:
            raw = read_at(directory, 'stat')
            start = int(raw.rsplit(b')', 1)[1].split()[19])
            if exited(fd): raise Indeterminate('exited')
            ns = os.stat('ns/pid', dir_fd=directory)
            observer = os.stat('/proc/self/ns/pid')
            if exited(fd): raise Indeterminate('exited')
            return [boot_id(), pid, start, ns.st_dev, ns.st_ino, observer.st_dev, observer.st_ino]

from contextlib import contextmanager
@contextmanager
def closing_fd(fd):
    try: yield fd
    finally: os.close(fd)


def payload(nonce, identity, observation):
    return b'causven-fresh-v2\0' + json.dumps(identity,separators=(',',':')).encode() + b'\0' + canonical(nonce,identity[1],observation)


def collect(key, nonce, identity):
    if instance(identity[1]) != identity: raise Indeterminate('instance mismatch')
    obs = sample(identity[1])
    if instance(identity[1]) != identity: raise Indeterminate('instance changed')
    return obs, key.sign(payload(nonce,identity,obs))


class Ledger:
    def __init__(self,path,key):
        self.path,self.key=path,key
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS challenges_v2(nonce TEXT PRIMARY KEY, identity TEXT NOT NULL, expires INTEGER NOT NULL, boot TEXT NOT NULL, used INTEGER NOT NULL DEFAULT 0)')
    def issue(self,pid,ttl_ns=5_000_000_000):
        if type(ttl_ns) is not int or not 0 < ttl_ns <= 60_000_000_000: raise ValueError('ttl')
        identity=instance(pid); nonce=secrets.token_hex(32)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute('INSERT INTO challenges_v2(nonce,identity,expires,boot) VALUES(?,?,?,?)',(nonce,json.dumps(identity),time.monotonic_ns()+ttl_ns,identity[0]))
        return nonce,identity
    def verify(self,nonce,identity,obs,signature):
        try:
            self.key.verify(signature,payload(nonce,identity,obs))
            if instance(identity[1]) != identity: return 'REJECT'
            with closing(sqlite3.connect(self.path)) as db, db:
                db.execute('BEGIN IMMEDIATE')
                changed=db.execute('UPDATE challenges_v2 SET used=1 WHERE nonce=? AND identity=? AND used=0 AND expires>? AND boot=?',(nonce,json.dumps(identity),time.monotonic_ns(),boot_id())).rowcount
                return 'AUTHENTIC_BOUNDED_SAMPLE' if changed==1 else 'REJECT'
        except (InvalidSignature, ValueError, TypeError, IndexError, OSError, Indeterminate, sqlite3.Error): return 'REJECT'
