"""Who reads the alerts: the owner of the application, and nobody from a browser can become one."""

from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.entrypoints.owner import name_owner
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.conftest import connect
from tests.integration.families import Families
from tests.integration.row_security import unprotected
from tests.integration.test_alerts import admin, raise_alert
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

ALERTS = "/api/v1/alerts"


def name(database: str, account: object) -> bool:
    return name_owner(connect("learniverse_owner", database), UUID(str(account)))


def book(browser: TestClient) -> dict[str, Any]:
    said: dict[str, Any] = browser.get(ALERTS).json()
    return said


def back_to_the_adult(browser: TestClient, provider: FakeProvider) -> None:
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)


@pytest.fixture
def leo(browser: TestClient, provider: FakeProvider) -> str:
    """Leo raised two alerts, and the browser is with the adult again."""
    sign_in(browser, provider)
    family = open_family(browser)
    child = add(browser, family, "Leo")
    enter(browser, family, child)
    for reason in ("hurt", "something_else"):
        assert raise_alert(browser, reason)[0] == 200
    back_to_the_adult(browser, provider)
    return f"{family}/{child}"


def mark(browser: TestClient, alert: object, **headers: str) -> int:
    return browser.post(f"{ALERTS}/{alert}/read", headers=headers or SAME_ORIGIN).status_code


def test_an_adult_of_the_family_learns_nothing(browser: TestClient, leo: str, migrated: str) -> None:
    account = browser.get("/api/v1/me").json()["id"]
    assert book(browser) == {"owner": False, "account": account, "alerts": []}
    for (alert,) in admin(migrated, "SELECT id FROM ops.alerts"):
        assert mark(browser, alert) == 404
    assert admin(migrated, "SELECT count(*) FROM ops.alerts WHERE read_at IS NULL") == [(2,)]


def test_the_owner_reads_who_and_why_and_marks_one(browser: TestClient, leo: str, migrated: str) -> None:
    assert name(migrated, book(browser)["account"])
    last, first = book(browser)["alerts"]
    assert (last["reason"], first["reason"]) == ("something_else", "hurt")
    assert {one["alias"] for one in (last, first)} == {"Leo"}
    [(subject,)] = admin(migrated, "SELECT subject FROM iam.users")
    assert (first["account"], first["sent_at"], first["read_at"]) == (subject, None, None)
    assert set(first) == {"id", "raised_at", "reason", "alias", "account", "sent_at", "read_at"}

    assert mark(browser, last["id"], Origin="http://elsewhere.example") == 403
    assert mark(browser, last["id"]) == 204
    waiting, read = book(browser)["alerts"]
    assert (waiting["id"], waiting["read_at"]) == (first["id"], None)
    assert (read["id"], read["read_at"] is not None) == (last["id"], True)
    assert mark(browser, last["id"]) == 204
    assert book(browser)["alerts"][1]["read_at"] == read["read_at"]
    assert (mark(browser, uuid4()), mark(browser, "one")) == (404, 422)


def test_every_alert_to_read_is_there_and_the_last_fifty_that_were(
    browser: TestClient, leo: str, migrated: str
) -> None:
    name(migrated, book(browser)["account"])
    more = """
        INSERT INTO ops.alerts (workspace_id, profile_id, user_id, reason, raised_at, read_at)
        SELECT workspace_id, profile_id, user_id, 'hurt', now() - make_interval(days => n), {read}
        FROM ops.alerts, generate_series(1, 60) AS n WHERE reason = 'something_else'
    """
    admin(migrated, more.format(read="NULL"))
    admin(migrated, more.format(read="now()"))
    said = book(browser)["alerts"]
    newest = admin(
        migrated, "SELECT id FROM ops.alerts WHERE read_at IS NOT NULL ORDER BY raised_at DESC LIMIT 50"
    )
    assert [one["id"] for one in said[62:]] == [str(alert) for (alert,) in newest]
    assert [one["read_at"] is None for one in said] == [True] * 62 + [False] * 50


def test_an_alert_stays_when_the_child_and_the_account_are_erased(
    browser: TestClient, provider: FakeProvider, leo: str, migrated: str
) -> None:
    admin(migrated, "INSERT INTO iam.users (issuer, subject) VALUES ('test', 'somebody else')")
    admin(migrated, "UPDATE ops.alerts SET user_id = (SELECT id FROM iam.users WHERE issuer = 'test')")
    name(migrated, book(browser)["account"])
    admin(migrated, "DELETE FROM iam.workspaces")
    admin(migrated, "DELETE FROM iam.users WHERE issuer = 'test'")
    assert [(one["alias"], one["account"]) for one in book(browser)["alerts"]] == [(None, None)] * 2


