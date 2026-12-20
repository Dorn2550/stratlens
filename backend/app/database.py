"""Request-scoped, read-only connections to known synthetic databases."""
import sqlite3
from contextlib import closing, contextmanager
from typing import Literal

from fastapi import HTTPException

from backend.scripts.init_db import DEMO

Dataset = Literal["demo-v1", "opening-v1"]
DATABASES = {"demo-v1": DEMO, "opening-v1": DEMO.with_name("openings.sqlite3")}


@contextmanager
def database(dataset: Dataset):
    uri = DATABASES[dataset].resolve().as_uri() + "?mode=ro"
    try:
        with closing(sqlite3.connect(uri, uri=True, timeout=2)) as db:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA query_only=ON")
            db.execute("BEGIN")
            yield db
    except sqlite3.OperationalError as exc:
        raise HTTPException(503, "Dataset unavailable. Check the local demo setup.") from exc
