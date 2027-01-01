"""What an adult said chooses the first problem of a child, who never receives what was said."""

import asyncio
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from learniverse.adapters.postgres.connection import async_engine
from learniverse.adapters.postgres.transactions import Transactions
from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.adapters.starting_paces import PostgresStartingPaces
from learniverse.modules.learners.public import Pace
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.conftest import connect, url
from tests.integration.families import Families
from tests.integration.test_briefs import CHALLENGE, REPAIR, WRITE, write
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

STEADY = {**CHALLENGE, "pace": "steady"}


class Family:
    """An adult who comes back between two children."""

    def __init__(self, browser: TestClient, provider: FakeProvider) -> None:
        self._browser, self._provider = browser, provider
        sign_in(browser, provider)
        self.profiles = open_family(browser)

    def child(self, alias: str) -> str:
        return add(self._browser, self.profiles, alias)

    def say(self, child: str, answers: dict[str, Any], after: str | None = None, **where: str) -> str:
        said = write(self._browser, f"{self.profiles}/{child}", answers, after, **where)
        version: str = said.json()["version"]
        return version

    def erase(self, child: str) -> None:
        address = f"{self.profiles}/{child}/briefs/mathematics"
        assert self._browser.delete(address, headers=SAME_ORIGIN).status_code == 204

    def problem(self, child: str) -> str:
        enter(self._browser, self.profiles, child)
        answer = ask(self._browser)
        self._browser.post(LOGOUT, headers=SAME_ORIGIN)
        sign_in(self._browser, self._provider)
        assert list(answer) == ["statement"], answer
        return answer["statement"]


def ask(browser: TestClient) -> dict[str, str]:
    asked = {"locale": "en"}
    said: dict[str, str] = browser.post(
        "/api/v1/actions/first_activity_get", json=asked, headers=SAME_ORIGIN
    ).json()
    return said


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> Family:
    return Family(browser, provider)


def test_two_children_of_one_family_start_with_two_different_problems(family: Family) -> None:
    leo, mia, noe = (family.child(alias) for alias in ("Leo", "Mia", "Noe"))
    family.say(leo, CHALLENGE)
    family.say(mia, REPAIR)
    assert len({family.problem(child) for child in (leo, mia, noe)}) == 3


def test_the_problem_follows_the_last_answer_for_maths_only(family: Family) -> None:
    leo = family.child("Leo")
    middle = family.problem(leo)
    family.say(leo, CHALLENGE, subject="science")
    assert family.problem(leo) == middle
    version = family.say(leo, CHALLENGE)
    challenge = family.problem(leo)
    assert challenge != middle
    family.say(leo, STEADY, after=version)
    assert family.problem(leo) == middle
    family.say(leo, CHALLENGE, after=family.say(leo, STEADY, after=version))
    assert family.problem(leo) == challenge
    family.erase(leo)
    assert family.problem(leo) == middle


def test_an_adult_or_a_closed_profile_receives_no_problem(
    browser: TestClient, family: Family, migrated: str
) -> None:
    leo = family.child("Leo")
    assert ask(browser)["code"] == "no_active_profile"
    enter(browser, family.profiles, leo)
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert ask(browser)["code"] == "no_active_profile"


PACE = text("SELECT learn.starting_pace('mathematics')")


class TestTheDatabaseAlone:
    @pytest.fixture
    def families(self, migrated: str) -> Families:
        """Every child has an answer, so a missing condition finds one."""
        found = Families(migrated)
        add = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
        self.leo, self.mia, self.zoe = (
            UUID(str(found.admin(add, space=space, alias=alias)[0]))
            for space, alias in ((found.anas, "Leo"), (found.anas, "Mia"), (found.bens, "Zoe"))
        )
        for space, child in ((found.anas, self.leo), (found.anas, self.mia), (found.bens, self.zoe)):
            for subject in ("mathematics", "science"):
                found.admin(WRITE, space=space, child=child, subject=subject, minutes=15)
        for child, pace in ((self.leo, "accelerate"), (self.mia, "rebuild")):
            change = (
                "UPDATE learn.briefs SET pace = :pace WHERE profile_id = :child AND subject = 'mathematics'"
            )
            with found.api(found.ana, found.anas) as adult:
                adult.execute(text(change), {"child": child, "pace": pace})
        return found

    def test_the_function_answers_for_the_child_of_the_session(self, families: Families) -> None:
        ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
        for who, pace in (
            ((ana, anas, self.leo), "accelerate"),
            ((ana, anas, self.mia), "rebuild"),
            ((ben, bens, self.zoe), "steady"),
        ):
            with families.api(*who) as child:
                assert child.execute(PACE).scalar_one() == pace
                # The table stays closed to the same session.
                assert child.execute(text("SELECT pace FROM learn.briefs")).all() == []
        nobodies: list[tuple[UUID, ...]] = [
            (),
            (ana,),
            (ana, anas),
            (ben, anas, self.leo),
            (ana, bens, self.zoe),
            (ana, anas, self.zoe),
        ]
        for nobody in nobodies:
            with families.api(*nobody) as api:
                assert api.execute(PACE).scalar_one() is None

    def test_an_adult_is_never_served_in_the_name_of_a_child(self, families: Families) -> None:
        async def start(*who: UUID) -> Pace | None:
            engine = async_engine(url("learniverse_app", families.database))
            try:
                return await PostgresStartingPaces(Transactions(engine)).of(Actor(*who), "mathematics")
            finally:
                await engine.dispose()

        assert asyncio.run(start(families.ana, families.anas, self.leo)) == "accelerate"
        for nobody in ((families.ana, families.anas), (families.ana, families.anas, self.zoe)):
            with pytest.raises(NoActiveProfile):
                asyncio.run(start(*nobody))

    def test_it_stops_with_the_access_of_the_adult(self, families: Families) -> None:
        families.admin("UPDATE iam.memberships SET revoked_at = now() WHERE user_id = :ana", ana=families.ana)
        with families.api(families.ana, families.anas, self.leo) as child:
            assert child.execute(PACE).scalar_one() is None

    def test_the_owner_of_the_structure_reads_no_family(self, families: Families) -> None:
        """The function runs with this role. Its rules must not open more than the function."""
        with connect("learniverse_owner", families.database).begin() as owner:
            for table in ("learn.briefs", "iam.memberships", "learn.profiles"):
                assert owner.execute(text(f"SELECT 1 FROM {table}")).all() == []
