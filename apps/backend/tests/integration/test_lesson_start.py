"""Where a real lesson starts, from what an adult wrote and from real days."""

import json
from typing import Any

from fastapi.testclient import TestClient

from tests.fakes.oidc import FakeProvider
from tests.integration.test_briefs import CHALLENGE, REPAIR, write
from tests.integration.test_lesson_records import as_adult, family
from tests.integration.test_lessons import another_visit, answer, ask_help, now, rows, start
from tests.integration.test_parity import by_page
from tests.integration.test_profiles import add, enter
from tests.integration.test_skill_memory import MOVE, day, finish

__all__ = ["family"]


def scene(at: dict[str, Any]) -> str:
    return str(at["question"]["scene"])


def test_a_challenge_starts_in_pizzas_for_this_child_and_this_subject_only(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo, mia, zoe = (add(browser, family, name) for name in ("Leo", "Mia", "Zoe"))
    write(browser, f"{family}/{leo}", CHALLENGE)
    write(browser, f"{family}/{mia}", REPAIR)
    write(browser, f"{family}/{zoe}", CHALLENGE, subject="foreign_language")
    enter(browser, family, leo)
    at = start(browser)
    assert scene(at) == "pizzas"
    assert not [word for word in ("accelerate", "pace", "path", "in_pizzas") if word in json.dumps(at)]
    for child in (mia, zoe):
        another_visit(browser, provider, family, child)
        assert scene(start(browser)) == "strips"


def test_each_answer_stays_on_the_path_of_its_lesson(browser: TestClient, family: str, migrated: str) -> None:
    leo = add(browser, family, "Leo")
    write(browser, f"{family}/{leo}", CHALLENGE)
    enter(browser, family, leo)
    at = answer(browser, start(browser), "first")
    assert [at["question"][word] for word in ("scene", "first", "second")] == ["pizzas", 10, 3]
    helped = by_page(browser, "hint_request", ask_help(at))
    assert (helped["question"]["first"], helped["question"]["help"]) == (10, "strips")
    answer(browser, at, "second")
    kept = "first_parts || ' ' || second_parts || ' ' || observation"
    assert rows(migrated, f"SELECT {kept} FROM assessment.attempts ORDER BY turn") == [
        "4 9 independent_correct",
        "10 3 assisted_correct",
    ]


def test_a_change_of_the_adult_counts_for_the_next_lesson(
    browser: TestClient, provider: FakeProvider, family: str
) -> None:
    leo = add(browser, family, "Leo")
    enter(browser, family, leo)
    at = answer(browser, start(browser), "first")
    as_adult(browser, provider)
    write(browser, f"{family}/{leo}", CHALLENGE)
    enter(browser, family, leo)
    assert now(browser) == start(browser) == at
    assert scene(at) == "strips"
    finish(browser)
    assert scene(start(browser)) == "pizzas"


def test_found_again_on_another_day_starts_in_pizzas_and_a_stop_goes_back_to_strips(
    browser: TestClient, provider: FakeProvider, family: str, migrated: str
) -> None:
    leo, mia = add(browser, family, "Leo"), add(browser, family, "Mia")
    enter(browser, family, leo)
    finish(browser)
    assert now(browser)["again_on"] == day(migrated, 2)
    assert scene(start(browser)) == "strips"
    finish(browser)
    rows(migrated, MOVE.format(days=3))
    finish(browser)
    assert now(browser)["again_on"] == day(migrated, 7)
    at = start(browser)
    assert (scene(at), at["again_on"]) == ("pizzas", None)
    finish(browser, right=False)
    assert now(browser)["again_on"] == day(migrated, 1)
    assert scene(start(browser)) == "strips"
    another_visit(browser, provider, family, mia)
    assert scene(start(browser)) == "strips", "never the days of a brother or a sister"


def test_a_path_that_this_release_does_not_know_ends(browser: TestClient, family: str, migrated: str) -> None:
    enter(browser, family, add(browser, family, "Leo"))
    before = start(browser)
    rows(migrated, "UPDATE tutor.sessions SET lesson = 'from_tomorrow' RETURNING id")
    assert now(browser) is None
    at = start(browser)
    assert at["session_id"] != before["session_id"]
    assert scene(at) == "strips"
