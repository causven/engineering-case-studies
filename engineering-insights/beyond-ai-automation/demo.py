"""Standalone teaching example. No external systems or proprietary code."""
import sqlite3


def new_database():
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.executescript("""
        CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), version INTEGER NOT NULL);
        INSERT INTO state VALUES (1, 1);
        CREATE TABLE journal (intent TEXT PRIMARY KEY NOT NULL,
                              expected INTEGER NOT NULL, desired INTEGER NOT NULL);
    """)
    return db


def snapshot(db):
    return (db.execute("SELECT version FROM state WHERE id=1").fetchone()[0],
            db.execute("SELECT COUNT(*) FROM journal").fetchone()[0])


def apply_change(db, intent, expected, desired, *, authorized=False, fail=False):
    """The caller's boolean is a simulated policy decision, not real authentication."""
    if authorized is not True:
        return "DENIED"
    if db.in_transaction:
        raise ValueError("An idle connection is required")
    if not isinstance(intent, str) or not intent or type(expected) is not int or type(desired) is not int:
        raise ValueError("Invalid teaching-example input")
    db.execute("BEGIN IMMEDIATE")
    try:
        prior = db.execute("SELECT expected, desired FROM journal WHERE intent=?", (intent,)).fetchone()
        if prior is not None:
            db.rollback()
            return "NOOP" if prior == (expected, desired) else "HOLD"
        if snapshot(db)[0] != expected:
            db.rollback()
            return "HOLD"
        db.execute("INSERT INTO journal VALUES (?, ?, ?)", (intent, expected, desired))
        db.execute("UPDATE state SET version=? WHERE id=1", (desired,))
        if fail:
            db.rollback()
            return "ROLLED_BACK"
        if snapshot(db)[0] != desired:
            db.rollback()
            return "ROLLED_BACK"
        db.commit()
        return "COMMITTED"
    except BaseException:
        if db.in_transaction:
            db.rollback()
        raise


if __name__ == "__main__":
    db = new_database()
    try:
        print("Before:", snapshot(db))
        print(apply_change(db, "example-1", 1, 2, authorized=True, fail=True))
        print("After:", snapshot(db))
    finally:
        db.close()
