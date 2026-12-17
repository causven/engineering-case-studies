"""Synthetic qualification-report validation; no product code or external I/O."""
from collections import Counter
from copy import deepcopy
import json

# A teaching fixture fixed before report evaluation. In production, the
# required plan must be independently authorized and protected.
PLAN = {
    'plan_id': 'example-plan-v1',
    'run_id': 'example-run-42',
    'scope': 'fictional-component-v1',
    'required': ('T01', 'T02', 'T03', 'T04'),
}


def naive_green(report):
    """Intentionally weak baseline: all reported rows say PASS."""
    rows = report.get('results') if isinstance(report, dict) else None
    return bool(isinstance(rows, list) and rows and all(
        isinstance(row, dict) and row.get('status') == 'PASS' for row in rows
    ))


def evaluate(plan, report):
    """Check report structure and coverage, not the truth of reported results."""
    if not isinstance(report, dict):
        return 'HOLD', 'invalid report'
    for key in ('plan_id', 'run_id', 'scope'):
        if report.get(key) != plan[key]:
            return 'HOLD', 'context mismatch: ' + key
    rows = report.get('results')
    if not isinstance(rows, list):
        return 'HOLD', 'invalid results'
    for row in rows:
        if (not isinstance(row, dict) or set(row) != {'id', 'status'}
                or not isinstance(row['id'], str)
                or not isinstance(row['status'], str)
                or row['status'] not in ('PASS', 'FAIL', 'SKIP')):
            return 'HOLD', 'invalid result row'
    counts = Counter(row['id'] for row in rows)
    if counts != Counter(plan['required']):
        return 'HOLD', 'missing, repeated or unexpected test identifier'
    if any(row['status'] == 'FAIL' for row in rows):
        return 'FAIL', 'reported failure in complete roster'
    if any(row['status'] == 'SKIP' for row in rows):
        return 'HOLD', 'mandatory test skipped'
    return 'REPORT_ACCEPTED', 'complete matching report; truth not established'


def fixtures():
    good = {key: PLAN[key] for key in ('plan_id', 'run_id', 'scope')}
    good['results'] = [{'id': key, 'status': 'PASS'} for key in PLAN['required']]
    def modified(fn):
        report = deepcopy(good)
        fn(report)
        return report
    return [
        ('complete', good, 'REPORT_ACCEPTED', True),
        ('missing_test', modified(lambda r: r['results'].pop()), 'HOLD', True),
        ('duplicate_replaces_test', modified(lambda r: r['results'].__setitem__(3, {'id': 'T01', 'status': 'PASS'})), 'HOLD', True),
        ('unexpected_test', modified(lambda r: r['results'].__setitem__(3, {'id': 'T99', 'status': 'PASS'})), 'HOLD', True),
        ('extra_test', modified(lambda r: r['results'].append({'id': 'T99', 'status': 'PASS'})), 'HOLD', True),
        ('wrong_plan', modified(lambda r: r.update(plan_id='example-plan-v0')), 'HOLD', True),
        ('stale_run', modified(lambda r: r.update(run_id='example-run-41')), 'HOLD', True),
        ('wrong_scope', modified(lambda r: r.update(scope='fictional-component-v0')), 'HOLD', True),
        ('mandatory_skip', modified(lambda r: r['results'][2].update(status='SKIP')), 'HOLD', False),
        ('reported_failure', modified(lambda r: r['results'][2].update(status='FAIL')), 'FAIL', False),
        ('empty_report', modified(lambda r: r.update(results=[])), 'HOLD', False),
        ('malformed_status', modified(lambda r: r['results'][2].update(status=['PASS'])), 'HOLD', False),
        ('missing_status', modified(lambda r: r['results'][2].pop('status')), 'HOLD', False),
        ('reordered_results', modified(lambda r: r['results'].reverse()), 'REPORT_ACCEPTED', True),
        # Same visible report as complete; fictional external fact is that
        # no tests were executed. Neither validator sees that external fact.
        ('fabricated_complete_report', deepcopy(good), 'REPORT_ACCEPTED', True),
    ]


def run():
    output = []
    for name, report, expected, _ in fixtures():
        decision, reason = evaluate(PLAN, report)
        output.append({'scenario': name, 'naive_green': naive_green(report),
                       'report_decision': decision, 'expected': expected,
                       'reason': reason})
    return {'scenarios': output, 'metrics': {
        'fixtures': len(output),
        'naive_green_for_hold_or_fail': sum(r['naive_green'] and r['expected'] != 'REPORT_ACCEPTED' for r in output),
        'report_gate_matches_expected': sum(r['report_decision'] == r['expected'] for r in output),
        'note': 'Expected decisions concern report acceptance, not proof of actual execution.'}}


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
