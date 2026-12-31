"""Which token opens the MCP server, for which child, and until when."""

import asyncio
import time
from datetime import UTC, datetime
from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from joserfc.jwk import RSAKey
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.modules.identity.adapters.assistants import PostgresAssistants
from learniverse.modules.identity.public import AssistantToken
from tests.fakes.assistant import call, post
from tests.fakes.oidc import CLIENT_ID, ISSUER, PUBLIC, FakeProvider
from tests.fakes.visitor import sign_in, visit
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_parity import assistant
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

ASSISTANT = "/api/v1/assistant"
NOW = int(time.time())


class House:
    """One adult, two children, and whatever token an assistant brings."""

    def __init__(self, browser: TestClient, provider: FakeProvider, database: str) -> None:
        self.browser, self.provider, self.database = browser, provider, database
        sign_in(browser, provider)
        self.profiles = open_family(browser)
        self.leo, self.mia = add(browser, self.profiles, "Leo"), add(browser, self.profiles, "Mia")

    def open_to(self, child: str) -> int:
        return self.browser.put(f"{self.profiles}/{child}/assistant", headers=SAME_ORIGIN).status_code

    def opened(self) -> str | None:
        found: str | None = self.browser.get(ASSISTANT).json()["profile_id"]
        return found

    def status(self, token: str) -> int:
        app = assistant(self.database, self.provider)
        return post(app, {"Authorization": f"Bearer {token}"}).status_code

    def reads(self, token: str) -> dict[str, Any]:
        return call(assistant(self.database, self.provider), token, "profile_get", {})

    def admin(self, statement: str) -> list[object]:
        with connect("postgres", self.database).begin() as connection:
            result = connection.execute(text(statement))
            return list(result.scalars()) if result.returns_rows else []


@pytest.fixture
def house(browser: TestClient, provider: FakeProvider, migrated: str) -> House:
    return House(browser, provider, migrated)


@pytest.mark.parametrize(
    "changed",
    [
        {"aud": CLIENT_ID},
        {"aud": f"{PUBLIC}/api"},
        {"aud": [f"{PUBLIC}/mcp", "another"]},
        {"aud": None},
        {"azp": CLIENT_ID},
        {"azp": None},
        {"iss": "http://elsewhere/identity/realms/learniverse"},
        {"iss": None},
        {"typ": "ID"},
        {"typ": None},
        {"sub": None},
        {"sub": ""},
        {"exp": NOW - 60},
        {"exp": None},
        {"iat": None},
        {"iat": NOW + 3600, "auth_time": NOW + 3600, "exp": NOW + 7200},
        # The browser remembered the adult: somebody else could have been in front of it.
        {"auth_time": NOW - 600},
        {"auth_time": None},
        {"scope": ["profile:read"]},
    ],
    ids=str,
)
def test_a_token_that_was_not_made_for_us_is_refused(house: House, changed: dict[str, Any]) -> None:
    house.open_to(house.leo)
    assert house.status(house.provider.assistant_token()) == 200
    assert house.status(house.provider.assistant_token(**changed)) == 401


def test_a_token_signed_by_somebody_else_is_refused(house: House) -> None:
    house.open_to(house.leo)
    house.provider.signing_key = RSAKey.generate_key(2048, {"kid": "one"})
    assert house.status(house.provider.assistant_token()) == 401
    assert house.status("not.a.token") == 401


def test_nothing_is_open_before_an_adult_says_so(house: House) -> None:
    assert house.opened() is None
    assert house.reads(house.provider.assistant_token())["code"] == "no_active_profile"
    # Somebody who never came here is not added to our users.
    assert house.reads(house.provider.assistant_token("stranger"))["code"] == "no_active_profile"
    assert house.admin("SELECT count(*) FROM iam.users") == [1]


def test_a_token_without_a_child_is_never_worth_the_adult(house: House) -> None:
    async def child() -> Actor | None:
        engine = async_engine(url("learniverse_app", house.database))
        token = AssistantToken(ISSUER, "subject-1", datetime.now(UTC), frozenset())
        try:
            return await PostgresAssistants(Transactions(engine)).child_for(token)
        finally:
            await engine.dispose()

    assert asyncio.run(child()) is None
    house.open_to(house.leo)
    house.admin("UPDATE iam.assistants SET opened_at = opened_at - interval '1 minute'")
    found = asyncio.run(child())
    assert found is not None
    assert (str(found.profile_id), found.is_learner) == (house.leo, True)


def test_another_child_or_a_closed_door_ends_the_old_access(house: House) -> None:
    assert house.open_to(house.leo) == 204
    old = house.provider.assistant_token(iat=NOW - 5, auth_time=NOW - 5)
    first = house.provider.assistant_token()
    assert house.status(old) == 401
    assert house.reads(first) == {"alias": "Leo"}

    # A second click on the same child cuts nobody.
    since = house.admin("SELECT opened_at FROM iam.assistants")
    assert (house.open_to(house.leo), house.opened()) == (204, house.leo)
    assert house.admin("SELECT opened_at FROM iam.assistants") == since

    house.admin("UPDATE iam.assistants SET opened_at = opened_at - interval '1 hour'")
    assert (house.open_to(house.mia), house.opened()) == (204, house.mia)
    assert house.status(old) == 401
    assert house.reads(house.provider.assistant_token()) == {"alias": "Mia"}

    assert house.browser.delete(ASSISTANT, headers=SAME_ORIGIN).status_code == 204
    assert house.opened() is None
    assert house.reads(house.provider.assistant_token())["code"] == "no_active_profile"


