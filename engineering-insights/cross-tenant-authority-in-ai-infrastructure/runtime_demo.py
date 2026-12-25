"""Standalone synthetic cooperative jobs and bounded evidence verification."""
from dataclasses import dataclass, field
from threading import Lock, Event
import hashlib
import json

@dataclass
class Job:
    owner: str
    stop: Event = field(default_factory=Event)
    started: Event = field(default_factory=Event)

class Runtime:
    def __init__(self, cap=2):
        self.cap = cap
        self.lock = Lock()
        self.jobs = {}
        self.records = []

    def reserve(self, owner, job_id):
        with self.lock:
            if job_id in self.jobs or sum(j.owner == owner for j in self.jobs.values()) >= self.cap:
                return None
            job = Job(owner)
            self.jobs[job_id] = job
            self.records.append({'event':'reserve','owner':owner,'job':job_id})
            return job

    def cancel(self, owner, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if job is None or job.owner != owner:
                return False
            job.stop.set()
            self.records.append({'event':'cancel','owner':owner,'job':job_id})
            return True

    def run(self, job_id, job, finish):
        job.started.set()
        try:
            if not finish.wait(5):
                raise TimeoutError('test harness timeout')
            return 'cancelled' if job.stop.is_set() else 'completed'
        finally:
            with self.lock:
                if self.jobs.get(job_id) is job:
                    del self.jobs[job_id]
                    self.records.append({'event':'release','owner':job.owner,'job':job_id})

    def snapshot(self):
        with self.lock:
            return json.dumps(self.records, sort_keys=True, separators=(',', ':')).encode()

def digest(snapshot):
    return hashlib.sha256(snapshot).hexdigest()
