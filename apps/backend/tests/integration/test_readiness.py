"""When the API may receive traffic, judged with its own role on a real database."""

import asyncio

import pytest
from sqlalchemy import text

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.migrations import upgrade
from learniverse.adapters.postgres.readiness import schema_is_ready
from tests.integration.conftest import connect, url


def is_ready(database: str, port: int = 5432) -> bool:
    async def ask() -> bool:
        engine = async_engine(url("learniverse_app", database).set(port=port))
        try:
            return await schema_is_ready(engine)
        finally:
            await engine.dispose()

    return asyncio.run(ask())


def test_not_ready_before_the_migrations_then_ready(database: str) -> None:
    assert not is_ready(database)
    upgrade(connect("learniverse_owner", database))
    assert is_ready(database)


@pytest.mark.parametrize(("revision", "expected"), [("0000", False), ("9999", True)])
def test_an_older_schema_is_refused_and_a_newer_one_accepted(
    database: str, revision: str, expected: bool
) -> None:
    owner = connect("learniverse_owner", database)
    upgrade(owner)
    with owner.begin() as connection:
        connection.execute(text("UPDATE ops.alembic_version SET version_num = :new"), {"new": revision})

    assert is_ready(database) is expected


def test_not_ready_when_nothing_answers() -> None:
    assert not is_ready("learniverse", port=5999)


def test_recovers_after_its_connections_were_cut(database: str) -> None:
    upgrade(connect("learniverse_owner", database))
    cut = text("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = :name")

    async def scenario() -> list[bool]:
        engine = async_engine(url("learniverse_app", database))
        before = await schema_is_ready(engine)
        with connect("postgres", "postgres").connect() as admin:
            assert admin.execute(cut, {"name": database}).all()
        after = await schema_is_ready(engine)
        await engine.dispose()
        return [before, after]

    assert asyncio.run(scenario()) == [True, True]
