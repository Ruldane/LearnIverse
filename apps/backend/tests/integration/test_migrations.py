"""Migrations on a real base: from nothing, twice, at the same time, and when one of them fails."""

import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import ProgrammingError

from learniverse.adapters.postgres.migrations import MIGRATIONS, latest_revision, upgrade
from tests.integration.conftest import connect

READ_REVISION = text("SELECT version_num FROM ops.alembic_version")

BROKEN = """
from alembic import op

revision = "0999"
down_revision = "{previous}"


def upgrade() -> None:
    op.execute("CREATE TABLE ops.half_done (id int)")
    op.execute("SELECT 1 / 0")
"""


def with_extra_revision(folder: Path, body: str) -> Path:
    copy = folder / "migrations"
    shutil.copytree(MIGRATIONS, copy)
    source = body.replace("{previous}", latest_revision())
    (copy / "versions" / "r0999_extra.py").write_text(source, encoding="utf-8")
    return copy


def test_an_empty_base_reaches_the_latest_revision_and_the_api_can_read_it(database: str) -> None:
    upgrade(connect("learniverse_owner", database))

    with connect("learniverse_app", database).connect() as connection:
        assert connection.execute(READ_REVISION).scalar_one() == latest_revision()


def test_each_revision_applies_on_top_of_the_previous_release(database: str) -> None:
    engine = connect("learniverse_owner", database)
    for number in range(1, int(latest_revision()) + 1):
        upgrade(engine, target=f"{number:04}")
        with engine.connect() as connection:
            assert connection.execute(READ_REVISION).scalar_one() == f"{number:04}"


def test_the_api_cannot_pretend_that_a_migration_ran(database: str) -> None:
    upgrade(connect("learniverse_owner", database))

    with (
        connect("learniverse_app", database).connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text("UPDATE ops.alembic_version SET version_num = '9999'"))


def test_tasks_started_together_and_again_later_do_not_collide(database: str) -> None:
    engine = connect("learniverse_owner", database)
    with ThreadPoolExecutor(4) as pool:
        for outcome in [pool.submit(upgrade, engine) for _ in range(4)]:
            outcome.result(timeout=30)
    upgrade(engine)

    with engine.connect() as connection:
        assert connection.execute(READ_REVISION).scalars().all() == [latest_revision()]


def test_a_failed_migration_leaves_nothing_behind(database: str, tmp_path: Path) -> None:
    engine = connect("learniverse_owner", database)
    upgrade(engine)

    with pytest.raises(Exception, match="division by zero"):
        upgrade(engine, with_extra_revision(tmp_path, BROKEN))

    assert not inspect(engine).has_table("half_done", schema="ops")
    with engine.connect() as connection:
        assert connection.execute(READ_REVISION).scalar_one() == latest_revision()


@pytest.mark.parametrize("access", ["SELECT * FROM ops.forgotten", "SELECT ops.forgotten_too()"])
def test_the_api_gets_no_access_that_a_migration_did_not_grant(database: str, access: str) -> None:
    owner = connect("learniverse_owner", database)
    upgrade(owner)
    with owner.begin() as connection:
        connection.execute(text("CREATE TABLE ops.forgotten (id int)"))
        connection.execute(text("CREATE FUNCTION ops.forgotten_too() RETURNS int LANGUAGE sql RETURN 1"))

    with (
        connect("learniverse_app", database).connect() as connection,
        pytest.raises(ProgrammingError, match="permission denied"),
    ):
        connection.execute(text(access))