def test_a_disabled_account_or_a_removed_adult_ends_the_access(house: House) -> None:
    house.open_to(house.leo)
    house.admin("UPDATE iam.memberships SET revoked_at = now()")
    assert house.reads(house.provider.assistant_token())["code"] == "no_active_profile"
    house.admin("UPDATE iam.users SET status = 'disabled'")
    assert house.status(house.provider.assistant_token()) == 401


def test_a_child_cannot_choose_who_is_open(house: House) -> None:
    house.open_to(house.leo)
    enter(house.browser, house.profiles, house.mia)
    assert house.browser.get(ASSISTANT).status_code == 403
    assert house.open_to(house.mia) == 403
    assert house.browser.delete(ASSISTANT, headers=SAME_ORIGIN).status_code == 403
    assert house.reads(house.provider.assistant_token()) == {"alias": "Leo"}


def test_an_adult_opens_their_own_children_only(house: House) -> None:
    with visit(url("learniverse_app", house.database), house.provider) as neighbour:
        sign_in(neighbour, house.provider, "neighbour")
        theirs = open_family(neighbour)
        zoe = add(neighbour, theirs, "Zoe")
    for place in (f"{theirs}/{zoe}", f"{house.profiles}/{zoe}", f"{house.profiles}/{uuid4()}"):
        refused = house.browser.put(f"{place}/assistant", headers=SAME_ORIGIN)
        assert (refused.status_code, refused.json()["code"]) == (404, "no_such_profile")
    assert house.opened() is None


def test_another_site_cannot_open_or_call(house: House) -> None:
    for method, path in (
        ("PUT", f"{house.profiles}/{house.leo}/assistant"),
        ("DELETE", ASSISTANT),
        ("POST", "/api/v1/actions/profile_get"),
    ):
        refused = house.browser.request(method, path, headers={"Origin": "http://elsewhere"})
        assert (refused.status_code, refused.json()["code"]) == (403, "foreign_origin")


def test_nobody_calls_an_action_without_a_session(migrated: str, provider: FakeProvider) -> None:
    with visit(url("learniverse_app", migrated), provider) as stranger:
        for method, path in (("POST", "/api/v1/actions/profile_get"), ("GET", ASSISTANT)):
            answer = stranger.request(method, path, json={}, headers=SAME_ORIGIN)
            assert (answer.status_code, answer.json()["code"]) == (401, "not_signed_in")


OPEN = text("INSERT INTO iam.assistants (user_id, workspace_id, profile_id) VALUES (:user, :space, :child)")


def test_postgresql_alone_refuses_a_child_and_another_family(migrated: str) -> None:
    families = Families(migrated)
    ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
    leo = families.admin("INSERT INTO learn.profiles VALUES (:s, uuidv7(), 'Leo') RETURNING id", s=anas)[0]
    zoe = families.admin("INSERT INTO learn.profiles VALUES (:s, uuidv7(), 'Zoe') RETURNING id", s=bens)[0]
    row = {"user": ana, "space": anas, "child": leo}
    for who, changed in (
        ((ana, anas, leo), {}),
        ((ana, bens), {"space": bens, "child": zoe}),
        ((ben, bens), {}),
        ((ana, anas), {"user": ben}),
        ((), {}),
    ):
        with pytest.raises(ProgrammingError, match="row-level security"), families.api(*who) as api:
            api.execute(OPEN, row | changed)

    with families.api(ana, anas) as api:
        api.execute(OPEN, row)
    move = "UPDATE iam.assistants SET opened_at = now()"
    for who in ((ana, anas, leo), (ben, bens), ()):
        for statement in ("DELETE FROM iam.assistants", move):
            with families.api(*who) as api:
                assert api.execute(text(statement)).rowcount == 0
    away = text("UPDATE iam.assistants SET workspace_id = :space, profile_id = :child")
    with pytest.raises(ProgrammingError, match="row-level security"), families.api(ana, anas) as api:
        api.execute(away, {"space": bens, "child": zoe})
    with families.api(ben, bens) as api:
        assert api.execute(text("SELECT count(*) FROM iam.assistants")).scalar_one() == 0
    families.admin("DELETE FROM iam.users WHERE id = :ana", ana=ana)
    assert families.admin("SELECT count(*) FROM iam.assistants") == [0]


def test_the_page_gets_a_status_for_each_refusal(house: House) -> None:
    for name, arguments, status in (
        ("profile_delete", {}, 404),
        ("profile_get", {"wrong": 1}, 422),
        ("profile_get", {}, 409),
    ):
        answer = house.browser.post(f"/api/v1/actions/{name}", json=arguments, headers=SAME_ORIGIN)
        assert (answer.status_code, answer.headers["cache-control"]) == (status, "no-store")
