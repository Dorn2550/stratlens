"""Synthetic design check for the Day 1 Junie review, independent of GRID."""
import sqlite3
from contextlib import closing

import pytest


def test_repeated_casts_and_reimport():
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute("""CREATE TABLE casts (
            round_id INTEGER NOT NULL, source_cast_id TEXT NOT NULL,
            ability TEXT NOT NULL, x REAL, y REAL,
            UNIQUE(round_id, source_cast_id)
        )""")
        rows = [(1, "a", "trap", None, 0.5), (1, "b", "trap", None, 0.5)]
        insert = "INSERT INTO casts VALUES (?, ?, ?, ?, ?)"
        db.executemany(insert, rows)
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(insert, rows[0])
        assert db.execute(
            "SELECT COUNT(*), COUNT(DISTINCT round_id), COUNT(x) FROM casts"
        ).fetchone() == (2, 1, 0)
