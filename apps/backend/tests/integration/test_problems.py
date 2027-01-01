"""The answers to a problem stay where the child left them, and nobody else reaches them."""

from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, IntegrityError

from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT, sign_in
from tests.integration.families import Families
from tests.integration.test_briefs import CHALLENGE, write
from tests.integration.test_changes import Home
from tests.integration.test_lesson_records import family
from tests.integration.test_lessons import another_visit, at_once, rows
from tests.integration.test_parity import assistant, by_page
from tests.integration.test_profiles import SAME_ORIGIN, add, enter

__all__ = ["family"]
KEPT = """
    SELECT problem || ' ' || run || '.' || turn || ' ' || question || ' ' || answer || ' ' || observation
    FROM assessment.problem_answers ORDER BY profile_id, problem, run, turn
"""


def get(browser: TestClient, **more: Any) -> dict[str, Any]:
    return by_page(browser, "problem_get", {"locale": "en", **more})


def reply(at: dict[str, Any], answer: int | str) -> dict[str, Any]:
    said = {word: at[word] for word in ("problem", "run", "turn")}
    return said | {"answer": answer, "locale": "en", "request_id": str(uuid4())}


def submit(browser: TestClient, at: dict[str, Any], answer: int | str) -> dict[str, Any]:
    return by_page(browser, "problem_submit", reply(at, answer))


def test_the_place_is_found_again(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    write(browser, f"{family}/{leo}", CHALLENGE)
    write(browser, f"{family}/{mia}", CHALLENGE)
    enter(browser, family, leo)
    at = submit(browser, submit(browser, get(browser), 8), 75)
    assert at["question"]["help"]
    another_visit(browser, provider, family, mia)
    assert get(browser)["turn"] == 1
    another_visit(browser, provider, family, leo)
    assert get(browser) == at
    for answer in (9, 7, "fruit"):
        at = submit(browser, at, answer)
    assert at["state"] == "done"
    submit(browser, get(browser, again=True), "unsure")
    assert rows(migrated, KEPT) == [
        "flour 1.1 portions 8 incorrect",
        "flour 1.2 flour_for_one 75 independent_correct",
        "flour 1.3 portions 9 assisted_correct",
        "flour 1.4 portions_with_fruit 7 independent_correct",
        "flour 1.5 what_stops fruit independent_correct",
        "flour 2.1 portions unsure not_observed",
    ]
    assert rows(migrated, "SELECT DISTINCT by_assistant FROM assessment.problem_answers") == [False]


def test_an_answer_counts_once(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    at = get(browser)
    same = reply(at, 150)
    assert by_page(browser, "problem_submit", same) == by_page(browser, "problem_submit", same)
    assert len(rows(migrated, KEPT)) == 1


def test_one_question_receives_one_answer(migrated: str) -> None:
    home = Home(migrated)
    at = {"problem": "chocolate", "run": 1, "turn": 1}
    said = at_once(home, *((home.leo, "problem_submit", reply(at, number)) for number in range(5)))
    assert said.count("question_changed") == 4
    assert home.families.admin("SELECT observation FROM assessment.problem_answers") == ["incorrect"]


def test_each_problem_has_its_own_runs(browser: TestClient, provider: FakeProvider, family: str) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    assert submit(browser, get(browser), 150)["state"] == "done"
    second = submit(browser, get(browser, again=True), "unsure")
    assert (second["run"], second["turn"]) == (2, 2)
    assert get(browser) == second
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    browser.cookies.clear()
    sign_in(browser, provider)
    write(browser, f"{family}/{leo}", CHALLENGE)
    enter(browser, family, leo)
    assert submit(browser, second, 25)["code"] == "question_changed"
    at = get(browser)
    assert (at["problem"], at["run"], at["turn"], at["last"]) == ("flour", 1, 1, None)
    after = submit(browser, at, 9)
    assert (after["turn"], get(browser)) == (2, after)


def test_both_channels_answer_the_same_problem(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    token = provider.assistant_token()
    at = call(assistant(migrated, provider), token, "problem_get", {"locale": "en"})
    after = call(assistant(migrated, provider), token, "problem_submit", reply(at, "unsure"))
    enter(browser, family, leo)
    assert get(browser) == after
    assert submit(browser, after, 25)["question"]["help"]
    by = "SELECT by_assistant FROM assessment.problem_answers ORDER BY turn"
    assert rows(migrated, by) == [True, False]


def test_an_adult_has_no_problem(browser: TestClient, family: str) -> None:
    assert get(browser)["code"] == "no_active_profile"
    at = {"problem": "chocolate", "run": 1, "turn": 1}
    assert submit(browser, at, 150)["code"] == "no_active_profile"


WRITE = """
    INSERT INTO assessment.problem_answers
        (workspace_id, profile_id, problem, run, turn, question, helped, answer, observation, by_assistant)
    VALUES (:space, :child, 'flour', 1, 1, 'portions', false, :answer, 'incorrect', false)
"""
SEEN = "SELECT profile_id FROM assessment.problem_answers"


class TestTheTableAlone:
    @pytest.fixture
    def families(self, migrated: str) -> Families:
        found = Families(migrated)
        new = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, :alias) RETURNING id"
        self.leo, self.mia, self.zoe = (
            UUID(str(found.admin(new, space=space, alias=alias)[0]))
            for space, alias in ((found.anas, "Leo"), (found.anas, "Mia"), (found.bens, "Zoe"))
        )
        for space, child in ((found.anas, self.leo), (found.anas, self.mia), (found.bens, self.zoe)):
            found.admin(WRITE, space=space, child=child, answer="8")
        return found

    def test_a_child_reads_and_writes_their_own_only(self, families: Families) -> None:
        ana, ben, anas, bens = families.ana, families.ben, families.anas, families.bens
        with families.api(ana, anas, self.leo) as child:
            assert child.execute(text(SEEN)).scalars().all() == [self.leo]
        for nobody in ((), (ana, anas), (ana, bens, self.zoe), (ben, anas, self.leo), (ana, anas, self.zoe)):
            with families.api(*nobody) as api:
                assert api.execute(text(SEEN)).all() == []
        values = {"space": anas, "child": self.mia, "answer": "9"}
        with (
            pytest.raises(DBAPIError, match="row-level security"),
            families.api(ana, anas, self.leo) as child,
        ):
            child.execute(text(WRITE.replace("1, 1", "2, 1")), values)

    @pytest.mark.parametrize(
        "change",
        ["UPDATE assessment.problem_answers SET answer = '9'", "DELETE FROM assessment.problem_answers"],
    )
    def test_an_answer_is_never_changed(self, families: Families, change: str) -> None:
        with (
            pytest.raises(DBAPIError, match="permission denied"),
            families.api(families.ana, families.anas, self.leo) as child,
        ):
            child.execute(text(change))

    @pytest.mark.parametrize("answer", ["I am lost", "9 portions", "-1", "1234567", ""])
    def test_no_text_of_a_child_can_enter(self, families: Families, answer: str) -> None:
        with pytest.raises(IntegrityError, match="check constraint"):
            families.admin(WRITE.replace("1, 1", "2, 1"), space=families.anas, child=self.leo, answer=answer)

    def test_the_answers_go_with_the_child(self, families: Families) -> None:
        families.admin("DELETE FROM learn.profiles WHERE id = :leo", leo=self.leo)
        assert set(families.admin(SEEN)) == {self.mia, self.zoe}
