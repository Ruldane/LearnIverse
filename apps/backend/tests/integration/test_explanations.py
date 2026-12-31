"""What a child says about how they chose: kept once, with the answer that it explains, and for them only."""

from typing import Any
from uuid import UUID

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import sign_in
from tests.integration.conftest import connect
from tests.integration.test_changes import Home
from tests.integration.test_lessons import (
    another_visit,
    answer,
    ask_help,
    at_once,
    begin_lesson,
    now,
    reply,
    rows,
    start,
)
from tests.integration.test_parity import assistant, by_page
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

SAID = "SELECT explanation FROM assessment.explanations ORDER BY session_id, turn"


def explain(at: dict[str, Any], explanation: str) -> dict[str, Any]:
    return ask_help(at) | {"explanation": explanation}


def test_a_child_finds_what_they_said_after_a_new_sign_in(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    at = answer(browser, start(browser), "second")
    assert at["explanation"] == "waiting"
    another_visit(browser, provider, family, mia)
    start(browser)
    assert by_page(browser, "explanation_submit", explain(at, "guess"))["code"] == "question_changed"
    another_visit(browser, provider, family, leo)
    said = by_page(browser, "explanation_submit", explain(at, "bigger_number"))
    assert said == {**at, "explanation": "bigger_number"}
    another_visit(browser, provider, family, leo)
    assert now(browser) == start(browser) == said
    after = answer(browser, said, "first")
    assert after["explanation"] == "none"
    # Another mistake is another question to the child.
    again = answer(browser, after, "first")
    assert again["explanation"] == now(browser)["explanation"] == "waiting"
    by_page(browser, "explanation_submit", explain(again, "slip"))
    assert now(browser)["explanation"] == "slip"
    assert rows(migrated, SAID) == ["bigger_number", "slip"]


def test_both_channels_keep_the_same_explanation(
    browser: TestClient, provider: FakeProvider, migrated: str
) -> None:
    sign_in(browser, provider)
    family = open_family(browser)
    leo = add(browser, family, "Leo")
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    enter(browser, family, leo)
    token, old = provider.assistant_token(), provider.assistant_token(scope="lesson:read teacher:write")

    def ask(asked: dict[str, Any], token: str = token) -> dict[str, Any]:
        return call(assistant(migrated, provider), token, "explanation_submit", asked)

    at = answer(browser, start(browser), "second")
    wish = explain(at, "slip")
    assert ask(wish, old)["code"] == "missing_scope"
    said = ask(wish)
    assert by_page(browser, "explanation_submit", wish) == said == now(browser)
    for wrong, code in (
        (explain(at, "guess"), "question_changed"),
        (wish | {"explanation": "guess"}, "request_reused"),
        (explain(at, "weak in maths"), "invalid_input"),
    ):
        assert by_page(browser, "explanation_submit", wrong) == ask(wrong)
        assert ask(wrong)["code"] == code
    with connect("postgres", migrated).begin() as admin:
        kept = admin.execute(text("SELECT explanation, by_assistant FROM assessment.explanations")).all()
    assert [tuple(row) for row in kept] == [("slip", True)]


class TestTheDatabaseAlone:
    @pytest.fixture
    def home(self, migrated: str) -> Home:
        return Home(migrated)

    @pytest.fixture
    def wrong(self, home: Home) -> dict[str, Any]:
        [at] = at_once(home, (home.leo, "attempt_submit", reply(begin_lesson(home, home.leo), "second")))
        found: dict[str, Any] = at
        return found

    def test_one_answer_has_one_explanation(self, home: Home, wrong: dict[str, Any]) -> None:
        wishes = [explain(wrong, one) for one in ("guess", "slip", "other", "bigger_number", "guess")]
        said = at_once(home, *((home.leo, "explanation_submit", wish) for wish in wishes))
        assert said.count("question_changed") == 4
        [kept] = home.families.admin(SAID)
        assert [one["explanation"] for one in said if one != "question_changed"] == [kept]

    def test_the_explanations_of_others_do_not_exist(self, home: Home, wrong: dict[str, Any]) -> None:
        at_once(home, (home.leo, "explanation_submit", explain(wrong, "guess")))
        found = home.families
        for who in (
            (),
            (found.ana, found.anas),
            (found.ana, found.anas, home.mia.profile_id),
            (found.ben, found.bens, home.zoe.profile_id),
            (found.ben, found.anas, home.leo.profile_id),
        ):
            with found.api(*who) as api:
                assert api.execute(text("SELECT 1 FROM assessment.explanations")).all() == []

    def test_an_explanation_needs_an_answer_of_the_same_child(
        self, home: Home, wrong: dict[str, Any]
    ) -> None:
        found = home.families
        add_one = """
            INSERT INTO assessment.explanations
                (workspace_id, profile_id, session_id, turn, explanation, by_assistant)
            VALUES (:space, :child, :session, :turn, 'guess', false)
        """
        for child, turn, reason in (
            (home.mia.profile_id, 1, "foreign key"),
            (home.leo.profile_id, 1, "row-level security"),
        ):
            row = {"space": found.anas, "child": child, "turn": turn, "session": UUID(wrong["session_id"])}
            with (
                pytest.raises(DBAPIError, match=reason),
                found.api(found.ana, found.anas, home.mia.profile_id) as mia,
            ):
                mia.execute(text(add_one), row)
        row = {"space": found.anas, "child": home.leo.profile_id, "turn": 2}
        with (
            pytest.raises(DBAPIError, match="foreign key"),
            found.api(found.ana, found.anas, home.leo.profile_id) as leo,
        ):
            leo.execute(text(add_one), row | {"session": UUID(wrong["session_id"])})

    def test_what_was_said_does_not_change(self, home: Home, wrong: dict[str, Any]) -> None:
        at_once(home, (home.leo, "explanation_submit", explain(wrong, "guess")))
        found = home.families
        for change in (
            "UPDATE assessment.explanations SET explanation = 'slip'",
            "DELETE FROM assessment.explanations",
        ):
            with (
                pytest.raises(DBAPIError, match="permission denied"),
                found.api(found.ana, found.anas, home.leo.profile_id) as leo,
            ):
                leo.execute(text(change))

    def test_it_goes_with_the_child(self, home: Home, wrong: dict[str, Any]) -> None:
        at_once(home, (home.leo, "explanation_submit", explain(wrong, "guess")))
        home.families.admin("DELETE FROM learn.profiles WHERE alias = 'Leo'")
        assert home.families.admin(SAID) == []

    def test_an_ended_lesson_takes_no_explanation(self, home: Home, wrong: dict[str, Any]) -> None:
        home.families.admin("UPDATE tutor.sessions SET ended_at = now()")
        said = at_once(home, (home.leo, "explanation_submit", explain(wrong, "guess")))
        assert (said, home.families.admin(SAID)) == (["question_changed"], [])
