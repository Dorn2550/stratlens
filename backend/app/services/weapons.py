"""Round-based scouting from discrete synthetic weapon observations."""
from collections import defaultdict
from itertools import groupby

from backend.app.etl.coordinates import MAPS, project, zone_at
from backend.app.scouting import scope
from backend.app.services.utility import frequency, transform

WEAPONS = ("Operator", "Odin")
HELD = ("equip", "pickup")
WINDOWS = ((0, 20000), (20000, 40000))


def position(event):
    zone = None
    name = event["map"]
    if event["side"] == "defense" and name in MAPS:
        point = project(transform(name), event["x"], event["y"])
        zone = zone_at(MAPS[name]["zones"], point)
    label = {"Mid": "aggressive forward", "DefenseSpawn": "passive position"}
    return dict(zone=zone, label=label.get(zone, "unknown"))


def trace_pickups(events):
    """Process a single round and model before filtering out other participants."""
    pending = []
    for time, batch in groupby(events, key=lambda e: e["t_round_ms"]):
        changes = [e for e in batch if e["kind"] in ("drop", "pickup")]
        for event in changes:
            if event["kind"] != "pickup":
                continue
            identity = event["instance_id"]
            candidates = [d for d in pending if not identity or not d["instance_id"]
                          or d["instance_id"] == identity]
            exact = [d for d in candidates if identity and d["instance_id"] == identity]
            possible = exact or candidates
            link = dict(status="unknown", drop=None)
            if len(possible) == 1 and len(changes) == 1:
                drop = possible[0]
                gap = time - drop["t_round_ms"]
                if drop["player_id"] != event["player_id"] and (exact or gap <= 2000):
                    link = dict(status="confirmed" if exact else "inferred", drop=drop)
            event["handoff"] = link
            # Never reuse a drop after a potentially matching pickup.
            pending = [d for d in pending if d not in possible]
        if len(changes) == 1 and changes[0]["kind"] == "drop":
            pending.append(changes[0])


def summarize(events, eligible, matches):
    def rate(rows):
        return frequency({e["round_id"] for e in rows}, eligible, matches)

    held = [e for e in events if e["kind"] in HELD]
    windows = []
    for start, end in WINDOWS:
        samples = [e for e in held if start <= e["t_round_ms"] < end]
        positions = {label: rate(e for e in samples if e["position"]["label"] == label)
                     for label in ("aggressive forward", "passive position", "unknown")}
        windows.append(dict(start_ms=start, end_ms=end, holder_frequency=rate(samples),
                            positions=positions))
    return dict(purchase_frequency=rate(e for e in events if e["kind"] == "purchase"),
                holder_frequency=rate(held), windows=windows, events=events)


def weapons(db, filters):
    sql, params = scope(filters.model_copy(update={"weapon": None}))
    cohorts = defaultdict(dict)
    selected = {}
    for row in db.execute("SELECT r.id, m.id series, p.team, p.player_id " + sql, params):
        key = row["team"], row["player_id"]
        cohorts[key][row["id"]] = row["series"]
        selected[row["id"], row["player_id"]] = key

    models = [w for w in WEAPONS if filters.weapon in (None, w)]
    observations = defaultdict(list)
    if selected and models:
        rows = db.execute("""
            WITH eligible AS (SELECT DISTINCT r.id """ + sql + """)
            SELECT w.*, i.instance_id, rp.side, g.map, m.id match_id, pos.x, pos.y
            FROM eligible a JOIN weapon_events w ON w.round_id=a.id
            JOIN round_players rp USING(round_id,player_id)
            JOIN games g ON g.id=rp.game_id JOIN matches m ON m.id=g.match_id
            LEFT JOIN weapon_instances i USING(round_id,source_id)
            LEFT JOIN player_positions pos USING(round_id,player_id,t_round_ms)
            WHERE w.weapon IN ('Operator','Odin') AND (? IS NULL OR w.weapon=?)
            ORDER BY w.round_id,w.weapon,w.t_round_ms,w.source_id
        """, [*params, filters.weapon, filters.weapon])
        for _, group in groupby(rows, key=lambda r: (r["round_id"], r["weapon"])):
            events = [dict(row) for row in group]
            trace_pickups(events)
            for event in events:
                key = selected.get((event["round_id"], event["player_id"]))
                if key:
                    if event["kind"] in HELD:
                        event["position"] = position(event)
                    observations[key, event["weapon"]].append(event)

    items = []
    for key, rounds in sorted(cohorts.items()):
        for model in models:
            summary = summarize(observations[key, model], rounds, set(rounds.values()))
            items.append(dict(team=key[0], player=key[1], weapon=model,
                              eligible_rounds=sorted(rounds), **summary))
    return dict(dataset=filters.dataset, source="synthetic", filters=filters, items=items)
