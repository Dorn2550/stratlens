"""Load synthetic opening scenarios into a separate database."""
import json
from contextlib import closing

from backend.scripts.init_db import ROOT, connect, initialize
from .coordinates import AGENTS, CONFIG, MAPS, calibration, project, zone_at
from .normalize import millis, offsets, xy

SAMPLE = CONFIG.parent / "demo/openings.json"
OUTPUT = ROOT.parent / "data/openings.sqlite3"
PLAYERS = {"p1": ("Amber", "Killjoy", "defense"), "p2": ("Teal", "Sova", "attack")}
TABLES = ("datasets", "matches", "games", "rounds", "game_players", "round_players",
          "weapon_events", "player_positions", "utility_events", "spike_events", "event_projection")


def insert(db, table, row):
    if table not in TABLES:
        raise ValueError("Unknown destination")
    columns = [c[1] for c in db.execute(f"PRAGMA table_info({table})")]
    same = " AND ".join(f'"{name}" IS ?' for name in columns)
    if db.execute(f"SELECT 1 FROM {table} WHERE {same}", row).fetchone():
        return 0
    marks = ",".join("?" for _ in row)
    db.execute(f"INSERT INTO {table} VALUES ({marks})", row)
    return 1


def rows(scenarios):
    yield "datasets", ("opening-v1", "synthetic")
    yield "matches", ("op:m", "opening-v1", "fiction-2", None)
    for n, game in enumerate(scenarios, 1):
        gid, rid = f"op:g{n}", f"op:r{n}"
        spec = MAPS[game["map"]]
        if spec["status"] != "synthetic":
            raise ValueError("Expected synthetic calibration")
        matrix, _ = calibration(spec)
        start = game["action"]
        duration = millis(game["end"]) - millis(start)
        yield "games", (gid, "op:m", n, game["map"])
        yield "rounds", (rid, gid, 1, duration, None)
        for pid, (team, agent, side) in PLAYERS.items():
            yield "game_players", (gid, pid, team, agent)
            yield "round_players", (rid, pid, gid, side)
        plants = {e["id"] for e in game["events"] if e["kind"] == "plant"}
        if len(plants) > 1:
            raise ValueError("Multiple plants in one round")
        plant = next((e["at"] for e in game["events"] if e["kind"] == "plant"), None)
        for event in game["events"]:
            kind = event["kind"]
            t, post = offsets(event["at"], start, plant)
            if t > duration or (t < 0 and kind != "purchase"):
                raise ValueError("Outside action phase")
            pid = event.get("player")
            if kind == "purchase":
                yield "weapon_events", (rid, event["id"], pid, t, event["weapon"], kind)
                continue
            x, y = xy(event)
            if kind == "position":
                key = f"{pid}@{t}"
                yield "player_positions", (rid, pid, t, x, y, None)
            elif kind == "utility":
                key = event["id"]
                ability = event["ability"]
                if ability not in AGENTS[PLAYERS[pid][1]]:
                    raise ValueError("Unknown demo ability")
                yield "utility_events", (rid, key, pid, t, ability, x, y)
            elif kind in ("plant", "defuse"):
                if post is None:
                    raise ValueError("Defuse without prior plant")
                key = event["id"]
                yield "spike_events", (rid, key, t, kind, event["site"], x, y)
            else:
                raise ValueError("Unsupported event kind")
            point = project(matrix, x, y)
            yield "event_projection", (rid, kind, key, t, post, *(point or (None, None)),
                                       zone_at(spec["zones"], point))


def load(scenarios, path=OUTPUT):
    initialize(path)
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS event_projection(
            round_id TEXT NOT NULL REFERENCES rounds, kind TEXT NOT NULL, source_id TEXT NOT NULL,
            t_round_ms INTEGER NOT NULL, t_plant_ms INTEGER, u REAL, v REAL, zone TEXT,
            PRIMARY KEY(round_id,kind,source_id)
        )""")
        return sum(insert(db, table, row) for table, row in rows(scenarios))


def main():
    print("Synthetic rows inserted:", load(json.loads(SAMPLE.read_text())))
    for name, spec in MAPS.items():
        print(name, "synthetic validation RMSE:", format(calibration(spec)[1], ".8f"))


if __name__ == "__main__":
    main()
