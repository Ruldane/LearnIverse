"""What an adult reads about today is what the child gets, and the child reads no reason."""

from datetime import date, timedelta
from typing import Any
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.integration.families import Families
from tests.integration.test_briefs import CHALLENGE, REPAIR, write
from tests.integration.test_lesson_records import as_adult, family
from tests.integration.test_lesson_start import scene
from tests.integration.test_lessons import another_visit, rows, start
from tests.integration.test_parity import assistant, by_page
from tests.integration.test_problems import WRITE, get, reply, submit
from tests.integration.test_profiles import SAME_ORIGIN, add, enter
from tests.integration.test_skill_memory import MOVE, day, finish

__all__ = ["family"]
STEADY = {**CHALLENGE, "pace": "steady"}
OVER = {**CHALLENGE, "until": str(date.today() - timedelta(days=3))}


def read(browser: TestClient, family: str, child: str, what: str = "today") -> Any:
    said = browser.get(f"{family}/{child}/{what}", params={"locale": "en"} if what == "problems" else {})
    return said.json() if said.status_code == 200 else (said.status_code, said.json()["code"])


@pytest.mark.parametrize(
    ("written", "pace", "because"),
    [
        (None, None, "usual"),
        (REPAIR, "rebuild", "said"),
        (STEADY, "steady", "said"),
        (CHALLENGE, "accelerate", "said"),
        ({**CHALLENGE, "paused": True}, None, "usual"),
        (OVER, None, "usual"),
    ],
)
def test_the_adult_reads_what_the_child_gets(
    browser: TestClient, family: str, written: dict[str, Any] | None, pace: str | None, because: str
) -> None:
    leo = add(browser, family, "Leo")
    if written:
        write(browser, f"{family}/{leo}", written)
    write(browser, f"{family}/{leo}", CHALLENGE, subject="science")
    today = read(browser, family, leo)
    assert (today["pace"], today["because"], today["waiting"]) == (pace, because, False)
    enter(browser, family, leo)
    child = by_page(browser, "today_get", {})
    assert child == {"lesson": today["lesson"], "waiting": False, "again_on": None}
    assert get(browser)["problem"] == today["problem"]
    assert scene(start(browser)) == today["lesson"]


