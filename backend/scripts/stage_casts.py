"""Stage cast candidates separately until round and map identities are verified."""
import argparse
from contextlib import closing
from pathlib import Path

from backend.app.etl.grid_adapter import casts, records
from backend.scripts.init_db import ROOT, connect


def stage(path, series, candidates, *, source):
    if source not in ("grid", "synthetic") or not series.strip():
        raise ValueError("Invalid source or series")
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("""CREATE TABLE IF NOT EXISTS staged_casts(
            source TEXT NOT NULL, series TEXT NOT NULL, event_id TEXT NOT NULL,
            round_index INTEGER, player_id TEXT, ability TEXT, quality TEXT,
            t_round_ms INTEGER, cast_x REAL, cast_y REAL,
            PRIMARY KEY(source,series,event_id))""")
        for item in candidates:
            if item["source"] != source or not item["source_id"]:
                raise ValueError("Invalid provenance or identity")
            key = (source, series, str(item["source_id"]))
            player = item["player_id"]
            values = (item["round_index"], str(player) if player is not None else None,
                      item["ability"], item["quality"], item["t_round_ms"], *item["cast_origin"])
            old = db.execute("""SELECT round_index,player_id,ability,quality,t_round_ms,cast_x,cast_y
                FROM staged_casts WHERE source=? AND series=? AND event_id=?""", key).fetchone()
            if old is None:
                db.execute("INSERT INTO staged_casts VALUES (?,?,?,?,?,?,?,?,?,?)", key + values)
            elif old != values:
                raise ValueError("Conflicting cast")
        return db.total_changes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series")
    parser.add_argument("feed", type=Path)
    parser.add_argument("--supplement", type=Path)
    args = parser.parse_args()
    extra = records(args.supplement) if args.supplement else ()
    output = ROOT.parent.parent / "StratLens-private" / "grid.sqlite3"
    print("New staged casts:", stage(output, args.series, casts(records(args.feed), extra), source="grid"))
