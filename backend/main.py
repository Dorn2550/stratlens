import sqlite3
from contextlib import closing

from fastapi import FastAPI

app = FastAPI(title="StratLens")


@app.get("/api/v1/health")
def health() -> dict[str, str]:
    with closing(sqlite3.connect(":memory:")) as db:
        version = db.execute("SELECT sqlite_version()").fetchone()[0]
    return {"status": "ok", "sqlite_version": version}
