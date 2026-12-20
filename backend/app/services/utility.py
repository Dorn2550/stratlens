"""Cast frequency and synthetic minimap bins."""
from collections import defaultdict
from functools import lru_cache

from backend.app.etl.coordinates import AGENTS, MAPS, calibration, project
from backend.app.schemas.filters import Evidence, Rate
from backend.app.scouting import scope

PRIORITY = ("placeable", "recon", "smoke", "stall", "flash", "other")
GRID_SIZE = 10


@lru_cache
def transform(map_name):
    return calibration(MAPS[map_name])[0]


def frequency(rounds, eligible, matches):
    n = len(eligible)
    return Rate(value=len(rounds) / n if n else None, evidence=Evidence(
        numerator=len(rounds), denominator=n, matches=len(matches), sample_warning=n < 10))


def utility(db, filters):
    sql, params = scope(filters.model_copy(update={"ability": None}))
    rows = db.execute("""
        WITH eligible AS (SELECT r.id rid,m.id series,g.map,p.player_id,p.agent
        """ + sql + """)
        SELECT e.*, u.source_id,u.ability,u.cast_x,u.cast_y FROM eligible e
        LEFT JOIN utility_events u ON u.round_id=e.rid AND u.player_id=e.player_id
            AND (? IS NULL OR u.ability=?)
    """, [*params, filters.ability, filters.ability])
    cohorts = defaultdict(set)
    matches = defaultdict(set)
    events = defaultdict(list)
    for row in rows:
        key = row["map"], row["agent"]
        cohorts[key].add(row["rid"])
        matches[key].add(row["series"])
        if row["source_id"] is not None:
            events[key, row["ability"]].append(row)
    items = []
    for key, eligible in cohorts.items():
        map_name, agent = key
        catalog = AGENTS.get(agent, {})
        abilities = set(catalog) | {ability for group, ability in events if group == key}
        for ability in sorted(abilities):
            if filters.ability and ability != filters.ability:
                continue
            casts = events[key, ability]
            bins = defaultdict(list)
            for cast in casts:
                point = (project(transform(map_name), cast["cast_x"], cast["cast_y"])
                         if map_name in MAPS else None)
                if point is not None:
                    cell = tuple(min(GRID_SIZE - 1, int(v * GRID_SIZE)) for v in point)
                    bins[cell].append(cast["rid"])
            cells = [dict(column=x, row=y, casts=len(ids),
                          frequency=frequency(set(ids), eligible, matches[key]))
                     for (x, y), ids in sorted(bins.items())]
            items.append(dict(map=map_name, agent=agent, ability=ability,
                              category=catalog.get(ability, "other"), casts=len(casts),
                              unmapped_casts=len(casts)-sum(map(len, bins.values())),
                              frequency=frequency({c["rid"] for c in casts}, eligible, matches[key]),
                              cells=cells))
    items.sort(key=lambda i: (PRIORITY.index(i["category"]), i["map"], i["ability"]))
    return dict(dataset=filters.dataset, source="synthetic", filters=filters, grid_size=GRID_SIZE,
                cast_origins=dict(label="Cast Origin", observation_type="CAST_ORIGIN", items=items),
                inferred_zones=dict(label="Inferred Landing Zone", observation_type="INFERRED_ZONE",
                                    status="insufficient_evidence", items=[]))
