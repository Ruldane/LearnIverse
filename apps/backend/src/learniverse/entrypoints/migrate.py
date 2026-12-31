"""One-shot task: bring the database to the latest schema, then stop."""

import os

from learniverse.adapters.postgres.connection import database_url, one_shot_engine
from learniverse.adapters.postgres.migrations import latest_revision, upgrade

if __name__ == "__main__":
    upgrade(one_shot_engine(database_url(os.environ)))
    print(f"database at revision {latest_revision()}")
