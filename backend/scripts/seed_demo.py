"""Deterministic synthetic fixture. No professional match data."""
from contextlib import closing
from sqlite3 import IntegrityError

from backend.scripts.init_db import DEMO, connect, initialize


def fixture():
    yield "datasets", ("demo-v1", "synthetic")
    yield "matches", ("demo:m", "demo-v1", "fiction-1", None)
    yield "games", ("demo:g", "demo:m", 1, "Ascent")
    yield "game_players", ("demo:g", "p1", "Amber", "Killjoy")
    yield "game_players", ("demo:g", "p2", "Teal", "Sova")
    yield "game_players", ("demo:g", "p3", "Amber", "Jett")
    for n in (1, 2):
        r = f"demo:r{n}"
        yield "rounds", (r, "demo:g", n, 70000, "Amber" if n == 1 else "Teal")
        for player, side, x in [("p1", "defense", 10), ("p2", "attack", 80)]:
            yield "round_players", (r, player, "demo:g", side)
            yield "buy_states", (r, player, 6000, None)
            yield "player_positions", (r, player, 5000, x, 40, None)
        yield "round_players", (r, "p3", "demo:g", "defense")
        yield "weapon_events", (r, "w1", "p1", -1000, "Operator", "purchase")
        yield "weapon_events", (r, "w2", "p1", 0, "Operator", "equip")
        yield "player_positions", (r, "p1", 0, 50, 90, None)
        yield "weapon_events", (r, "w3", "p1", 19999, "Operator", "drop")
        yield "weapon_events", (r, "w4", "p3", 20000, "Operator", "pickup")
        yield "weapon_events", (r, "w5", "p3", 40000, "Operator", "equip")
        if n == 1:
            yield "weapon_events", (r, "w8", "p3", 44000, "Operator", "drop")
            yield "weapon_events", (r, "w9", "p1", 45000, "Operator", "pickup")
            for event in ("w1", "w2", "w3", "w4", "w5", "w8", "w9"):
                yield "weapon_instances", (r, event, "op-1")
            yield "player_positions", (r, "p3", 20000, 50, 40, None)
            yield "weapon_events", (r, "w6", "p3", -500, "Odin", "purchase")
            yield "weapon_events", (r, "w7", "p1", 22000, "Odin", "pickup")
        yield "spike_events", (r, "s1", 30000, "plant", "A", 25, 30)
        if n == 1:
            for i in (1, 2):
                yield "utility_events", (r, f"u{i}", "p1", i*5000, "Alarmbot", 10, 40)
            yield "kill_events", (r, "k1", 50000, "p1", "p2", "Operator")
            yield "spike_events", (r, "s2", 70000, "defuse", "A", 25, 30)
        else:
            yield "utility_events", (r, "u1", "p2", 5000, "Recon Bolt", None, 40)
            yield "kill_events", (r, "k1", 70000, "p2", "p1", "Vandal")


def seed(path=DEMO):
    initialize(path)
    with closing(connect(path)) as db, db:
        for table, row in fixture():
            # Identifiers come exclusively from the internal fixture.
            marks = ",".join("?" for _ in row)
            try:
                db.execute(f"INSERT INTO {table} VALUES ({marks})", row)
            except IntegrityError:
                same = " AND ".join(f'"{c[1]}" IS ?' for c in db.execute(
                    f"PRAGMA table_info({table})"
                ))
                if not db.execute(f"SELECT 1 FROM {table} WHERE {same}", row).fetchone():
                    raise


if __name__ == "__main__":
    seed()
    print("Synthetic demo ready", DEMO)
