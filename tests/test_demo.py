from contextlib import closing
from sqlite3 import IntegrityError

import pytest

from backend.scripts.init_db import connect
from backend.scripts.seed_demo import seed


@pytest.fixture
def demo(tmp_path):
    path = tmp_path / "test.sqlite"
    seed(path)
    seed(path)
    with closing(connect(path)) as db:
        yield db, path


def test_join_and_identity(demo):
    db, _ = demo
    assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
    assert db.execute("PRAGMA foreign_key_check").fetchall() == []
    assert db.execute("""
        SELECT COUNT(*), COUNT(DISTINCT r.id), COUNT(DISTINCT m.id)
        FROM utility_events u
        JOIN rounds r ON r.id=u.round_id
        JOIN games g ON g.id=r.game_id
        JOIN matches m ON m.id=g.match_id
        JOIN datasets d ON d.id=m.dataset_id
        WHERE EXISTS (SELECT 1 FROM player_positions p WHERE p.round_id=r.id AND p.player_id=u.player_id)
        AND d.source='synthetic' AND u.ability='Alarmbot'
    """).fetchone() == (2, 1, 1)
    assert db.execute("SELECT COUNT(*) FROM rounds").fetchone() == (2,)
    assert db.execute("SELECT cast_x,cast_y FROM utility_events WHERE player_id='p2'").fetchone() == (None, 40)


def test_rollback(demo):
    db, path = demo
    with db:
        db.execute("DELETE FROM player_positions")
        db.execute("UPDATE utility_events SET cast_x=22 WHERE player_id='p1'")
    with pytest.raises(IntegrityError):
        seed(path)
    assert db.execute("SELECT COUNT(*) FROM player_positions").fetchone() == (0,)
    assert db.execute("SELECT cast_x FROM utility_events WHERE player_id='p1'").fetchone() == (22,)


def test_foreign_keys_and_round_scope(demo):
    db, _ = demo
    with pytest.raises(IntegrityError):
        db.execute("INSERT INTO buy_states VALUES ('demo:r1','unknown',10,0)")
    db.execute("INSERT INTO games VALUES ('g2','demo:m',2,'Haven')")
    db.execute("INSERT INTO rounds VALUES ('r3','g2',1,NULL,NULL)")
    with pytest.raises(IntegrityError):
        db.execute("INSERT INTO round_players VALUES ('r3','p1','demo:g','attack')")
