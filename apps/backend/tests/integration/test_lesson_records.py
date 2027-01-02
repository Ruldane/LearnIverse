"""What an adult reads about the lessons of one child: facts, for their own family, and nothing to change."""

from dataclasses import replace
from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from learniverse.modules.assessment.adapters.given_answers import PostgresGivenAnswers
from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.conftest import connect
from tests.integration.test_changes import Home
from tests.integration.test_explanations import explain
from tests.integration.test_lessons import (
    another_visit,
    answer,
    ask_help,
    at_once,
    begin_lesson,
    reply,
    rows,
    start,
)
from tests.integration.test_parity import assistant, by_page
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

TABLES = ("tutor.sessions", "assessment.attempts", "assessment.explanations")


@pytest.fixture
def family(browser: TestClient, provider: FakeProvider) -> str:
    sign_in(browser, provider)
    return open_family(browser)


def as_adult(browser: TestClient, provider: FakeProvider, subject: str = "subject-1") -> None:
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    browser.cookies.clear()
    sign_in(browser, provider, subject)


def read(browser: TestClient, family: str, child: str) -> Any:
    said = browser.get(f"{family}/{child}/lessons")
    return said.json() if said.status_code == 200 else (said.status_code, said.json()["code"])


def short(lesson: dict[str, Any]) -> list[tuple[Any, ...]]:
    words = ("first", "second", "helped", "answer", "observation", "explanation")
    return [tuple(one[word] for word in words) for one in lesson["answers"]]


