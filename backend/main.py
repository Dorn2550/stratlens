from typing import Annotated

from fastapi import FastAPI, Query

from backend.app.services.utility import utility
from backend.app.services.weapons import weapons
from backend.app.database import Dataset, database
from backend.app.schemas.filters import Metadata, Overview, ScoutFilters
from backend.app.scouting import metadata, overview

app = FastAPI(title="StratLens", description="Historical scouting API using synthetic data only.")


@app.get("/api/v1/health")
def health(dataset: Dataset = "demo-v1"):
    with database(dataset) as db:
        row = db.execute("""SELECT sqlite_version(), COUNT(*) FROM datasets
                            WHERE id=? AND source='synthetic'""", (dataset,)).fetchone()
        return dict(status="ok", sqlite_version=row[0], dataset=dataset, seeded=bool(row[1]))


@app.get("/api/v1/meta", response_model=Metadata)
def get_meta(dataset: Dataset = "demo-v1"):
    """List available filter values for a single synthetic dataset."""
    with database(dataset) as db:
        return metadata(db, dataset)


@app.get("/api/v1/overview", response_model=Overview)
def get_overview(filters: Annotated[ScoutFilters, Query()]):
    """Count distinct rounds per team. Only rounds with known winners enter win rates."""
    with database(filters.dataset) as db:
        return overview(db, filters)

@app.get("/api/v1/utility")
def get_utility(filters: Annotated[ScoutFilters, Query()]):
    """Return synthetic cast origins grouped by map, agent and ability."""
    with database(filters.dataset) as db:
        return utility(db, filters)


@app.get("/api/v1/weapons")
def get_weapons(filters: Annotated[ScoutFilters, Query()]):
    """Compare synthetic weapon observations and trace pickups to possible drops."""
    with database(filters.dataset) as db:
        return weapons(db, filters)
