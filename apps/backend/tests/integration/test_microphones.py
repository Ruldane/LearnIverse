"""An adult opens the microphone for one child, and takes it back while the child is there."""

import asyncio
from collections.abc import Awaitable, Callable
from concurrent.futures import ThreadPoolExecutor
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.microphones import PostgresMicrophones
from learniverse.modules.learners.domain import Allows
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_worlds import back_to_the_adult

type Said = tuple[int, object]
MINE = "/api/v1/microphone"


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def choose(browser: TestClient, family: str, child: str, allows: object, **headers: str) -> Said:
    place = f"{family}/{child}/microphone"
    answer = browser.put(place, json={"allows": allows}, headers=headers or SAME_ORIGIN)
    return answer.status_code, answer.json() if answer.is_success else answer.json()["code"]


def read(browser: TestClient, family: str) -> dict[str, tuple[str, bool | None]]:
    """For each child: what is allowed, and if it is me who said it."""
    told = browser.get(family.replace("/profiles", "/microphones")).json()
    return {one["profile_id"]: (one["allows"], one["last"] and one["last"]["by_me"]) for one in told}


def mine(browser: TestClient) -> Said:
    answer = browser.get(MINE)
    assert answer.headers["cache-control"] == "no-store"
    return answer.status_code, answer.json() if answer.is_success else answer.json()["code"]


