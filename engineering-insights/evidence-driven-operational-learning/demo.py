"""Synthetic teaching example; no real AI, evidence verification or execution."""
from dataclasses import dataclass
import json

@dataclass(frozen=True)
class Lesson:
    context: str
    method: str
    outcome: str
    reviewed: bool = True
    current: bool = True


def naive(memory, context):
    # All records share the same fictional symptom.
    return next((x.method for x in reversed(memory) if x.outcome == 'PASS'), 'HOLD')


def evidence_aware(memory, context):
    relevant = [x for x in memory if x.context == context and x.reviewed and x.current]
    passed = {x.method for x in relevant if x.outcome == 'PASS'}
    failed = {x.method for x in relevant if x.outcome == 'FAIL'}
    if len(passed) != 1 or passed & failed:
        return 'HOLD'
    return next(iter(passed))

A = 'method-A'
B = 'method-B'
C = 'env-v2'
D = 'env-v1'
# Expected answers are stipulated by the synthetic fixture, not learned.
CASES = [
    ('compatible success', [Lesson(C,A,'PASS')], A),
    ('wrong environment', [Lesson(D,A,'PASS')], 'HOLD'),
    ('unreviewed success', [Lesson(C,A,'PASS',False)], 'HOLD'),
    ('superseded evidence', [Lesson(C,A,'PASS',current=False)], 'HOLD'),
    ('contradictory evidence', [Lesson(C,A,'PASS'),Lesson(C,A,'FAIL')], 'HOLD'),
    ('recent incompatible success', [Lesson(C,A,'PASS'),Lesson(D,B,'PASS')], A),
    ('recent unreviewed success', [Lesson(C,A,'PASS'),Lesson(C,B,'PASS',False)], A),
    ('negative evidence only', [Lesson(C,A,'FAIL')], 'HOLD'),
    ('two supported alternatives', [Lesson(C,A,'PASS'),Lesson(C,B,'PASS')], 'HOLD'),
    ('no prior experience', [], 'HOLD'),
    # Counterexample: both policies trust a reviewed but false fixture record.
    ('incorrectly reviewed evidence', [Lesson(C,A,'PASS')], 'HOLD'),
    # Counterexample: exact-match retrieval misses a safe transferable lesson.
    ('transferable context not represented', [Lesson(D,A,'PASS')], A),
]


def evaluate():
    rows = []
    for name, memory, expected in CASES:
        rows.append(dict(scenario=name, expected=expected,
                         baseline=naive(memory,C), guarded=evidence_aware(memory,C)))
    metrics = {}
    for policy in ('baseline','guarded'):
        metrics[policy] = dict(
            correct=sum(r[policy] == r['expected'] for r in rows),
            unsupported_or_wrong_advice=sum(r[policy] != 'HOLD' and r[policy] != r['expected'] for r in rows),
            missed_valid_advice=sum(r[policy] == 'HOLD' and r['expected'] != 'HOLD' for r in rows),
            total=len(rows))
    return dict(scenarios=rows, metrics=metrics)

if __name__ == '__main__':
    print(json.dumps(evaluate(), indent=2))
