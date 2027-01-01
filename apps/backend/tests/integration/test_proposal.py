"""The application proposes, and only an adult changes what they wrote."""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.integration.test_brief_times import read as brief
from tests.integration.test_briefs import CHALLENGE, REPAIR, write
from tests.integration.test_lesson_records import as_adult, family
from tests.integration.test_lessons import rows
from tests.integration.test_parity import by_page
from tests.integration.test_profiles import add, enter
from tests.integration.test_skill_memory import MOVE, day, finish
from tests.integration.test_used_today import STEADY, read

__all__ = ["family"]
WRITTEN_BEFORE = """
    UPDATE learn.briefs SET version = uuidv7(make_interval(days => -{days})) RETURNING version
"""


def days_pass(migrated: str, days: int) -> None:
    rows(migrated, MOVE.format(days=days))


def written(migrated: str, days: int) -> None:
    rows(migrated, WRITTEN_BEFORE.format(days=days))


def practise(browser: TestClient, migrated: str, *, right: bool, wait: int = 2) -> None:
    """Twice: some days ago and today."""
    finish(browser, right=right)
    days_pass(migrated, wait)
    finish(browser, right=right)


@pytest.mark.parametrize(
    ("said", "right", "because", "lesson"),
    [(REPAIR, True, "found_again", "pizzas"), (CHALLENGE, False, "stopped", "strips")],
)
def test_an_adult_reads_the_facts_and_decides(
    browser: TestClient,
    provider: FakeProvider,
    family: str,
    migrated: str,
    said: dict[str, Any],
    right: bool,
    because: str,
    lesson: str,
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    for child in (leo, mia):
        write(browser, f"{family}/{child}", said)
        write(browser, f"{family}/{child}", said, subject="science")
    written(migrated, 5)
    enter(browser, family, leo)
    practise(browser, migrated, right=right)
    assert set(by_page(browser, "today_get", {})) == {"lesson", "waiting", "again_on"}
    as_adult(browser, provider)
    before = read(browser, family, leo)
    assert before["proposal"] == {
        "pace": "steady",
        "because": because,
        "days": 2,
        "since": day(migrated, -5),
        "problem": "chocolate",
        "lesson": lesson,
    }
    assert read(browser, family, mia)["proposal"] is None, "never the days of a brother or a sister"
    now = brief(browser, f"{family}/{leo}")
    assert now["pace"] == said["pace"], "reading changes nothing"
    write(browser, f"{family}/{leo}", STEADY, after=now["version"])
    after = read(browser, family, leo)
    assert (after["problem"], after["lesson"], after["proposal"]) == ("chocolate", lesson, None)
    assert [one["pace"] for one in brief(browser, f"{family}/{leo}")["before"]] == [said["pace"]]
    assert brief(browser, f"{family}/{leo}", "science")["pace"] == said["pace"]


def test_keeping_what_is_written_is_an_answer(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo = add(browser, family, "Leo")
    write(browser, f"{family}/{leo}", REPAIR)
    written(migrated, 5)
    enter(browser, family, leo)
    practise(browser, migrated, right=True)
    as_adult(browser, provider)
    assert read(browser, family, leo)["proposal"]
    now = brief(browser, f"{family}/{leo}")
    kept = write(browser, f"{family}/{leo}", REPAIR, after=now["version"]).json()
    assert (kept["pace"], kept["before"]) == ("rebuild", [])
    assert kept["version"] != now["version"]
    assert read(browser, family, leo)["proposal"] is None
    # New days can say it again, and only the new ones are told.
    days_pass(migrated, 9)
    written(migrated, 9)
    enter(browser, family, leo)
    practise(browser, migrated, right=True)
    days_pass(migrated, 1)
    as_adult(browser, provider)
    again = read(browser, family, leo)["proposal"]
    assert (again["days"], again["since"]) == (2, day(migrated, -9))


@pytest.mark.parametrize("changed", [{"paused": True}, {"until": "2026-01-01"}])
def test_what_does_not_count_gets_no_proposal(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str, changed: dict[str, Any]
) -> None:
    leo = add(browser, family, "Leo")
    write(browser, f"{family}/{leo}", {**REPAIR, **changed})
    written(migrated, 5)
    enter(browser, family, leo)
    practise(browser, migrated, right=True)
    as_adult(browser, provider)
    assert read(browser, family, leo)["proposal"] is None
