"""Apply the files of apps/backend/migrations, as the role that owns the structure."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, text

MIGRATIONS = Path(__file__).parents[4] / "migrations"

# Any constant, as long as nothing else in this database uses the same one.
MIGRATION_LOCK = 7_204_001


def latest_revision() -> str:
    head = ScriptDirectory(str(MIGRATIONS)).get_current_head()
    if head is None:
        raise RuntimeError(f"No migration found in {MIGRATIONS}")
    return head


def upgrade(engine: Engine, migrations: Path = MIGRATIONS, target: str = "head") -> None:
    """Everything happens in one transaction: all pending migrations are applied, or none."""
    config = Config()
    config.set_main_option("script_location", str(migrations))
    with engine.begin() as connection:
        # A second task waits here, then finds nothing left to do.
        connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": MIGRATION_LOCK})
        # From here, give up rather than block the running application behind a waiting lock.
        connection.execute(text("SET LOCAL lock_timeout = '10s'"))
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS ops"))
        config.attributes["connection"] = connection
        command.upgrade(config, target)
