"""`first_activity_get` alone: what the server chooses, and what it never says."""

import asyncio
import re
from typing import get_args
from uuid import UUID

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.bootstrap.catalog import create_catalog
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Pace
from tests.fakes.actions import Receipts, Trace
from tests.fakes.chosen import SameTeacher
from tests.fakes.profiles import LEO, EveryProfile
from tests.fakes.starts import SameStart

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)
PACES: tuple[Pace, ...] = get_args(Pace.__value__)


def ask(said: Pace | None, asked: dict[str, object], scope: str = "lesson:read") -> dict[str, str]:
    dispatcher = Dispatcher(
        create_catalog(EveryProfile(), SameStart(said), SameTeacher()), Trace(), Receipts()
    )
    caller = Caller(CHILD, frozenset({scope}), "http")
    return asyncio.run(dispatcher.invoke(caller, "first_activity_get", asked)).model_dump()


def get(said: Pace | None, locale: str) -> dict[str, str]:
    return ask(said, {"locale": locale})


def refusal(asked: dict[str, object], scope: str = "lesson:read") -> str:
    with pytest.raises(ActionRefused) as refused:
        ask("steady", asked, scope)
    return refused.value.code


@pytest.mark.parametrize("locale", ["en", "fr"])
def test_each_answer_of_an_adult_leads_to_another_problem(locale: str) -> None:
    problems = {get(pace, locale=locale)["statement"] for pace in PACES}
    assert len(problems) == len(PACES) == 3
    assert all(problem.strip() for problem in problems)


def test_without_an_answer_the_problem_is_the_one_in_the_middle() -> None:
    assert get(None, locale="en") == get("steady", locale="en")


@pytest.mark.parametrize("pace", PACES)
def test_both_languages_give_the_same_problem(pace: Pace) -> None:
    english, french = (get(pace, locale=locale)["statement"] for locale in ("en", "fr"))
    assert english != french
    numbers = re.findall(r"\d+", english)
    assert numbers == re.findall(r"\d+", french) != []


@pytest.mark.parametrize("pace", PACES)
def test_nothing_says_why_this_problem(pace: Pace) -> None:
    assert list(get(pace, locale="en")) == ["statement"]


@pytest.mark.parametrize(
    "wrong",
    [
        {},
        {"locale": "de"},
        {"locale": None},
        {"locale": "en", "pace": "steady"},
        {"locale": "en", "profile_id": "1"},
    ],
    ids=str,
)
def test_a_caller_chooses_the_language_and_nothing_else(wrong: dict[str, object]) -> None:
    assert refusal(wrong) == "invalid_input"


def test_reading_a_profile_does_not_give_the_right_to_read_a_lesson() -> None:
    assert refusal({"locale": "en"}, "profile:read") == "missing_scope"
