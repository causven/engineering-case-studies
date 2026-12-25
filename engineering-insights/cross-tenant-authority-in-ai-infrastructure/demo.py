"""Synthetic teaching model; no real infrastructure or MCP transport."""
from dataclasses import dataclass, replace
from threading import Lock
from concurrent.futures import ThreadPoolExecutor

@dataclass(frozen=True)
class Context:
    tenant: str = 'A'
    session: str = 's1'
    target: str = 'd1'
    operation: str = 'read'
    epoch: int = 1

@dataclass(frozen=True)
class Grant:
    id: str
    context: Context
    expires: int = 10

class Gateway:
    def __init__(self, strict=True):
        self.strict = strict
        self.lock = Lock()
        self.grants = {'g1': Grant('g1', Context())}
        self.used = set()
        self.events = []
        self.active = {}

    def execute(self, key, context, now=1):
        with self.lock:
            grant = self.grants.get(key)
            if grant is None:
                return False
            if self.strict and (grant.context != context or now >= grant.expires or key in self.used):
                return False
            self.used.add(key)
            self.events.append((key, context))
            return True

    def reserve(self, tenant):
        with self.lock:
            count = self.active.get(tenant, 0)
            if self.strict and count >= 2:
                return False
            self.active[tenant] = count + 1
            return True

    def cancel(self, caller, owner):
        return not self.strict or caller == owner


def scenarios(strict):
    c = Context()
    results = {}
    for name, request in [('E01 tenant', replace(c, tenant='B')), ('E04 stale epoch', replace(c, epoch=0)), ('E05 target', replace(c, target='d2')), ('E06 scope', replace(c, operation='write'))]:
        results[name] = not Gateway(strict).execute('g1', request)
    g = Gateway(strict)
    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda x: g.execute('g1', x), [c, replace(c, session='s2')]))
    results['E02 concurrent session'] = outcomes == [True, False]
    g = Gateway(strict)
    results['E03 replay'] = g.execute('g1', c) and not g.execute('g1', c)
    results['E07 cancellation'] = not Gateway(strict).cancel('B', 'A')
    g = Gateway(strict)
    g.execute('g1', replace(c, tenant='B'))
    results['E08 evidence attribution'] = all(g.grants[k].context == ctx for k, ctx in g.events)
    g = Gateway(strict)
    results['E09 resource cap'] = g.reserve('A') and g.reserve('A') and not g.reserve('A') and g.reserve('B')
    g = Gateway(strict)
    results['E10 fail closed'] = not g.execute('missing', c) and not g.execute('g1', c, now=10)
    return results

if __name__ == '__main__':
    baseline, protected = scenarios(False), scenarios(True)
    assert Gateway().execute('g1', Context())
    for name in sorted(protected):
        print(f'{name}: baseline={baseline[name]} protected={protected[name]}')
    assert all(protected.values())
    assert not any(baseline.values())
    print('10/10 protected scenario assertions; 0/10 baseline.')
