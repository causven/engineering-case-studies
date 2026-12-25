"""Separate verifier; expected digest and ownership map must be trusted inputs."""
import hashlib
import json
import hmac

def verify(snapshot, expected_digest, expected_owners):
    if not hmac.compare_digest(hashlib.sha256(snapshot).hexdigest(), expected_digest):
        return False
    try:
        records = json.loads(snapshot)
        active, seen = set(), set()
        for r in records:
            job, owner, event = r['job'], r['owner'], r['event']
            if expected_owners.get(job) != owner or job not in expected_owners:
                return False
            if event == 'reserve' and job not in seen:
                active.add(job); seen.add(job)
            elif event == 'cancel' and job in active:
                pass
            elif event == 'release' and job in active:
                active.remove(job)
            else:
                return False
        return not active and seen == set(expected_owners)
    except (ValueError, TypeError, KeyError, AttributeError):
        return False
