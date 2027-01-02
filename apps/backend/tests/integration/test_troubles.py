"""What looked wrong to a child: an adult of their family finds the question, and only they do."""

from dataclasses import replace
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.modules.tutoring.adapters.troubles import PostgresTroubles
from learniverse.modules.tutoring.public import Trouble
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.test_changes import Home
from tests.integration.test_lesson_records import as_adult, read
from tests.integration.test_lessons import another_visit, answer, begin_lesson, now, rows, start
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

KEPT = "SELECT what FROM tutor.troubles ORDER BY turn, what"


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def wish(at: dict[str, Any], what: str, turn: int | None = None) -> dict[str, Any]:
    return {
        "session_id": at["session_id"],
        "turn": turn or at["turn"],
        "what": what,
        "request_id": str(uuid4()),
    }


def report(browser: TestClient, asked: dict[str, Any]) -> tuple[int, Any]:
    said = browser.post("/api/v1/actions/trouble_report", json=asked, headers=SAME_ORIGIN)
    return said.status_code, said.json() if said.is_success else said.json()["code"]


def test_an_adult_finds_the_question_and_the_lesson_does_not_move(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    first = start(browser)
    assert report(browser, wish(first, "words")) == (200, {"kept": True})
    at = answer(browser, first, "first")
    for what, turn in (("judged", 1), ("judged", 1), ("drawing", 2)):
        assert report(browser, wish(at, what, turn)) == (200, {"kept": True})
    assert now(browser) == at
    assert rows(migrated, KEPT) == ["judged", "words", "drawing"]
    another_visit(browser, provider, family, mia)
    assert report(browser, wish(first, "other")) == (409, "question_changed")
    start(browser)
    as_adult(browser, provider)
    [lesson] = read(browser, family, leo)
    asked = at["question"]
    assert lesson["troubles"] == [
        {"turn": 1, "first": 3, "second": 6, "what": "judged"},
        {"turn": 1, "first": 3, "second": 6, "what": "words"},
        {"turn": 2, "first": asked["first"], "second": asked["second"], "what": "drawing"},
    ]
    [other] = read(browser, family, mia)
    assert other["troubles"] == []


def test_an_adult_and_a_stranger_say_nothing(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    asked = {"session_id": str(uuid4()), "turn": 1, "what": "words", "request_id": str(uuid4())}
    assert report(browser, asked) == (409, "no_active_profile")
    enter(browser, family, leo)
    at = start(browser)
    for wrong in ({"what": "I do not like it"}, {"turn": 0}, {"turn": 21}, {"note": "my name is Leo"}):
        assert report(browser, wish(at, "words") | wrong)[0] == 422
    assert report(browser, wish(at, "words", 2)) == (409, "question_changed")
    browser.cookies.clear()
    assert report(browser, wish(at, "words"))[0] == 401
    assert rows(migrated, KEPT) == []


READ = text("SELECT profile_id FROM tutor.troubles")
COPY = """
    INSERT INTO tutor.troubles (workspace_id, profile_id, session_id, turn, what, first_parts, second_parts)
    VALUES (:space, :child, :session, 2, 'words', 3, 6)
"""


class TestTheDatabaseAlone:
    @pytest.fixture
    def home(self, migrated: str) -> Home:
        home = Home(migrated)
        at = begin_lesson(home, home.leo)
        self.session = at["session_id"]
        mine = UUID(self.session)

        async def story(begin: Any, _: Any) -> None:
            # An adult and a brother add nothing, without a word.
            for who in (home.leo, home.mia, replace(home.leo, profile_id=None)):
                await PostgresTroubles(begin).keep(who, mine, Trouble(1, 3, 6, "words"))

        home.use(story)
        return home

    def test_the_child_and_the_adults_of_the_family_read(self, home: Home) -> None:
        found = home.families
        leo = home.leo.profile_id
        assert leo
        for who in ((found.ana, found.anas), (found.ana, found.anas, leo)):
            with found.api(*who) as api:
                assert api.execute(READ).scalars().all() == [leo]
        mia, zoe = home.mia.profile_id, home.zoe.profile_id
        assert mia
        assert zoe
        for other in (
            (),
            (found.ana, found.anas, mia),
            (found.ben, found.bens, zoe),
            (found.ben, found.anas),
        ):
            with found.api(*other) as api:
                assert api.execute(READ).all() == []

    def test_only_the_child_adds_and_to_their_own_lesson(self, home: Home) -> None:
        found = home.families
        asked = {"space": found.anas, "child": home.leo.profile_id, "session": self.session}
        with pytest.raises(DBAPIError, match="row-level security"), found.api(found.ana, found.anas) as ana:
            ana.execute(text(COPY), asked)
        mia = home.mia.profile_id
        assert mia
        with (
            pytest.raises(DBAPIError, match="row-level security"),
            found.api(found.ana, found.anas, mia) as api,
        ):
            api.execute(text(COPY), asked)
        with pytest.raises(DBAPIError, match="foreign key"), found.api(found.ana, found.anas, mia) as api:
            api.execute(text(COPY), asked | {"child": mia})

    @pytest.mark.parametrize(
        "change", ["UPDATE tutor.troubles SET what = 'other'", "DELETE FROM tutor.troubles"]
    )
    def test_what_was_said_is_not_changed(self, home: Home, change: str) -> None:
        found = home.families
        leo = home.leo.profile_id
        assert leo
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            found.api(found.ana, found.anas, leo) as api,
        ):
            api.execute(text(change))

    def test_no_text_of_a_child_can_enter(self, home: Home) -> None:
        with pytest.raises(DBAPIError, match="what_check"):
            home.families.admin("UPDATE tutor.troubles SET what = 'my brother hits me'")

    @pytest.mark.parametrize("turn", [0, 21])
    def test_a_question_that_no_lesson_has(self, home: Home, turn: int) -> None:
        with pytest.raises(DBAPIError, match="turn_check"):
            home.families.admin("UPDATE tutor.troubles SET turn = :turn", turn=turn)

    def test_it_goes_with_the_profile(self, home: Home) -> None:
        home.families.admin("DELETE FROM learn.profiles WHERE id = :child", child=home.leo.profile_id)
        assert home.families.admin("SELECT what FROM tutor.troubles") == []

    def test_the_lesson_of_a_brother_is_not_found_under_another_name(self, home: Home) -> None:
        ana = replace(home.leo, profile_id=None)

        async def story(begin: Any, _: Any) -> list[int]:
            troubles = PostgresTroubles(begin)
            children = [UUID(str(child.profile_id)) for child in (home.leo, home.mia)]
            return [len(await troubles.of_sessions(ana, child, [UUID(self.session)])) for child in children]

        assert home.use(story) == [1, 0]
