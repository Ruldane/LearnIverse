"""A child chooses how they see a lesson. Their brother or sister, and the adult, change nothing."""

import asyncio
from contextlib import nullcontext
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.chosen_views import PostgresChosenViews
from learniverse.modules.learners.public import View, ViewWish
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family
from tests.integration.test_worlds import back_to_the_adult

type Said = tuple[int, object]
NOBODY: Said = (409, "no_active_profile")
USUAL = {"letters": "usual", "one_at_a_time": False, "speed": "usual"}
CALM = {"letters": "largest", "one_at_a_time": True, "speed": "slow"}


def act(browser: TestClient, name: str, asked: dict[str, object], **headers: str) -> Said:
    answer = browser.post(f"/api/v1/actions/{name}", json=asked, headers=headers or SAME_ORIGIN)
    return answer.status_code, answer.json() if answer.is_success else answer.json()["code"]


def choose(browser: TestClient, view: dict[str, object], **headers: str) -> Said:
    return act(browser, "view_choose", {"request_id": str(uuid4()), **view}, **headers)


def kept(browser: TestClient) -> Said:
    return act(browser, "view_get", {})


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def test_a_child_finds_their_view_again_and_can_change(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    assert kept(browser) == (200, USUAL)
    assert choose(browser, CALM) == (200, CALM)
    back_to_the_adult(browser, provider)
    enter(browser, family, mia)
    assert kept(browser) == (200, USUAL)
    back_to_the_adult(browser, provider)
    enter(browser, family, leo)
    assert kept(browser) == (200, CALM)
    for view in (
        {"letters": "large", "one_at_a_time": True, "speed": "slow"},
        {"letters": "large", "one_at_a_time": False, "speed": "slow"},
        {"letters": "large", "one_at_a_time": False, "speed": "quick"},
    ):
        assert choose(browser, view) == (200, view)
        assert kept(browser) == (200, view)


def test_a_page_that_does_not_know_the_speed_leaves_it_as_it_was(browser: TestClient, family: str) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    before = {"letters": "large", "one_at_a_time": False}
    assert choose(browser, before) == (200, {**before, "speed": None})
    assert kept(browser) == (200, {**before, "speed": "usual"})
    choose(browser, CALM)
    choose(browser, before)
    assert kept(browser) == (200, {**before, "speed": "slow"})


def test_nobody_chooses_in_the_place_of_a_child(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    assert (choose(browser, CALM), kept(browser)) == (NOBODY, NOBODY)
    enter(browser, family, leo)
    assert choose(browser, CALM, Origin="http://elsewhere.example")[0] == 403
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert (choose(browser, CALM), kept(browser)) == (NOBODY, NOBODY)
    browser.cookies.clear()
    assert choose(browser, CALM) == (401, "not_signed_in")
    with connect("postgres", migrated).begin() as admin:
        assert admin.execute(text("SELECT 1 FROM learn.chosen_views")).all() == []


@pytest.mark.parametrize(
    "wrong",
    [
        {"letters": "huge", "one_at_a_time": True},
        {"letters": None, "one_at_a_time": True},
        {"letters": "large", "one_at_a_time": "he cannot read"},
        {"letters": "large"},
        {**CALM, "speed": "0.3"},
        {"one_at_a_time": True},
        {**CALM, "profile_id": "1"},
    ],
)
def test_only_what_is_in_the_list_can_be_chosen(
    browser: TestClient, family: str, wrong: dict[str, object]
) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    assert choose(browser, wrong)[0] == 422
    assert kept(browser) == (200, USUAL)


READ = text("SELECT profile_id FROM learn.chosen_views")
WRITE = """
    INSERT INTO learn.chosen_views (workspace_id, profile_id, letters, one_at_a_time, speed)
    VALUES (:space, :child, 'large', true, 'slow')
"""
BEFORE = """
    INSERT INTO learn.chosen_views (workspace_id, profile_id, letters, one_at_a_time)
    VALUES (:space, :child, 'large', true) RETURNING speed
"""
MOVE = "UPDATE learn.chosen_views SET profile_id = :mia"
ERASE = "DELETE FROM learn.chosen_views"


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
        others = ((families.anas, self.mia), (families.bens, self.zoe))
        for space, child in others:
            families.admin(WRITE, space=space, child=child)
        with families.api(families.ana, families.anas, self.leo) as leo:
            assert leo.execute(READ).all() == []
            assert leo.execute(text("UPDATE learn.chosen_views SET letters = 'usual'")).rowcount == 0
        for space, other in others:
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
        calm, wish = View("largest", one_at_a_time=True, speed="slow"), ViewWish("largest", True, "slow")

        async def both(*who: UUID, served: bool) -> None:
            engine = async_engine(url("learniverse_app", families.database))
            chosen, actor = PostgresChosenViews(Transactions(engine)), Actor(*who)
            try:
                with nullcontext() if served else pytest.raises(NoActiveProfile):
                    await chosen.choose(actor, wish)
                with nullcontext() if served else pytest.raises(NoActiveProfile):
                    assert await chosen.of(actor) == calm
            finally:
                await engine.dispose()

        asyncio.run(both(families.ana, families.anas, self.leo, served=True))
        for nobody in ((families.ana, families.anas), (families.ana, families.anas, self.zoe)):
            asyncio.run(both(*nobody, served=False))

    def test_no_text_about_a_child_can_enter(self, families: Families) -> None:
        with pytest.raises(DBAPIError, match="letters_check"):
            families.admin(WRITE.replace("'large'", "'Leo sees badly'"), space=families.anas, child=self.leo)
        with pytest.raises(DBAPIError, match="speed_check"):
            families.admin(WRITE.replace("'slow'", "'Leo is slow'"), space=families.anas, child=self.leo)

    def test_the_previous_release_still_writes(self, families: Families) -> None:
        with families.api(families.ana, families.anas, self.leo) as leo:
            asked = {"space": families.anas, "child": self.leo}
            assert leo.execute(text(BEFORE), asked).scalar_one() == "usual"

    def test_it_goes_with_the_profile(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        families.admin("DELETE FROM learn.profiles WHERE id = :child", child=self.leo)
        with connect("postgres", families.database).begin() as admin:
            assert admin.execute(READ).all() == []