def test_an_adult_reads_the_answers_as_they_were_given(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo = add(browser, family, "Leo")
    assert read(browser, family, leo) == []
    enter(browser, family, leo)
    at = answer(browser, start(browser), "second")
    by_page(browser, "explanation_submit", explain(at, "bigger_number"))
    at = answer(browser, at, "first")
    asked = at["question"]
    by_page(browser, "hint_request", ask_help(at))
    answer(browser, at, "unsure")
    as_adult(browser, provider)
    [lesson] = read(browser, family, leo)
    assert set(lesson) == {"started_at", "state", "answers", "troubles"}
    assert lesson["state"] == "asking"
    assert short(lesson) == [
        (3, 6, False, "second", "incorrect", "bigger_number"),
        (3, 6, True, "first", "assisted_correct", None),
        (asked["first"], asked["second"], True, "unsure", "not_observed", None),
    ]
    assert not any(one["by_assistant"] for one in lesson["answers"])


def test_the_last_five_lessons_the_newest_first(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    at = start(browser)
    answers = 0
    while question := at["question"]:
        at = answer(browser, at, "first" if question["first"] < question["second"] else "second")
        answers += 1
    for _ in range(5):
        start(browser)
        rows(migrated, "UPDATE tutor.sessions SET ended_at = now() WHERE ended_at IS NULL RETURNING id")
    as_adult(browser, provider)
    found = read(browser, family, leo)
    assert len(found) == 5
    assert [one["started_at"] for one in found] == sorted((one["started_at"] for one in found), reverse=True)
    # Closed before its end, by another release: it does not wait for an answer.
    assert {one["state"] for one in found} == {"to_see_again"}
    rows(
        migrated,
        "DELETE FROM tutor.sessions s WHERE NOT EXISTS (SELECT FROM assessment.attempts a"
        " WHERE a.session_id = s.id) RETURNING id",
    )
    [first] = read(browser, family, leo)
    assert (first["state"], len(first["answers"])) == ("done", answers)


def test_two_children_are_never_mixed(browser: TestClient, provider: FakeProvider, family: str) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    by_page(browser, "explanation_submit", explain(answer(browser, start(browser), "second"), "guess"))
    another_visit(browser, provider, family, mia)
    answer(browser, start(browser), "first")
    as_adult(browser, provider)
    [of_leo], [of_mia] = read(browser, family, leo), read(browser, family, mia)
    assert short(of_leo) == [(3, 6, False, "second", "incorrect", "guess")]
    assert short(of_mia) == [(3, 6, False, "first", "independent_correct", None)]


def test_a_child_and_another_family_read_nothing(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    start(browser)
    for child in (leo, mia):
        assert read(browser, family, child) == (403, "adult_only")
    as_adult(browser, provider, "subject-2")
    others = open_family(browser)
    for space in (family, others):
        assert read(browser, space, leo) == (404, "no_such_profile")
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    assert read(browser, family, leo) == (401, "not_signed_in")
    as_adult(browser, provider)
    with connect("postgres", migrated).begin() as admin:
        admin.execute(text("UPDATE iam.memberships SET revoked_at = now()"))
    assert read(browser, family, leo) == (404, "no_such_profile")


def test_what_an_application_sent_is_marked(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    enter(browser, family, leo)
    at = answer(browser, start(browser), "second")
    token = provider.assistant_token()
    call(assistant(migrated, provider), token, "explanation_submit", explain(at, "guess"))
    at = call(assistant(migrated, provider), token, "attempt_submit", reply(at, "first"))
    answer(browser, at, "first")
    as_adult(browser, provider)
    [lesson] = read(browser, family, leo)
    assert [one["by_assistant"] for one in lesson["answers"]] == [True, True, False]


class TestTheDatabaseAlone:
    @pytest.fixture
    def home(self, migrated: str) -> Home:
        home = Home(migrated)
        [at] = at_once(home, (home.leo, "attempt_submit", reply(begin_lesson(home, home.leo), "second")))
        at_once(home, (home.leo, "explanation_submit", explain(at, "guess")))
        return home

    @pytest.mark.parametrize("table", TABLES)
    def test_only_an_adult_of_the_family_reads(self, home: Home, table: str) -> None:
        found = home.families
        with found.api(found.ana, found.anas) as ana:
            assert ana.execute(text(f"SELECT profile_id FROM {table}")).scalars().all() == [
                home.leo.profile_id
            ]
        for who in ((), (found.ana,), (found.ben, found.bens), (found.ben, found.anas)):
            with found.api(*who) as api:
                assert api.execute(text(f"SELECT 1 FROM {table}")).all() == []

    def test_an_adult_changes_nothing(self, home: Home) -> None:
        found = home.families
        with found.api(found.ana, found.anas) as ana:
            for change in ("ended_at = now()", "help_turn = 2"):
                assert ana.execute(text(f"UPDATE tutor.sessions SET {change}")).rowcount == 0
            assert ana.execute(text("SELECT 1 FROM tutor.sessions FOR UPDATE")).all() == []
        copies = (
            "INSERT INTO tutor.sessions (workspace_id, profile_id, lesson, lesson_version) "
            "SELECT workspace_id, profile_id, lesson, 2 FROM tutor.sessions",
            "INSERT INTO assessment.attempts SELECT workspace_id, profile_id, session_id, 2, scene, "
            "first_parts, second_parts, helped, 'first', observation, false, now() FROM assessment.attempts",
            "INSERT INTO assessment.explanations SELECT workspace_id, profile_id, session_id, 2, 'slip', "
            "false, now() FROM assessment.explanations",
        )
        for copy in copies:
            with (
                pytest.raises(DBAPIError, match="row-level security"),
                found.api(found.ana, found.anas) as ana,
            ):
                ana.execute(text(copy))

    def test_the_answers_of_a_brother_are_not_found_under_another_name(self, home: Home) -> None:
        [session] = home.families.admin("SELECT id FROM tutor.sessions")
        ana = replace(home.leo, profile_id=None)

        async def story(begin: Any, _: Any) -> list[int]:
            given = PostgresGivenAnswers(begin)
            children = [UUID(str(child.profile_id)) for child in (home.leo, home.mia)]
            return [len(await given.of_sessions(ana, child, [UUID(str(session))])) for child in children]

        assert home.use(story) == [1, 0]
