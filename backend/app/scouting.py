"""Aggregate by team and round before calculating any rate."""
from backend.app.schemas.filters import Evidence, Overview, Rate, ScoutFilters, TeamSummary

BASE = """
FROM datasets d
JOIN matches m ON m.dataset_id=d.id
JOIN games g ON g.match_id=m.id
JOIN rounds r ON r.game_id=g.id
JOIN round_players rp ON rp.round_id=r.id AND rp.game_id=g.id
JOIN game_players p ON p.game_id=g.id AND p.player_id=rp.player_id
WHERE d.source='synthetic' AND d.id=?
"""
COLUMNS = {"team": "p.team", "map": "g.map", "player": "p.player_id",
           "agent": "p.agent", "patch": "m.patch", "side": "rp.side"}


def scope(f: ScoutFilters):
    sql = BASE
    params = [f.dataset]
    for field, column in COLUMNS.items():
        value = getattr(f, field)
        if value is not None:
            sql += f" AND {column}=?"
            params.append(value)
    if f.opponent:
        sql += """ AND EXISTS (SELECT 1 FROM game_players o
                   WHERE o.game_id=g.id AND o.team<>p.team AND o.team=?)"""
        params.append(f.opponent)
    for agent in sorted(set(f.comp)):
        sql += """ AND EXISTS (SELECT 1 FROM game_players c
                   WHERE c.game_id=g.id AND c.team=p.team AND c.agent=?)"""
        params.append(agent)
    for value, table, column in [(f.weapon, "weapon_events", "weapon"),
                                 (f.ability, "utility_events", "ability")]:
        if value:
            sql += f""" AND EXISTS (SELECT 1 FROM {table} e WHERE e.round_id=r.id
                        AND e.player_id=p.player_id AND e.{column}=?)"""
            params.append(value)
    return sql, params


def metadata(db, dataset):
    result = {}
    for field, column in COLUMNS.items():
        result[field + ("es" if field == "patch" else "s")] = [
            row[0] for row in db.execute(
                f"SELECT DISTINCT {column} " + BASE + f" AND {column} IS NOT NULL ORDER BY 1",
                (dataset,))
        ]
    for key, table, column in [("weapons", "weapon_events", "weapon"),
                               ("abilities", "utility_events", "ability")]:
        result[key] = [row[0] for row in db.execute(
            f"SELECT DISTINCT e.{column} FROM {table} e WHERE EXISTS (SELECT 1 " + BASE +
            " AND r.id=e.round_id AND p.player_id=e.player_id) ORDER BY 1", (dataset,))]
    return dict(dataset=dataset, **result)


def overview(db, filters):
    sql, params = scope(filters)
    rows = db.execute("""
        WITH selected AS (SELECT DISTINCT m.id AS series, r.id AS rid, p.team, r.winner
        """ + sql + """)
        SELECT team, COUNT(*) AS rounds, COUNT(DISTINCT series) AS matches,
               COUNT(winner) AS known, COUNT(DISTINCT CASE WHEN winner IS NOT NULL
                   THEN series END) AS known_matches,
               SUM(CASE WHEN winner=team THEN 1 ELSE 0 END) AS wins,
               (SELECT COUNT(DISTINCT rid) FROM selected) AS total_rounds,
               (SELECT COUNT(DISTINCT series) FROM selected) AS total_matches
        FROM selected GROUP BY team ORDER BY team
    """, params).fetchall()
    teams = []
    for row in rows:
        n = row["known"]
        evidence = Evidence(numerator=row["wins"], denominator=n, matches=row["known_matches"],
                            sample_warning=n < 10)
        rate = Rate(value=row["wins"] / n if n else None, evidence=evidence)
        teams.append(TeamSummary(team=row["team"], rounds=row["rounds"],
                                 matches=row["matches"], win_rate=rate))
    return Overview(dataset=filters.dataset, filters=filters, teams=teams,
                    rounds=rows[0]["total_rounds"] if rows else 0,
                    matches=rows[0]["total_matches"] if rows else 0)
