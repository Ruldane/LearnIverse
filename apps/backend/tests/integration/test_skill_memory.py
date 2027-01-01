"""What an adult reads about a skill of one child, from real answers, moved to other days."""

from typing import Any

from fastapi.testclient import TestClient

from tests.fakes.assistant import call
from tests.fakes.oidc import FakeProvider
from tests.fakes.visitor import LOGOUT
from tests.integration.test_lesson_records import as_adult, family
from tests.integration.test_lessons import answer, reply, rows, start
from tests.integration.test_parity import assistant
from tests.integration.test_profiles import SAME_ORIGIN, add, enter, open_family

__all__ = ["family"]

MOVE = """
    UPDATE tutor.sessions SET started_at = started_at - make_interval(days => {days}),
        ended_at = ended_at - make_interval(days => {days})
    WHERE ended_at IS NOT NULL RETURNING id
"""
EMPTY = """
    INSERT INTO tutor.sessions (workspace_id, profile_id, lesson, lesson_version, started_at, ended_at)
    SELECT workspace_id, id, 'unit_fractions', 1, now() + interval '{when}', now() + interval '{when}'
    FROM learn.profiles, generate_series(1, {many}) WHERE id = '{child}' RETURNING id
"""
TODAY = "SELECT (now() AT TIME ZONE 'UTC')::date + {days}"


def read(browser: TestClient, family: str, child: str) -> Any:
    said = browser.get(f"{family}/{child}/skills")
    return said.json() if said.status_code == 200 else (said.status_code, said.json()["code"])


def finish(browser: TestClient, *, right: bool = True) -> None:
    at = start(browser)
    while question := at["question"]:
        longer = "first" if question["first"] < question["second"] else "second"
        at = answer(browser, at, longer if right else "unsure")


def day(migrated: str, days: int) -> str:
    [found] = rows(migrated, TODAY.format(days=days))
    return str(found)


def test_found_again_after_some_days(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    assert read(browser, family, leo) == []
    enter(browser, family, leo)
    finish(browser)
    finish(browser)
    rows(migrated, MOVE.format(days=3))
    finish(browser)
    start(browser)
    as_adult(browser, provider)
    assert read(browser, family, leo) == [
        {
            "skill": "compare_unit_fractions",
            "state": "still_there",
            "days": 2,
            "again_on": day(migrated, 7),
        }
    ]
    assert read(browser, family, mia) == [], "never the one of a brother or a sister"


def test_the_order_is_the_one_of_the_days(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    finish(browser)
    rows(migrated, MOVE.format(days=3))
    finish(browser, right=False)
    as_adult(browser, provider)
    [skill] = read(browser, family, leo)
    assert (skill["state"], skill["days"], skill["again_on"]) == ("to_see_again", 0, day(migrated, 1))


def test_what_an_application_or_another_release_ended_changes_nothing(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    assert browser.put(f"{family}/{leo}/assistant", headers=SAME_ORIGIN).status_code == 204
    enter(browser, family, leo)
    at = start(browser)
    at = call(assistant(migrated, provider), provider.assistant_token(), "attempt_submit", reply(at, "first"))
    while question := at["question"]:
        at = answer(browser, at, "first" if question["first"] < question["second"] else "second")
    answer(browser, start(browser), "first")
    rows(migrated, "UPDATE tutor.sessions SET ended_at = now() WHERE ended_at IS NULL RETURNING id")
    as_adult(browser, provider)
    assert read(browser, family, leo) == []


def test_the_last_fifty_of_this_child_are_read_and_an_open_one_takes_no_place(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    finish(browser)
    start(browser)
    for child, many, when in ((leo, 49, "1 hour"), (leo, 50, "-1 year"), (mia, 50, "1 hour")):
        rows(migrated, EMPTY.format(child=child, many=many, when=when))
    as_adult(browser, provider)
    assert [skill["days"] for skill in read(browser, family, leo)] == [1]
    rows(migrated, EMPTY.format(child=leo, many=1, when="1 hour"))
    assert read(browser, family, leo) == []


def test_a_lesson_counts_on_the_day_it_ended(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    finish(browser)
    rows(migrated, "UPDATE tutor.sessions SET started_at = started_at - interval '9 days' RETURNING id")
    as_adult(browser, provider)
    assert [skill["again_on"] for skill in read(browser, family, leo)] == [day(migrated, 2)]


def test_a_child_another_family_and_nobody_read_nothing(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    finish(browser)
    assert read(browser, family, leo) == (403, "adult_only")
    as_adult(browser, provider, "subject-2")
    for space in (family, open_family(browser)):
        assert read(browser, space, leo) == (404, "no_such_profile")
    browser.post(LOGOUT, headers=SAME_ORIGIN)
    assert read(browser, family, leo) == (401, "not_signed_in")