def test_a_child_in_the_browser_of_the_owner_sees_nothing(
    browser: TestClient, leo: str, migrated: str
) -> None:
    name(migrated, book(browser)["account"])
    [alert, _] = [one["id"] for one in book(browser)["alerts"]]
    family, _, child = leo.rpartition("/")
    enter(browser, family, child)
    assert (browser.get(ALERTS).json()["code"], mark(browser, alert)) == ("adult_only", 403)
    browser.cookies.clear()
    assert (browser.get(ALERTS).status_code, mark(browser, alert)) == (401, 401)


def test_one_account_at_a_time_is_the_owner(migrated: str) -> None:
    families = Families(migrated)
    asked = text("SELECT iam.is_owner()")

    def owners() -> list[bool]:
        said = []
        for who in ((families.ana,), (families.ben,), (families.ana, families.anas, uuid4()), ()):
            with families.api(*who) as api:
                said.append(api.execute(asked).scalar_one())
        return said

    assert owners() == [False] * 4
    assert name(migrated, families.ana)
    assert owners() == [True, False, False, False]
    assert name(migrated, families.ben)
    assert owners() == [False, True, False, False]
    assert not name(migrated, uuid4())
    families.admin("UPDATE iam.users SET status = 'disabled' WHERE id = :ben", ben=families.ben)
    assert owners() == [False] * 4
    assert not name(migrated, families.ben)


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT * FROM iam.owner",
        "INSERT INTO iam.owner (user_id) VALUES (iam.actor())",
        "UPDATE iam.owner SET user_id = iam.actor()",
        "DELETE FROM iam.owner",
        "SELECT * FROM ops.alerts",
    ],
)
@pytest.mark.parametrize("role", ["learniverse_app", "learniverse_worker"])
def test_no_process_of_the_application_names_the_owner(migrated: str, role: str, statement: str) -> None:
    with pytest.raises(DBAPIError, match="permission denied"), connect(role, migrated).begin() as process:
        process.execute(text(statement))


def test_the_owner_reads_the_nickname_of_a_child_who_asked_and_no_other(
    browser: TestClient, leo: str, migrated: str
) -> None:
    """The rule on the profiles is for the function only, and the owner still sees their own family alone."""
    other = Families(migrated)
    other.admin("INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Zoe')", space=other.bens)
    name(migrated, other.ana)
    with other.api(other.ana, other.anas) as api:
        assert api.execute(text("SELECT alias FROM learn.profiles")).all() == []
        assert {row.alias for row in api.execute(text("SELECT alias FROM ops.read_alerts()"))} == {"Leo"}
    with other.api(other.ben, other.bens) as api:
        assert api.execute(text("SELECT * FROM ops.read_alerts()")).all() == []
    with connect("learniverse_owner", migrated).begin() as structure:
        structure.execute(text("SELECT set_config('app.user_id', :ana, true)"), {"ana": str(other.ana)})
        assert structure.execute(text("SELECT alias FROM learn.profiles")).scalars().all() == ["Leo"]
        structure.execute(text("SELECT set_config('app.user_id', :ben, true)"), {"ben": str(other.ben)})
        assert structure.execute(text("SELECT alias FROM learn.profiles")).all() == []


def test_the_rule_across_families_is_a_hole_for_any_other_role(migrated: str) -> None:
    with connect("postgres", migrated).begin() as structure:
        assert unprotected(structure) == []
        structure.execute(
            text("ALTER POLICY asked_for_help ON learn.profiles TO learniverse_owner, learniverse_app")
        )
        assert unprotected(structure) == ["learn.profiles"]


def test_an_alert_that_was_read_sends_no_more_letters(browser: TestClient, leo: str, migrated: str) -> None:
    name(migrated, book(browser)["account"])
    last, first = book(browser)["alerts"]
    mark(browser, last["id"])
    with connect("learniverse_worker", migrated).begin() as worker:
        found = [worker.execute(text("SELECT id FROM ops.next_alert()")).scalar() for _ in range(2)]
    assert [str(one) for one in found] == [first["id"], "None"]
