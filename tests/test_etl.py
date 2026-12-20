import json
import sqlite3
from contextlib import closing

import pytest
import zstandard

from backend.app.etl.grid_adapter import casts, records
from backend.app.etl.loader import SAMPLE, load
from backend.app.etl.normalize import offsets, xy


def test_reimport(tmp_path):
    path = tmp_path / "demo.db"
    scenarios = json.loads(SAMPLE.read_text())
    assert load(scenarios, path) > 0
    assert load(scenarios, path) == 0
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert db.execute("""SELECT t_round_ms, u, v, zone FROM event_projection
            WHERE kind='utility' ORDER BY t_round_ms""").fetchall() == [
            (5000, .1, .6, "A"), (10000, .1, .6, "A"), (20000, None, None, None)]
        assert db.execute("SELECT count(*) FROM event_projection WHERE t_plant_ms=15000").fetchone() == (2,)
        assert db.execute("SELECT t_round_ms FROM weapon_events").fetchone() == (-1000,)


def test_conflict_rolls_back(tmp_path):
    path = tmp_path / "demo.db"
    scenarios = json.loads(SAMPLE.read_text())
    events = scenarios[0]["events"]
    events.append(dict(events[2], x=50))
    with pytest.raises(sqlite3.IntegrityError):
        load(scenarios, path)
    with closing(sqlite3.connect(path)) as db:
        assert not db.execute("SELECT * FROM matches").fetchall()


def test_time():
    assert offsets("2026-01-01T07:00:20+07:00", "2026-01-01T00:00:00Z") == (20000, None)
    assert offsets(39, 0, 40) == (39, None)
    assert offsets(40, 0, 40) == (40, 0)
    with pytest.raises(ValueError):
        xy({"x": float("nan")})


def test_compressed_feed(tmp_path):
    path = tmp_path / "events.jsonl.zst"
    events = [{"occurredAt": t, "events": [{"id": str(t), "type": kind}]}
              for t, kind in [(1, "game-started-round"), (10, "round-ended-freezetime"),
                              (30, "player-used-ability"), (50, "player-used-ability")]]
    with zstandard.open(path, "wt", encoding="utf-8") as stream:
        for event in events + [events[-1]]:
            print(json.dumps(event), file=stream)
    extra = {"in_grid": True, "grid_event_id": "30", "quality": "ok",
             "interpolated": {"position": {"x": 13, "y": 42}}}
    first, second = casts(records(path), [extra])
    assert first["cast_origin"] == (13, 42)
    assert first["t_round_ms"] == 20
    assert second["cast_origin"] == (None, None)
    assert first["source"] == "grid"
    with pytest.raises(ValueError):
        list(casts([{"events": [{"type": "series-!started-game"}]}]))

def test_preview(tmp_path):
    from xml.etree import ElementTree
    from backend.scripts.preview_maps import render

    path = tmp_path / "demo.db"
    load(json.loads(SAMPLE.read_text()), path)
    svg = render(path)
    ElementTree.fromstring(svg)
    assert "Unmapped events 1" in svg
    assert "Unmapped events 0" in svg

def test_staging(tmp_path):
    from backend.scripts.stage_casts import stage
    path = tmp_path / "local.db"
    item = dict(source="synthetic", source_id="a", round_index=1, player_id="p",
                ability="Recon", quality=None, t_round_ms=22, cast_origin=(None, None))
    assert stage(path, "s", [item], source="synthetic") == 1
    assert stage(path, "s", [item], source="synthetic") == 0
    with pytest.raises(ValueError):
        stage(path, "s", [dict(item, source_id="b"), dict(item, t_round_ms=50)], source="synthetic")
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT count(*) FROM staged_casts").fetchone() == (1,)
    with pytest.raises(ValueError):
        stage(path, "s", [item], source="grid")
