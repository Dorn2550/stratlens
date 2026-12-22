# StratLens

A planned historical VALORANT scouting workspace for coaches. Explore recurring utility usage and weapon tendencies, inspect the evidence, then send a finding to a tactical board and export a plan.

## Day 6 status

FastAPI serves read-only synthetic metadata, team summaries, utility placements and weapon observations. The React interface and official match integration remain pending.

## Windows quick start

Install uv and run these commands in PowerShell from the repository root.

~~~powershell
uv sync --locked
uv run python -m backend.scripts.seed_demo
uv run python -m backend.app.etl.loader
uv run pytest -q
uv run uvicorn backend.main:app --reload
~~~

Open http://127.0.0.1:8000/docs and try GET /api/v1/health.
In PyCharm, select .venv/Scripts/python.exe as the project interpreter.

## Project notes

- [Architecture decisions](docs/DECISIONS.md)
- [Tasks](TASKS.md)
- [AI workflow log](WORKFLOW_LOG.md)

MIT covers original project code. Third-party data and assets retain their own terms.

## Synthetic database

Run from the project root after setup.

~~~powershell
uv run python -m backend.scripts.init_db
uv run python -m backend.scripts.seed_demo
uv run pytest -q
~~~

Open data/demo.sqlite3 in DataGrip using the SQLite driver. Re-running the seed preserves identical records and rolls back conflicting inserts. The health route checks the selected database file.

See the [data dictionary](docs/DATA_DICTIONARY.md) and [coverage report](docs/DATA_COVERAGE.md).

## Day 3 | Opening scenarios

Run from the repository root with Python 3.12 and uv.

~~~powershell
uv sync --locked
uv run python -m backend.app.etl.loader
uv run python -m backend.scripts.preview_maps
uv run pytest -q
~~~

Open data/calibration.svg locally. The loader reads data/demo/openings.json and writes data/openings.sqlite3 separately from the Day 2 database. Use a fresh database for revised fixtures. A matching row is skipped and a conflicting key aborts the entire load. Source coordinates stay in the event tables. The event_projection table stores normalized UV, zone, action-relative milliseconds and plant-relative milliseconds (NULL before plant). Join using round, event kind and source ID.

Both maps use fictional polygons and coordinates. Each affine fit uses four XYUV anchors and two independent check points. RMSE measures Euclidean error in normalized map units. The synthetic threshold is 0.02. Missing or invalid projections remain unmapped. Validate against licensed map landmarks before applying any transform to actual games.

### Optional GRID inspection

For authorized local use only, see [coverage and license notes](docs/DATA_COVERAGE.md) and the [starter format](https://github.com/cloud9esports/stl-hackathon-2026-grid-starter).

~~~powershell
uv run python -m backend.scripts.inspect_grid PATH_TO_SERIES.jsonl.zst --supplement PATH_TO_MATCHING_SUPPLEMENT.jsonl.zst
~~~

The inspector streams one series and indexes one supplement by GRID event ID. It uses freeze end as a provisional action marker and only accepts quality ok interpolated cast positions. It reports counts without persisting real data. A missing supplement leaves unknown coordinates. Reversals stop inspection. Full state replay, official ingestion, real map calibration and comparisons against actual matches remain pending.

### Local map checks and staging

Run uv run python -m backend.scripts.check_maps for a local data/map-check.html preview. The script uses https://valorant-api.com/v1/maps and native displayIcon orientation. U uses world Y and V uses world X. Check site and spawn references against approximate regions on 320px previews. This is a coarse orientation check, independent of match data. Keep cached assets local.

backend/scripts/stage_casts.py stores authorized cast candidates separately in SQLite outside this repository. The staging table preserves event identity and source coordinates. It does not populate canonical matches or establish GRID coordinate alignment. Only synthetic rows have been tested.

## Scouting API v1

The server accepts demo-v1 (default) or opening-v1 via the dataset parameter. Each database is opened read-only. Missing databases return 503. A valid empty schema returns empty lists and zero counts. Only records marked synthetic in the chosen dataset are visible.

- GET /api/v1/health reports SQLite version and whether the synthetic dataset is registered.
- GET /api/v1/meta lists available filter options. Use agents as choices for comp.
- GET /api/v1/overview?team=Amber&opponent=Teal&map=Ascent&side=defense returns two rounds and one win in demo-v1.
- GET /api/v1/overview?dataset=opening-v1&map=Haven returns null win rates because the fixture has no recorded winners.

Filters are exact and cumulative. Team is the subject and opponent is the opposing roster. Use player, agent, patch, weapon and ability for further restrictions. Repeat comp for agents that must all be on the subject roster. Weapon means any recorded weapon event, including a drop. Weapon and ability conditions must be satisfied by the same player in the round. Side accepts attack or defense. Invalid overview parameters return 422.

Totals count distinct rounds and matches across teams. Per-team win rates use only rounds with a known winner. Evidence counts matches contributing to that denominator. Fewer than ten eligible rounds trigger a sample warning. A null rate means no eligible outcome.

## Utility placement

GET /api/v1/utility accepts the shared overview filters. Results group by map, agent and ability, with Sentinel placeables first. Frequency divides distinct rounds containing the cast by distinct filtered rounds fielding the agent on that map. The ability selector chooses the measured event and preserves rounds with zero casts. Each cell uses the same denominator as its group. A cast with an incomplete origin contributes to overall frequency and unmapped_casts.

The 10 by 10 synthetic grid uses zero-based columns from left to right and rows from top to bottom. The Cast Origin layer includes event counts and round evidence. The Inferred Landing Zone layer reports insufficient_evidence until supported placement observations become available.

## Weapon observations

Run both quick-start data commands again on older installations to add the weapon_instances table and refresh synthetic fixtures.

`GET /api/v1/weapons?team=Amber&weapon=Operator` accepts the shared filters. Omit weapon for both Operator and Odin. Other models yield an empty list. Each item covers one team, player and model. The weapon selector preserves eligible player rounds with zero observations. Purchase frequency counts distinct rounds with a purchase, including pre-round buys. Holder frequency counts distinct rounds with an equip or pickup. Each rate includes the denominator, contributing match count and small-sample warning. Use eligible_rounds and events to audit the counts by round and source ID.

Windows cover [0, 20000) and [20000, 40000) milliseconds from action start. They measure observations within each interval. Possession between events remains unverified. Position rates use the same eligible rounds and may overlap. Only a synchronous defense sample in synthetic Mid or DefenseSpawn yields aggressive forward or passive position respectively. Other cases stay unknown. These illustrative zones cannot establish a pixel angle.

Each pickup includes a handoff assessment using drops in the same round and model, including players outside the receiver filter. Confirmation requires a unique earlier drop from another player with the same instance ID. A unique compatible drop within two seconds with missing identity supports inference. Unresolved pickups remain unknown. A transfer alone cannot establish intent.

In demo:r1, p3 picks up Operator at 20.000 seconds (w4) after p1 drops op-1 (w3). In demo:r2 the same timing lacks instance IDs. For Odin, p3 buys once and p1 picks up once with no recorded drop.
