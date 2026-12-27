"""Bounded, read-only Linux process observation; not atomic attestation."""
import os
import select
import subprocess
import unittest
from contextlib import ExitStack

class Indeterminate(RuntimeError):
    pass

def exited(fd):
    p = select.poll()
    p.register(fd, select.POLLIN)
    return bool(p.poll(0))

def read_at(directory, name):
    with os.fdopen(os.open(name, os.O_RDONLY | os.O_CLOEXEC,
                           dir_fd=directory), 'rb') as stream:
        return stream.read(65536)

def sample(pid):
    if type(pid) is not int or pid <= 0:
        raise ValueError('positive integer PID required')
    try:
        with ExitStack() as stack:
            handle = os.pidfd_open(pid)
            stack.callback(os.close, handle)
            directory = os.open(f'/proc/{pid}', os.O_DIRECTORY | os.O_RDONLY | os.O_CLOEXEC)
            stack.callback(os.close, directory)
            if exited(handle):
                raise Indeterminate('subject exited before sampling')
            status = read_at(directory, 'status')
            fields = dict(line.split(b':', 1) for line in status.splitlines() if b':' in line)
            if int(fields[b'Pid']) != pid or exited(handle):
                raise Indeterminate('identity or liveness check failed')
            return {k.decode(): fields[k].strip().decode() for k in
                    (b'Pid', b'Uid', b'NoNewPrivs', b'Seccomp', b'CapEff')}
    except (OSError, KeyError, ValueError) as exc:
        raise Indeterminate('observation unavailable') from exc

class Tests(unittest.TestCase):
    def test_self(self):
        self.assertEqual(int(sample(os.getpid())['Pid']), os.getpid())
    def test_unmodified_subject(self):
        with subprocess.Popen(['/bin/sleep', '10']) as child:
            try:
                self.assertEqual(int(sample(child.pid)['Pid']), child.pid)
            finally:
                child.terminate()
    def test_stale_descriptors(self):
        with subprocess.Popen(['/bin/sleep', '10']) as child, ExitStack() as stack:
            fd = os.pidfd_open(child.pid)
            stack.callback(os.close, fd)
            directory = os.open(f'/proc/{child.pid}', os.O_DIRECTORY | os.O_RDONLY)
            stack.callback(os.close, directory)
            self.assertFalse(exited(fd))
            self.assertIn(b'Pid:', read_at(directory, 'status'))
            child.terminate()
            child.wait(timeout=5)
            self.assertTrue(exited(fd))
            with self.assertRaises(OSError):
                read_at(directory, 'status')
    def test_invalid_pid(self):
        for pid in (0, -1, True, '1'):
            with self.assertRaises(ValueError):
                sample(pid)

if __name__ == '__main__':
    unittest.main(verbosity=2)
