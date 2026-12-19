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
