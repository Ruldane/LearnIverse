"""What a refusal leaves behind: a count that the application can add to and never read."""

import asyncio
from collections.abc import Sequence
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.operations.adapters.refusals import PostgresRefusals
from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_parity import assistant, by_page, family

__all__ = ["family"]

KEPT = text("SELECT channel, action, code, times, user_id FROM ops.refusals ORDER BY code, channel")


def kept(database: str) -> Sequence[Any]:
    with connect("postgres", database).connect() as admin:
        return admin.execute(KEPT).all()


def record(database: str, *refusals: tuple[Actor | None, str, str | None, str]) -> None:
    async def each() -> None:
        engine = async_engine(url("learniverse_app", database))
        trace = PostgresRefusals(Transactions(engine))
        try:
            await asyncio.gather(*(trace.record(*refusal) for refusal in refusals))
        finally:
            await engine.dispose()

    asyncio.run(each())


def test_both_channels_leave_the_same_trace(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    token = provider.assistant_token()
    for name, arguments in (("private words", {}), ("profile_get", {"private words": 1})):
        by_page(browser, name, arguments)
        call(assistant(migrated, provider), token, name, arguments)
    found = kept(migrated)
    with connect("postgres", migrated).connect() as admin:
        adult = admin.execute(text("SELECT id FROM iam.users")).scalar_one()
    assert [tuple(row) for row in found] == [
        ("http", "profile_get", "invalid_input", 1, adult),
        ("mcp", "profile_get", "invalid_input", 1, adult),
        ("http", None, "unknown_action", 1, adult),
        ("mcp", None, "unknown_action", 1, adult),
    ]


def test_an_answer_leaves_no_trace(
    browser: TestClient, provider: FakeProvider, migrated: str, family: str
) -> None:
    assert call(assistant(migrated, provider), provider.assistant_token(), "profile_get", {})
    assert kept(migrated) == []


def test_repeating_a_call_adds_to_one_line(migrated: str) -> None:
    ana = Actor(Families(migrated).ana)
    record(migrated, *[(ana, "mcp", "profile_get", "missing_scope")] * 12, *[(None, "mcp", None, "x")] * 3)
    assert [(row.code, row.times, row.user_id) for row in kept(migrated)] == [
        ("missing_scope", 12, ana.user_id),
        ("x", 3, None),
    ]


def test_an_old_trace_is_erased_and_a_recent_one_is_kept(migrated: str) -> None:
    families = Families(migrated)
    for code, age in (("old", "30 days 2 hours"), ("recent", "29 days 20 hours")):
        record(migrated, (Actor(families.ana), "http", None, code))
        families.admin(f"UPDATE ops.refusals SET hour = hour - interval '{age}' WHERE code = '{code}'")
    record(migrated, (None, "http", None, "today"))
    assert [row.code for row in kept(migrated)] == ["recent", "today"]


def test_the_trace_goes_with_the_account(migrated: str) -> None:
    families = Families(migrated)
    record(migrated, (Actor(families.ana), "http", None, "x"), (Actor(families.ben), "http", None, "x"))
    families.admin("DELETE FROM iam.users WHERE id = :ana", ana=families.ana)
    assert [row.user_id for row in kept(migrated)] == [families.ben]


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT count(*) FROM ops.refusals",
        "DELETE FROM ops.refusals",
        "UPDATE ops.refusals SET times = 0",
        "INSERT INTO ops.refusals (hour, channel, code) VALUES (now(), 'http', 'x')",
        "TRUNCATE ops.refusals",
    ],
)
def test_the_application_can_only_add(migrated: str, statement: str) -> None:
    families = Families(migrated)
    with (
        pytest.raises(ProgrammingError, match="permission denied"),
        families.api(families.ana) as api,
    ):
        api.execute(text(statement))


@pytest.mark.parametrize(
    "wrong", [("fax", "echo", "x"), ("http", "Ana is ill", "x"), ("http", None, "Ana is ill")]
)
def test_free_text_cannot_enter_the_trace(migrated: str, wrong: tuple[str, str | None, str]) -> None:
    with pytest.raises(IntegrityError, match="check constraint"):
        record(migrated, (None, *wrong))
