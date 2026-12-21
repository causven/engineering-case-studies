"""Standalone educational fault-injection model; no production integration."""
import sqlite3
from contextlib import closing
import json
from concurrent.futures import ThreadPoolExecutor
from tempfile import TemporaryDirectory
from pathlib import Path

CASES = {
    'normal': (200, 90, 90), 'false_success': (200, 90, 100),
    'duplicate': (200, 90, 80), 'timeout_after_commit': (None, None, 90),
    'timeout_before_commit': (None, None, 100), 'stale_read': (200, 100, 90),
    'partial_write': (200, 90, 95), 'wrong_quantity': (200, 90, 85),
    'rollback': (500, None, 100), 'error_after_commit': (500, None, 90),
    'wrong_item': (200, 90, 100), 'no_content': (204, None, 90),
    'accepted_pending': (202, None, 100), 'malformed_body': (200, 'invalid', 90),
    'lost_update': (200, 80, 90), 'concurrent_atomic': (200, 80, 80),
}

def run_case(name):
    status, reported, target = CASES[name]
    with TemporaryDirectory() as d:
        path = str(Path(d) / 'inventory.db')
        with closing(sqlite3.connect(path)) as db, db:
            db.execute('CREATE TABLE stock (sku TEXT PRIMARY KEY, qty INTEGER CHECK(qty >= 0))')
            db.executemany('INSERT INTO stock VALUES (?,?)', [('A',100),('B',100)])
        def decrement():
            with closing(sqlite3.connect(path, timeout=5)) as db, db:
                db.execute("UPDATE stock SET qty=qty-10 WHERE sku='A'")
        if name == 'concurrent_atomic':
            with ThreadPoolExecutor(max_workers=2) as pool:
                list(pool.map(lambda _: decrement(), range(2)))
        elif name == 'lost_update':
            # Deterministic interleaving: two readers observe the same initial value.
            with closing(sqlite3.connect(path)) as a, closing(sqlite3.connect(path)) as b:
                x = a.execute("SELECT qty FROM stock WHERE sku='A'").fetchone()[0]
                y = b.execute("SELECT qty FROM stock WHERE sku='A'").fetchone()[0]
                a.execute("UPDATE stock SET qty=? WHERE sku='A'", (x-10,)); a.commit()
                b.execute("UPDATE stock SET qty=? WHERE sku='A'", (y-10,)); b.commit()
        elif name == 'rollback':
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE stock SET qty=90 WHERE sku='A'"); db.rollback()
        elif name == 'wrong_item':
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE stock SET qty=90 WHERE sku='B'")
        else:
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("UPDATE stock SET qty=? WHERE sku='A'", (target,))
        with closing(sqlite3.connect(path)) as db, db:
            actual = dict(db.execute('SELECT sku,qty FROM stock'))
    expected = 80 if name in ('lost_update','concurrent_atomic') else 90
    return dict(case=name,http=status,reported=reported,expected=expected,actual=actual,
                state_matches=actual=={'A':expected,'B':100},
                body_matches=reported==expected,transport_2xx=status is not None and 200<=status<300)

if __name__ == '__main__':
    print(json.dumps([run_case(n) for n in CASES], indent=2))