def test_days_and_a_stop_decide_too(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    finish(browser)
    rows(migrated, MOVE.format(days=3))
    finish(browser)
    assert by_page(browser, "today_get", {})["again_on"] == day(migrated, 7)
    as_adult(browser, provider)
    found = read(browser, family, leo)
    assert (found["lesson"], found["because"], found["pace"]) == ("pizzas", "found_again", None)
    assert read(browser, family, mia)["because"] == "usual", "never the days of a brother or a sister"
    write(browser, f"{family}/{leo}", CHALLENGE)
    enter(browser, family, leo)
    finish(browser, right=False)
    start(browser)
    as_adult(browser, provider)
    stopped = read(browser, family, leo)
    assert (stopped["lesson"], stopped["because"], stopped["waiting"]) == ("strips", "stopped", True)
    assert (stopped["pace"], stopped["problem"]) == ("accelerate", "flour"), "the problem follows the adult"


def test_a_lesson_of_a_later_release_does_not_wait(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    start(browser)
    assert by_page(browser, "today_get", {})["waiting"]
    rows(migrated, "UPDATE tutor.sessions SET lesson = 'later' RETURNING id")
    assert not by_page(browser, "today_get", {})["waiting"]
    as_adult(browser, provider)
    assert not read(browser, family, leo)["waiting"]


def test_an_adult_reads_the_answers_to_the_problem(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    for child in (leo, mia):
        # The same problem and the same run: only the child tells them apart.
        write(browser, f"{family}/{child}", CHALLENGE)
        assert read(browser, family, child, "problems") == []
    enter(browser, family, leo)
    at = get(browser)
    for said in (8, "unsure", 9, 7, "fruit"):
        at = submit(browser, at, said)
    submit(browser, get(browser, again=True), 8)
    another_visit(browser, provider, family, mia)
    at = get(browser)
    for said in (150, 300, "unsure"):
        at = submit(browser, at, said)
    as_adult(browser, provider)
    again, first = read(browser, family, leo, "problems")
    assert (again["state"], len(again["answers"]), first["state"]) == ("asking", 1, "done")
    assert first["answers"][0]["statement"].startswith("A recipe for 4 people uses 300 g of flour.")
    assert [(one["said"], one["helped"], one["observation"]) for one in first["answers"]] == [
        ("8", False, "incorrect"),
        (None, False, "not_observed"),
        ("9", True, "assisted_correct"),
        ("7", False, "independent_correct"),
        ("There is not enough fruit", False, "independent_correct"),
    ]
    assert first["answers"][1]["ask"] == "How many grams of flour for one person?"
    assert not any(one["by_assistant"] for one in first["answers"])
    [of_mia] = read(browser, family, mia, "problems")
    assert [one["said"] for one in of_mia["answers"]] == ["150", "300", None]
    assert of_mia["state"] == "to_see_again"


def test_five_runs_at_most_and_nothing_from_another_release(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    for _ in range(6):
        submit(browser, get(browser, again=True), 150)
    rows(
        migrated,
        "INSERT INTO assessment.problem_answers (workspace_id, profile_id, problem, run, turn, question,"
        " helped, answer, observation, by_assistant) SELECT workspace_id, profile_id, one.problem, 9, 1,"
        " one.question, false, '1', 'incorrect', false FROM assessment.problem_answers,"
        " (VALUES ('later', 'portions'), ('flour', 'later')) AS one (problem, question)"
        f" WHERE run = 6 AND profile_id = '{leo}' RETURNING turn",
    )
    rows(
        migrated,
        "INSERT INTO assessment.problem_answers (workspace_id, profile_id, problem, run, turn, question,"
        " helped, answer, observation, by_assistant) SELECT workspace_id, id, 'chocolate', run, 1,"
        " 'six_people', false, '1', 'incorrect', false FROM learn.profiles, generate_series(11, 15) AS run"
        f" WHERE id = '{mia}' RETURNING turn",
    )
    as_adult(browser, provider)
    found = read(browser, family, leo, "problems")
    assert [one["answers"][0]["said"] for one in found] == ["150"] * len(found)
    assert 3 <= len(found) <= 5
    assert [one["started_at"] for one in found] == sorted((one["started_at"] for one in found), reverse=True)


def test_nobody_else_reads_it(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    enter(browser, family, leo)
    for what in ("today", "problems"):
        assert read(browser, family, leo, what)[0] == 403, "not the child"
    as_adult(browser, provider)
    refused = browser.post("/api/v1/actions/today_get", json={}, headers=SAME_ORIGIN)
    assert refused.json()["code"] == "no_active_profile", "an adult has no lesson of their own"
    as_adult(browser, provider, "subject-2")
    for what in ("today", "problems"):
        assert read(browser, family, leo, what)[0] == 404, "not another family"
    told = call(assistant(migrated, provider), provider.assistant_token(), "today_get", {})
    assert told == {"lesson": "strips", "waiting": False, "again_on": None}
    at = call(assistant(migrated, provider), provider.assistant_token(), "problem_get", {"locale": "en"})
    sent = reply(at, 150)
    call(assistant(migrated, provider), provider.assistant_token(), "problem_submit", sent)
    as_adult(browser, provider)
    [run] = read(browser, family, leo, "problems")
    assert [one["by_assistant"] for one in run["answers"]] == [True]


def test_an_adult_reads_and_never_writes(migrated: str) -> None:
    families = Families(migrated)
    new = "INSERT INTO learn.profiles (workspace_id, alias) VALUES (:space, 'Leo') RETURNING id"
    leo = UUID(str(families.admin(new, space=families.anas)[0]))
    families.admin(WRITE, space=families.anas, child=leo, answer="8")
    seen = text("SELECT profile_id FROM assessment.problem_answers")
    with families.api(families.ana, families.anas) as adult:
        assert adult.execute(seen).scalars().all() == [leo]
    for nobody in (
        (families.ben, families.anas),
        (families.ana, families.bens),
        (families.ana, families.anas, uuid4()),
    ):
        with families.api(*nobody) as api:
            assert api.execute(seen).all() == []
    values = {"space": families.anas, "child": leo, "answer": "9"}
    with (
        pytest.raises(DBAPIError, match="row-level security"),
        families.api(families.ana, families.anas) as adult,
    ):
        adult.execute(text(WRITE.replace("1, 1", "2, 1")), values)
