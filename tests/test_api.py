import json
import sqlite3
from contextlib import closing

import pytest
from fastapi.testclient import TestClient

from backend.app.database import DATABASES, database
from backend.app.etl.loader import SAMPLE, load
from backend.main import app
from backend.scripts.init_db import connect, initialize
from backend.scripts.seed_demo import seed


@pytest.fixture
def api(tmp_path, monkeypatch):
    for name in DATABASES:
        monkeypatch.setitem(DATABASES, name, tmp_path / (name + ".db"))
    seed(DATABASES["demo-v1"])
    with TestClient(app) as client:
        yield client


def test_docs(api):
    assert "SwaggerUIBundle" in api.get("/docs").text
    paths = api.get("/openapi.json").json()["paths"]
    assert set(paths) == {"/api/v1/" + route for route in ("health", "meta", "overview", "utility")}
    assert "comp" in {p["name"] for p in paths["/api/v1/overview"]["get"]["parameters"]}


def test_empty_and_unavailable(api):
    assert api.get("/api/v1/health?dataset=opening-v1").status_code == 503
    assert not DATABASES["opening-v1"].exists()
    initialize(DATABASES["opening-v1"])
    assert api.get("/api/v1/health?dataset=opening-v1").json()["seeded"] is False
    assert api.get("/api/v1/meta?dataset=opening-v1").json()["teams"] == []
    data = api.get("/api/v1/overview?dataset=opening-v1").json()
    assert data["teams"] == [] and data["rounds"] == data["matches"] == 0


def test_unknown_winners(api):
    load(json.loads(SAMPLE.read_text()), DATABASES["opening-v1"])
    data = api.get("/api/v1/overview?dataset=opening-v1&map=Haven").json()
    assert data["rounds"] == 1
    for team in data["teams"]:
        assert team["win_rate"]["value"] is None
        assert team["win_rate"]["evidence"]["denominator"] == 0


def test_metadata_and_counts(api):
    meta = api.get("/api/v1/meta").json()
    assert meta["abilities"] == ["Alarmbot", "Recon Bolt"]
    assert meta["teams"] == ["Amber", "Teal"]
    assert meta["patches"] == []
    data = api.get("/api/v1/overview").json()
    assert data["source"] == "synthetic"
    assert (data["rounds"], data["matches"]) == (2, 1)
    assert data["teams"][0]["win_rate"] == {
        "value": 0.5, "evidence": {"numerator": 1, "denominator": 2, "matches": 1,
                                   "sample_warning": True, "unit": "rounds"}}


def test_combined_filters(api):
    query = "team=Amber&opponent=Teal&map=Ascent&side=defense&player=p1&agent=Killjoy"
    query += "&comp=Killjoy&weapon=Operator&ability=Alarmbot"
    result = api.get("/api/v1/overview?" + query).json()
    assert result["rounds"] == 1
    assert result["teams"][0]["win_rate"]["value"] == 1
    assert api.get("/api/v1/overview?" + query + "&comp=Sova").json()["rounds"] == 0


@pytest.mark.parametrize("query", ["side=wrong", "dataset=grid", "extra=bad", "map=%20"])
def test_invalid_filters(api, query):
    assert api.get("/api/v1/overview?" + query).status_code == 422


@pytest.mark.parametrize("query", ["patch=unknown", "team=Amber&opponent=Amber",
                                    "weapon=Operator&ability=Recon%20Bolt", "team=' OR 1=1 --"])
def test_no_match(api, query):
    assert api.get("/api/v1/overview?" + query).json()["rounds"] == 0


def test_isolation(api):
    with closing(connect(DATABASES["demo-v1"])) as db, db:
        db.execute("UPDATE datasets SET source='grid'")
    assert api.get("/api/v1/meta").json()["players"] == []
    assert api.get("/api/v1/overview").json()["teams"] == []
    with database("demo-v1") as db, pytest.raises(sqlite3.OperationalError):
        db.execute("DELETE FROM rounds")

def test_utility_sql_parity(api):
    data = api.get("/api/v1/utility?team=Amber&ability=Alarmbot").json()
    item, = data["cast_origins"]["items"]
    with closing(connect(DATABASES["demo-v1"])) as db:
        casts, rounds = db.execute("SELECT COUNT(*),COUNT(DISTINCT round_id) FROM utility_events WHERE ability='Alarmbot'").fetchone()
        eligible, = db.execute("SELECT COUNT(*) FROM rounds").fetchone()
    assert item["casts"] == casts == 2
    assert item["frequency"]["value"] == rounds / eligible == .5
    assert item["cells"][0]["casts"] == 2
    assert item["frequency"]["evidence"]["matches"] == 1
    assert not data["inferred_zones"]["items"]


def test_utility_missing_and_empty(api):
    items = api.get("/api/v1/utility").json()["cast_origins"]["items"]
    assert [i["category"] for i in items] == ["placeable", "recon"]
    assert items[1]["unmapped_casts"] == 1
    assert not items[1]["cells"]
    assert not api.get("/api/v1/utility?side=attack&team=Amber").json()["cast_origins"]["items"]
    assert api.get("/api/v1/utility?dataset=grid").status_code == 422
