# StratLens

A planned historical VALORANT scouting workspace for coaches. Explore recurring utility usage and weapon tendencies, inspect the evidence, then send a finding to a tactical board and export a plan.

## Day 1 status

The foundation includes a FastAPI health check and an in-memory SQLite connectivity test. Analytics, the React interface and GRID integration are planned. No match data is distributed.

## Windows quick start

Install uv and run these commands in PowerShell from the repository root.

~~~powershell
uv sync --locked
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

Open data/demo.sqlite3 in DataGrip using the SQLite driver. Re-running the seed preserves identical records and rolls back conflicting inserts. The health route still tests an independent in-memory connection.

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
