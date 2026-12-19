import sqlite3
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT.parent / "data" / "demo.sqlite3"


def connect(path=DEMO):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def initialize(path=DEMO):
    with closing(connect(path)) as db:
        db.executescript((ROOT / "db/schema.sql").read_text(encoding="utf8"))


if __name__ == "__main__":
    initialize()
    print("Initialized", DEMO)
