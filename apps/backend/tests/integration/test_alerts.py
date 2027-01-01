"""A child asks for help: who can raise, see or erase an alert, and when it is sent again."""

import asyncio
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.safeguarding.adapters.alerts import PostgresAlertDesk, PostgresAlerts
from learniverse.modules.safeguarding.public import Alert, AlertSender
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

RAISE = "/api/v1/actions/alert_raise"
LEO = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Leo') RETURNING id"
NEXT = text("SELECT id, tries FROM ops.next_alert()")


def raise_alert(browser: TestClient, reason: object, request: UUID | None = None) -> tuple[int, object]:
    asked = {"reason": reason, "request_id": str(request or uuid4())}
    answer = browser.post(RAISE, json=asked, headers=SAME_ORIGIN)
    return answer.status_code, answer.json() if answer.is_success else answer.json()["code"]


def admin(database: str, statement: str) -> list[Any]:
    with connect("postgres", database).begin() as connection:
        result = connection.execute(text(statement))
        return [tuple(row) for row in result] if result.returns_rows else []


@pytest.fixture
def leo(browser: TestClient, provider: FakeProvider) -> UUID:
    """The browser is in the hands of Leo."""
    sign_in(browser, provider)
    family = open_family(browser)
    child = add(browser, family, "Leo")
    enter(browser, family, child)
    return UUID(child)


def test_a_child_raises_one_alert_for_one_reason(browser: TestClient, leo: UUID, migrated: str) -> None:
    for reason in ("hurt", "hurt", "very_bad"):
        assert raise_alert(browser, reason) == (200, {"kept": True})
    rows = "SELECT profile_id, reason, tries, sent_at FROM ops.alerts ORDER BY raised_at"
    assert admin(migrated, rows) == [(leo, "hurt", 0, None), (leo, "very_bad", 0, None)]


def test_after_ten_minutes_the_same_reason_is_a_new_alert(
    browser: TestClient, leo: UUID, migrated: str
) -> None:
    for minutes, expected in ((9, 1), (2, 2)):
        raise_alert(browser, "hurt")
        admin(migrated, f"UPDATE ops.alerts SET raised_at = raised_at - interval '{minutes} minutes'")
        raise_alert(browser, "hurt")
        assert admin(migrated, "SELECT count(*) FROM ops.alerts") == [(expected,)]


def test_a_brother_who_asks_too_has_his_own(
    browser: TestClient, provider: FakeProvider, migrated: str, leo: UUID
) -> None:
    raise_alert(browser, "hurt")
    browser.cookies.clear()
    sign_in(browser, provider)
    family = open_family(browser)
    enter(browser, family, add(browser, family, "Tom"))
    raise_alert(browser, "hurt")
    assert admin(migrated, "SELECT count(DISTINCT profile_id) FROM ops.alerts") == [(2,)]


@pytest.mark.parametrize("wrong", ["danger", "", None, 3, "my words"])
def test_no_word_of_a_child_is_taken(browser: TestClient, leo: UUID, migrated: str, wrong: object) -> None:
    assert raise_alert(browser, wrong) == (422, "invalid_input")
    assert admin(migrated, "SELECT 1 FROM ops.alerts") == []


def test_an_adult_raises_nothing(browser: TestClient, provider: FakeProvider, migrated: str) -> None:
    sign_in(browser, provider)
    open_family(browser)
    assert raise_alert(browser, "hurt") == (409, "no_active_profile")
    browser.cookies.clear()
    assert raise_alert(browser, "hurt") == (401, "not_signed_in")
    assert admin(migrated, "SELECT 1 FROM ops.alerts") == []


def test_who_keeps_it_says_that_an_adult_is_not_a_child(migrated: str) -> None:
    families = Families(migrated)

    async def ask() -> None:
        engine = async_engine(url("learniverse_app", migrated))
        try:
            await PostgresAlerts(Transactions(engine)).keep(Actor(families.ana, families.anas), "hurt")
        finally:
            await engine.dispose()

    with pytest.raises(NoActiveProfile):
        asyncio.run(ask())


def test_the_database_keeps_no_word(migrated: str) -> None:
    families = Families(migrated)
    [child] = families.admin(LEO, space=families.anas)
    assert isinstance(child, UUID)
    with (
        pytest.raises(DBAPIError, match="alerts_reason_check"),
        families.api(families.ana, families.anas, child) as api,
    ):
        api.execute(text("SELECT ops.raise_alert('my own words')"))


