"""Run python database.py to create the SQLite file and load the demo records."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@contextmanager
def connect(*, create=False):
    path = Path(os.environ.get("DATABASE_PATH", "data/transfers.sqlite3")).resolve()
    if create:
        path.parent.mkdir(parents=True, exist_ok=True)
    mode = "rwc" if create else "rw"
    db = sqlite3.connect(f"{path.as_uri()}?mode={mode}", uri=True)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db
    finally:
        db.close()


def initialize():
    with connect(create=True) as db:
        # The write lock keeps two initializers from seeding the same file.
        db.execute("BEGIN IMMEDIATE")
        if db.execute("PRAGMA user_version").fetchone()[0] == 1:
            return
        for filename in ("schema.sql", "seed.sql"):
            # These two SQL files contain simple statements, with no embedded semicolons.
            for statement in (ROOT / filename).read_text().split(";"):
                if statement.strip():
                    db.execute(statement)
        db.execute("PRAGMA user_version = 1")


if __name__ == "__main__":
    initialize()
