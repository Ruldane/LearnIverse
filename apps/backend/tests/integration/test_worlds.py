"""A child chooses where they work. Their brother or sister, and the adult, change nothing."""

import asyncio
from contextlib import nullcontext, suppress
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.chosen_worlds import PostgresChosenWorlds
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

NOBODY = (409, "no_active_profile")


def choose(browser: TestClient, world: object, **headers: str) -> tuple[int, str]:
    asked = {"world": world, "request_id": str(uuid4())}
    answer = browser.post("/api/v1/actions/world_choose", json=asked, headers=headers or SAME_ORIGIN)
    return answer.status_code, answer.json()["world"] if answer.is_success else answer.json()["code"]


def kept(browser: TestClient) -> tuple[int, str | None]:
    answer = browser.post("/api/v1/actions/world_get", json={}, headers=SAME_ORIGIN)
    return answer.status_code, answer.json()["world"] if answer.is_success else answer.json()["code"]


def back_to_the_adult(browser: TestClient, provider: FakeProvider) -> None:
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def test_a_child_finds_their_place_again_and_can_change(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    assert kept(browser) == (200, None)
    assert choose(browser, "harbour") == (200, "harbour")
    assert choose(browser, "harbour") == (200, "harbour")
    back_to_the_adult(browser, provider)
    enter(browser, family, mia)
    assert kept(browser) == (200, None)
    assert choose(browser, "mat") == (200, "mat")
    back_to_the_adult(browser, provider)
    enter(browser, family, leo)
    assert kept(browser) == (200, "harbour")
    for world in ("mat", "workshop"):
        assert choose(browser, world) == (200, world)
        assert kept(browser) == (200, world)


def test_the_same_request_sent_again_does_not_bring_an_old_place_back(
    browser: TestClient, family: str
) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    first = {"world": "harbour", "request_id": str(uuid4())}
    browser.post("/api/v1/actions/world_choose", json=first, headers=SAME_ORIGIN)
    choose(browser, "mat")
    again = browser.post("/api/v1/actions/world_choose", json=first, headers=SAME_ORIGIN)
    assert again.json() == {"world": "harbour"}
    assert kept(browser) == (200, "mat")


def test_nobody_chooses_in_the_place_of_a_child(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    assert (choose(browser, "harbour"), kept(browser)) == (NOBODY, NOBODY)
    enter(browser, family, leo)
    assert choose(browser, "harbour", Origin="http://elsewhere.example")[0] == 403
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert (choose(browser, "harbour"), kept(browser)) == (NOBODY, NOBODY)
    browser.cookies.clear()
    assert choose(browser, "harbour") == (401, "not_signed_in")
    with connect("postgres", migrated).begin() as admin:
        assert admin.execute(text("SELECT 1 FROM learn.chosen_worlds")).all() == []


@pytest.mark.parametrize("wrong", ["moon", "", None, 3, "Harbour"])
def test_only_a_place_of_the_list_can_be_chosen(browser: TestClient, family: str, wrong: object) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    assert choose(browser, wrong)[0] == 422
    asked = {"world": "harbour", "request_id": str(uuid4()), "profile_id": "1"}
    assert browser.post("/api/v1/actions/world_choose", json=asked, headers=SAME_ORIGIN).status_code == 422
    assert kept(browser) == (200, None)


def test_a_place_that_is_gone_counts_as_no_choice(browser: TestClient, family: str, migrated: str) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    choose(browser, "harbour")
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE learn.chosen_worlds SET world = 'gone'"))
    assert kept(browser) == (200, None)
    assert choose(browser, "harbour") == (200, "harbour")


READ = text("SELECT profile_id FROM learn.chosen_worlds")
WRITE = """
    INSERT INTO learn.chosen_worlds (workspace_id, profile_id, world) VALUES (:space, :child, 'harbour')
"""
MOVE = "UPDATE learn.chosen_worlds SET profile_id = :mia"
ERASE = "DELETE FROM learn.chosen_worlds"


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

    def test_a_child_reads_and_changes_their_own_row_only(self, families: Families) -> None:
        for space, child in ((families.anas, self.mia), (families.bens, self.zoe)):
            families.admin(WRITE, space=space, child=child)
        with families.api(families.ana, families.anas, self.leo) as leo:
            assert leo.execute(READ).all() == []
            assert leo.execute(text("UPDATE learn.chosen_worlds SET world = 'mat'")).rowcount == 0
        for space, other in ((families.anas, self.mia), (families.bens, self.zoe)):
            with (
                pytest.raises(DBAPIError, match="row-level security"),
                families.api(families.ana, families.anas, self.leo) as leo,
            ):
                leo.execute(text(WRITE), {"space": space, "child": other})

    @pytest.mark.parametrize("wish", [MOVE, ERASE])
    def test_a_choice_is_changed_and_never_moved_nor_erased(self, families: Families, wish: str) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.api(families.ana, families.anas, self.leo) as leo,
        ):
            leo.execute(text(wish), {"mia": self.mia} if ":mia" in wish else {})

    def test_an_adult_and_a_stranger_read_nothing(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        with families.api(families.ana, families.anas, self.leo) as leo:
            assert leo.execute(READ).scalars().all() == [self.leo]
        for nobody in ((), (families.ana, families.anas), (families.ben, families.anas, self.leo)):
            with families.api(*nobody) as api:
                assert api.execute(READ).all() == []

    def test_an_adult_is_never_served_in_the_name_of_a_child(self, families: Families) -> None:
        async def both(*who: UUID, chooses: bool = False) -> str | None:
            engine = async_engine(url("learniverse_app", families.database))
            chosen, actor = PostgresChosenWorlds(Transactions(engine)), Actor(*who)
            try:
                with nullcontext() if chooses else suppress(NoActiveProfile):
                    await chosen.choose(actor, "harbour")
                if chooses:
                    return None
                return await chosen.of(actor)
            finally:
                await engine.dispose()

        assert asyncio.run(both(families.ana, families.anas, self.leo)) == "harbour"
        for nobody in ((families.ana, families.anas), (families.ana, families.anas, self.zoe)):
            for chooses in (True, False):
                with pytest.raises(NoActiveProfile):
                    asyncio.run(both(*nobody, chooses=chooses))

    def test_no_text_about_a_child_can_enter(self, families: Families) -> None:
        for sentence in ("Leo is slow", "", "a" * 41):
            with pytest.raises(DBAPIError, match="world_check"):
                families.admin(
                    WRITE.replace("'harbour'", ":said"), space=families.anas, child=self.leo, said=sentence
                )

    def test_it_goes_with_the_profile(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        families.admin("DELETE FROM learn.profiles WHERE id = :child", child=self.leo)
        with connect("postgres", families.database).begin() as admin:
            assert admin.execute(READ).all() == []
