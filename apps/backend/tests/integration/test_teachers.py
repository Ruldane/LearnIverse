"""A child chooses who helps them to start. Their brother or sister, and the adult, change nothing."""

import asyncio
from contextlib import suppress
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.teachers.adapters.chosen import PostgresChosenTeachers
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

TEACHER = "/api/v1/actions/teacher_choose"


def choose(browser: TestClient, teacher: object, **headers: str) -> tuple[int, str]:
    asked = {"teacher": teacher, "request_id": str(uuid4())}
    answer = browser.post(TEACHER, json=asked, headers=headers or SAME_ORIGIN)
    return answer.status_code, "" if answer.is_success else answer.json()["code"]


def chosen(browser: TestClient) -> list[str] | str:
    said = browser.post("/api/v1/actions/teacher_list", json={"locale": "en"}, headers=SAME_ORIGIN).json()
    return [t["id"] for t in said["teachers"] if t["chosen"]] if "teachers" in said else said["code"]


def back_to_the_adult(browser: TestClient, provider: FakeProvider) -> None:
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    sign_in(browser, provider)


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def test_a_child_finds_their_teacher_again_and_can_change(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    assert chosen(browser) == []
    assert choose(browser, "pico") == (200, "")
    assert choose(browser, "pico") == (200, "")
    back_to_the_adult(browser, provider)
    enter(browser, family, leo)
    assert chosen(browser) == ["pico"]
    assert choose(browser, "bo") == (200, "")
    assert chosen(browser) == ["bo"]


def test_two_children_have_two_teachers(browser: TestClient, provider: FakeProvider, family: str) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    for child, teacher in ((leo, "pico"), (mia, "lina")):
        enter(browser, family, child)
        assert chosen(browser) == []
        assert choose(browser, teacher) == (200, "")
        back_to_the_adult(browser, provider)
    enter(browser, family, leo)
    assert chosen(browser) == ["pico"]


def test_nobody_chooses_in_the_place_of_a_child(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    assert (choose(browser, "pico"), chosen(browser)) == ((409, "no_active_profile"), "no_active_profile")
    enter(browser, family, leo)
    assert choose(browser, "pico", Origin="http://elsewhere.example")[0] == 403
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert (choose(browser, "pico"), chosen(browser)) == ((409, "no_active_profile"), "no_active_profile")
    browser.cookies.clear()
    assert choose(browser, "pico") == (401, "not_signed_in")
    with connect("postgres", migrated).begin() as admin:
        assert admin.execute(text("SELECT 1 FROM learn.chosen_teachers")).all() == []


@pytest.mark.parametrize("wrong", ["somebody", "", None, 3, "Pico"])
def test_only_a_teacher_of_the_list_can_be_chosen(browser: TestClient, family: str, wrong: object) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    assert choose(browser, wrong)[0] == 422
    asked = {"teacher": "bo", "request_id": str(uuid4()), "profile_id": "1"}
    more = browser.post(TEACHER, json=asked, headers=SAME_ORIGIN)
    assert more.status_code == 422
    assert chosen(browser) == []


def test_a_teacher_that_is_gone_counts_as_no_choice(browser: TestClient, family: str, migrated: str) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    choose(browser, "pico")
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE learn.chosen_teachers SET teacher = 'gone'"))
    assert chosen(browser) == []
    assert choose(browser, "lina") == (200, "")
    assert chosen(browser) == ["lina"]


READ = text("SELECT profile_id FROM learn.chosen_teachers")
WRITE = """
    INSERT INTO learn.chosen_teachers (workspace_id, profile_id, teacher) VALUES (:space, :child, 'bo')
"""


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
            assert leo.execute(text("UPDATE learn.chosen_teachers SET teacher = 'lina'")).rowcount == 0
        for space, other in ((families.anas, self.mia), (families.bens, self.zoe)):
            with (
                pytest.raises(DBAPIError, match="row-level security"),
                families.api(families.ana, families.anas, self.leo) as leo,
            ):
                leo.execute(text(WRITE), {"space": space, "child": other})

    def test_an_adult_and_a_stranger_read_nothing(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        with families.api(families.ana, families.anas, self.leo) as leo:
            assert leo.execute(READ).scalars().all() == [self.leo]
        for nobody in ((), (families.ana, families.anas), (families.ben, families.anas, self.leo)):
            with families.api(*nobody) as api:
                assert api.execute(READ).all() == []

    def test_an_adult_is_never_served_in_the_name_of_a_child(self, families: Families) -> None:
        async def both(*who: UUID) -> str | None:
            engine = async_engine(url("learniverse_app", families.database))
            chosen, actor = PostgresChosenTeachers(Transactions(engine)), Actor(*who)
            try:
                with suppress(NoActiveProfile):
                    await chosen.choose(actor, "pico")
                return await chosen.of(actor)
            finally:
                await engine.dispose()

        assert asyncio.run(both(families.ana, families.anas, self.leo)) == "pico"
        for nobody in ((families.ana, families.anas), (families.ana, families.anas, self.zoe)):
            with pytest.raises(NoActiveProfile):
                asyncio.run(both(*nobody))

    def test_no_text_about_a_child_can_enter(self, families: Families) -> None:
        for sentence in ("Leo is slow", "", "a" * 41):
            with pytest.raises(DBAPIError, match="teacher_check"):
                families.admin(
                    WRITE.replace("'bo'", ":said"), space=families.anas, child=self.leo, said=sentence
                )

    def test_it_goes_with_the_profile(self, families: Families) -> None:
        families.admin(WRITE, space=families.anas, child=self.leo)
        families.admin("DELETE FROM learn.profiles WHERE id = :child", child=self.leo)
        with connect("postgres", families.database).begin() as admin:
            assert admin.execute(READ).all() == []