def test_the_family_cannot_erase_it(browser: TestClient, leo: UUID, migrated: str) -> None:
    raise_alert(browser, "hurt")
    admin(migrated, "DELETE FROM iam.workspaces")
    admin(migrated, "DELETE FROM iam.users")
    assert admin(migrated, "SELECT profile_id, reason FROM ops.alerts") == [(leo, "hurt")]


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT * FROM ops.alerts",
        "SELECT count(*) FROM ops.alerts",
        "DELETE FROM ops.alerts",
        "UPDATE ops.alerts SET sent_at = now()",
        "INSERT INTO ops.alerts (workspace_id, profile_id, user_id, reason) VALUES (:id, :id, :id, 'hurt')",
        "SELECT ops.next_alert()",
        "SELECT ops.alert_left(:id)",
    ],
)
def test_the_application_reaches_no_alert(migrated: str, statement: str) -> None:
    families = Families(migrated)
    [child] = families.admin(LEO, space=families.anas)
    assert isinstance(child, UUID)
    with families.api(families.ana, families.anas, child) as api:
        api.execute(text("SELECT ops.raise_alert('hurt')"))
    for who in ((families.ana, families.anas), (families.ana, families.anas, child)):
        with pytest.raises(DBAPIError, match="permission denied"), families.api(*who) as api:
            api.execute(text(statement), {"id": uuid4()} if ":id" in statement else {})


def test_the_database_refuses_an_alert_without_a_child_or_from_a_stranger(migrated: str) -> None:
    families = Families(migrated)
    for who in ((), (families.ana, families.anas), (families.ana, families.bens, uuid4())):
        with families.api(*who) as api:
            api.execute(text("SELECT ops.raise_alert('hurt')"))
    assert families.admin("SELECT 1 FROM ops.alerts") == []


def test_it_waits_longer_and_longer_and_never_stops(browser: TestClient, leo: UUID, migrated: str) -> None:
    raise_alert(browser, "hurt")
    waits = []
    for number in range(1, 7):
        with connect("learniverse_worker", migrated).begin() as worker:
            assert worker.execute(NEXT).one().tries == number
            assert worker.execute(NEXT).all() == []
        [(wait,)] = admin(migrated, "SELECT extract(epoch FROM next_try - now())::int FROM ops.alerts")
        waits.append(round(wait / 60))
        admin(migrated, "UPDATE ops.alerts SET next_try = now()")
    assert waits == [1, 4, 16, 60, 60, 60]
    admin(migrated, "UPDATE ops.alerts SET tries = 30000, next_try = now()")
    with connect("learniverse_worker", migrated).begin() as worker:
        assert worker.execute(NEXT).one()


def test_two_workers_never_take_the_same_one(browser: TestClient, leo: UUID, migrated: str) -> None:
    raise_alert(browser, "hurt")
    with (
        connect("learniverse_worker", migrated).begin() as first,
        connect("learniverse_worker", migrated).begin() as second,
    ):
        assert len(first.execute(NEXT).all()) == 1
        second.execute(text("SET LOCAL lock_timeout = '1s'"))
        assert second.execute(NEXT).all() == []


def test_it_leaves_once_from_the_page_to_the_letter(browser: TestClient, leo: UUID, migrated: str) -> None:
    posted: list[Alert] = []

    class Box:
        async def post(self, alert: Alert) -> None:
            posted.append(alert)

    async def work() -> list[bool]:
        engine = async_engine(url("learniverse_worker", migrated))
        try:
            sender = AlertSender(PostgresAlertDesk(Transactions(engine)), Box())
            return [await sender.once() for _ in range(3)]
        finally:
            await engine.dispose()

    request = uuid4()
    for _ in range(2):
        raise_alert(browser, "hurt", request)
    assert asyncio.run(work()) == [True, False, False]
    admin(migrated, "UPDATE ops.alerts SET next_try = now() - interval '1 day'")
    assert asyncio.run(work()) == [False, False, False]
    [(known, sent)] = admin(migrated, "SELECT id, sent_at FROM ops.alerts")
    assert ([one.id for one in posted], isinstance(sent, datetime)) == ([known], True)