def test_it_is_closed_until_an_adult_opens_it_for_one_child(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    assert read(browser, family) == {leo: ("nothing", None), mia: ("nothing", None)}
    status, told = choose(browser, family, leo, "trying")
    assert status == 200
    assert isinstance(told, dict)
    assert (told["profile_id"], told["allows"], told["last"]["by_me"]) == (leo, "trying", True)
    assert read(browser, family) == {leo: ("trying", True), mia: ("nothing", None)}
    enter(browser, family, mia)
    assert mine(browser) == (200, {"allows": "nothing"})
    back_to_the_adult(browser, provider)
    enter(browser, family, leo)
    # Not who said it, nor when.
    assert mine(browser) == (200, {"allows": "trying"})


def test_an_adult_takes_it_back_while_the_child_is_there(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    def become(session: dict[str, str]) -> None:
        browser.cookies.clear()
        browser.cookies.update(session)

    leo = add(browser, family, "Leo")
    choose(browser, family, leo, "trying")
    enter(browser, family, leo)
    child = dict(browser.cookies)
    # Another device: the session of the child goes on.
    browser.cookies.clear()
    sign_in(browser, provider)
    adult = dict(browser.cookies)
    for allows in ("nothing", "trying", "answering", "trying", "answering", "nothing"):
        become(adult)
        assert choose(browser, family, leo, allows)[0] == 200
        become(child)
        assert mine(browser) == (200, {"allows": allows})


def test_the_same_choice_twice_is_one(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    assert choose(browser, family, leo, "nothing")[1] == {
        "profile_id": leo,
        "allows": "nothing",
        "last": None,
    }
    first = choose(browser, family, leo, "trying")
    with ThreadPoolExecutor(4) as pool:
        again = list(pool.map(lambda _: choose(browser, family, leo, "trying"), range(4)))
    assert again == [first] * 4
    choose(browser, family, leo, "nothing")
    with connect("postgres", migrated).begin() as admin:
        kept = admin.execute(text("SELECT allows FROM learn.microphone_choices ORDER BY id")).scalars()
        assert kept.all() == ["trying", "nothing"]


def test_nobody_else_opens_it(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    assert choose(browser, family, leo, "trying", Origin="http://elsewhere.example")[0] == 403
    for wrong in ("everything", None, True):
        assert choose(browser, family, leo, wrong) == (422, "invalid_request")
    place = f"{family}/{leo}/microphone"
    more = browser.put(place, json={"allows": "trying", "by": "me"}, headers=SAME_ORIGIN)
    assert more.status_code == 422
    assert mine(browser) == (409, "no_active_profile")
    enter(browser, family, leo)
    for child in (leo, mia):
        assert choose(browser, family, child, "trying") == (403, "adult_only")
    assert browser.get(family.replace("/profiles", "/microphones")).status_code == 403
    back_to_the_adult(browser, provider)
    browser.cookies.clear()
    sign_in(browser, provider, "somebody-else")
    assert choose(browser, family, leo, "trying") == (404, "no_such_profile")
    assert read(browser, family) == {}
    browser.cookies.clear()
    assert choose(browser, family, leo, "trying") == (401, "not_signed_in")
    assert mine(browser) == (401, "not_signed_in")
    with connect("postgres", migrated).begin() as admin:
        assert admin.execute(text("SELECT 1 FROM learn.microphone_choices")).all() == []


def test_when_the_adult_has_left_the_family_the_child_has_nothing(
    browser: TestClient, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    choose(browser, family, leo, "trying")
    enter(browser, family, leo)
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert mine(browser) == (409, "no_active_profile")


READ = text("SELECT profile_id FROM learn.microphone_choices")
MAY = text("SELECT learn.microphone_allows()")
WRITE = """
    INSERT INTO learn.microphone_choices (workspace_id, profile_id, allows) VALUES (:space, :child, 'trying')
"""


def with_the_code(families: Families, say: Callable[[PostgresMicrophones], Awaitable[None]]) -> None:
    async def run() -> None:
        engine = async_engine(url("learniverse_app", families.database))
        try:
            await say(PostgresMicrophones(Transactions(engine)))
        finally:
            await engine.dispose()

    asyncio.run(run())


class TestTheDatabaseAlone:
    @pytest.fixture
    def families(self, migrated: str) -> Families:
        found = Families(migrated)
        new = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
        self.leo, self.mia, self.zoe = (
            UUID(str(found.admin(new, space=space, alias=alias)[0]))
            for space, alias in ((found.anas, "Leo"), (found.anas, "Mia"), (found.bens, "Zoe"))
        )
        return found

    def test_a_child_learns_the_last_choice_about_them_and_writes_none(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        for child, allowed in ((self.leo, "trying"), (self.mia, "nothing")):
            with families.api(families.ana, families.anas, child) as api:
                assert api.execute(READ).all() == []
                assert api.execute(MAY).scalar_one() == allowed
            with (
                pytest.raises(DBAPIError, match="row-level security"),
                families.api(families.ana, families.anas, child) as api,
            ):
                api.execute(text(WRITE), {"space": families.anas, "child": child})

    def test_an_adult_says_it_for_their_own_children(self, families: Families) -> None:
        with families.api(families.ana, families.anas) as ana:
            ana.execute(text(WRITE), {"space": families.anas, "child": self.leo})
            assert ana.execute(READ).scalars().all() == [self.leo]
            assert ana.execute(MAY).scalar_one() == "nothing"
        with families.api(families.ben, families.bens) as ben:
            assert ben.execute(READ).all() == []
        for space, refused in ((families.bens, "row-level security"), (families.anas, "foreign key")):
            with (
                pytest.raises(DBAPIError, match=refused),
                families.api(families.ana, families.anas) as ana,
            ):
                ana.execute(text(WRITE), {"space": space, "child": self.zoe})

    @pytest.mark.parametrize(
        "wish",
        [
            "UPDATE learn.microphone_choices SET allows = 'nothing'",
            "DELETE FROM learn.microphone_choices",
            WRITE.replace("allows)", "allows, chosen_by)").replace("'trying')", "'trying', uuidv7())"),
            WRITE.replace("allows)", "allows, chosen_at)").replace("'trying')", "'trying', now())"),
        ],
    )
    def test_what_was_said_stays_and_says_who(self, families: Families, wish: str) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        asked = {"space": families.anas, "child": self.leo} if ":space" in wish else {}
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.api(families.ana, families.anas) as ana,
        ):
            ana.execute(text(wish), asked)

    def test_no_text_about_a_child_can_enter(self, families: Families) -> None:
        with pytest.raises(DBAPIError, match="allows_check"):
            families.admin(WRITE.replace("'trying'", "'Leo stutters'"), space=families.anas, child=self.leo)

    def test_it_goes_with_the_profile_and_stays_without_its_author(self, families: Families) -> None:
        for child in (self.leo, self.mia):
            with families.api(families.ana, families.anas) as ana:
                ana.execute(text(WRITE), {"space": families.anas, "child": child})
        families.admin("DELETE FROM learn.profiles WHERE id = :child", child=self.leo)
        with connect("postgres", families.database).begin() as admin:
            assert admin.execute(READ).scalars().all() == [self.mia]

    def test_the_choice_of_another_adult_is_not_mine(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)

        async def said(microphones: PostgresMicrophones) -> None:
            ana = Actor(families.ana, families.anas)
            told = {one.profile_id: one for one in await microphones.of(ana)}
            other = told[self.leo].last
            assert other is not None
            assert not other.by_me
            # The same choice again signs nothing.
            again = await microphones.choose(ana, self.leo, "trying")
            assert again == told[self.leo]

        with_the_code(families, said)

    def test_the_same_wishes_at_the_same_time_are_one_choice(self, families: Families) -> None:
        wishes: list[Allows] = ["trying", "answering", "nothing"] * 3

        async def said(microphones: PostgresMicrophones) -> None:
            ana = Actor(families.ana, families.anas)
            for allows in wishes:
                told = await asyncio.gather(*(microphones.choose(ana, self.leo, allows) for _ in range(5)))
                assert told == [told[0]] * 5

        with_the_code(families, said)
        with connect("postgres", families.database).begin() as admin:
            kept = admin.execute(text("SELECT allows FROM learn.microphone_choices ORDER BY id"))
            assert kept.scalars().all() == wishes

    def test_the_code_alone_serves_neither_a_child_nor_a_stranger(self, families: Families) -> None:
        async def said(microphones: PostgresMicrophones) -> None:
            ana, leo = Actor(families.ana, families.anas), Actor(families.ana, families.anas, self.leo)
            opened = await microphones.choose(ana, self.leo, "trying")
            assert opened is not None
            assert opened.allows == "trying"
            assert await microphones.mine(leo) == "trying"
            for nobody, child in ((ana, self.zoe), (leo, self.leo), (Actor(families.ben), self.leo)):
                assert await microphones.choose(nobody, child, "nothing") is None
            assert await microphones.mine(leo) == "trying"
            with pytest.raises(NoActiveProfile):
                await microphones.mine(ana)

        with_the_code(families, said)
