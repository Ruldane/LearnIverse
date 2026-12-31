"""The three actions of a lesson, without a database: what they say, and what they never say."""

import asyncio
import re
from typing import Any
from uuid import UUID, uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from tests.fakes.actions import Receipts, Trace
from tests.fakes.catalog import fake_catalog
from tests.fakes.profiles import LEO

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)


class Lesson:
    def __init__(self) -> None:
        self._dispatcher = Dispatcher(fake_catalog(), Trace(), Receipts())

    def ask(self, name: str, scope: str = "practice:use", **asked: Any) -> dict[str, Any]:
        caller = Caller(CHILD, frozenset({scope}), "http")
        return asyncio.run(self._dispatcher.invoke(caller, name, asked)).model_dump(mode="json")

    def start(self, locale: str = "en") -> dict[str, Any]:
        return self.ask("lesson_start", lesson="unit_fractions", locale=locale, request_id=str(uuid4()))

    def answer(self, at: dict[str, Any], side: str, **more: Any) -> dict[str, Any]:
        asked: dict[str, Any] = {
            "session_id": at["session_id"],
            "turn": at["turn"],
            "answer": side,
            "locale": "en",
        }
        return self.ask("attempt_submit", **asked | {"request_id": str(uuid4())} | more)

    def refusal(self, *asked: Any, **more: Any) -> str:
        with pytest.raises(ActionRefused) as refused:
            self.answer(*asked, **more)
        return refused.value.code


def test_a_lesson_from_its_first_question_to_its_end() -> None:
    lesson = Lesson()
    assert lesson.ask("lesson_get", locale="en") == {"session": None}
    at = lesson.start()
    assert (at["turn"], at["state"], at["last"]) == (1, "asking", None)
    assert {key: at["question"][key] for key in ("scene", "first", "second", "help")} == {
        "scene": "strips",
        "first": 3,
        "second": 6,
        "help": "none",
    }
    at = lesson.answer(at, "second")
    assert (at["turn"], at["last"], at["question"]["help"]) == (2, "incorrect", "strips")
    for answer, last in (
        ("first", "assisted_correct"),
        ("second", "independent_correct"),
        ("second", "independent_correct"),
        ("first", "independent_correct"),
        ("second", "independent_correct"),
        ("first", "independent_correct"),
    ):
        at = lesson.answer(at, answer)
        assert at["last"] == last
    assert (at["state"], at["question"], at["turn"]) == ("done", None, 8)
    assert lesson.ask("lesson_get", locale="en") == {"session": at}
    assert lesson.refusal(at, "first") == "question_changed"
    assert lesson.start()["session_id"] != at["session_id"]


def test_a_lesson_that_was_too_hard_says_to_see_it_again() -> None:
    lesson = Lesson()
    at = lesson.start()
    while at["question"]:
        at = lesson.answer(at, "unsure")
        assert at["last"] == "not_observed"
    assert (at["state"], at["turn"]) == ("to_see_again", 11)


def test_starting_twice_stays_in_the_same_session() -> None:
    lesson = Lesson()
    after = lesson.answer(lesson.start(), "first")
    assert lesson.start() == after


def test_an_answer_is_for_one_question_of_one_session() -> None:
    lesson = Lesson()
    at = lesson.start()
    lesson.answer(at, "first")
    assert lesson.refusal(at, "second") == "question_changed"
    assert lesson.refusal(at, "second", turn=3) == "question_changed"
    assert lesson.refusal(at, "second", turn=2, session_id=str(uuid4())) == "question_changed"


@pytest.mark.parametrize(
    "wrong",
    [
        {"answer": "left"},
        {"answer": None},
        {"turn": 0},
        {"turn": "1"},
        {"locale": "de"},
        {"observation": "independent_correct"},
        {"helped": False},
        {"profile_id": "1"},
    ],
    ids=str,
)
def test_nobody_says_that_they_were_right(wrong: dict[str, object]) -> None:
    lesson = Lesson()
    assert lesson.refusal(lesson.start(), "first", **wrong) == "invalid_input"


def test_nothing_says_which_answer_is_right() -> None:
    at = Lesson().start()
    assert set(at) == {"session_id", "lesson", "turn", "state", "last", "question"}
    assert set(at["question"]) == {"scene", "first", "second", "statement", "help"}


def test_both_languages_ask_the_same_question() -> None:
    lesson = Lesson()
    at = lesson.start()
    for answer in ("first", "second", "second", "second", "first"):
        texts = [lesson.ask("lesson_get", locale=locale)["session"]["question"] for locale in ("en", "fr")]
        english, french = (question["statement"] for question in texts)
        assert english != french
        numbers = [str(texts[0][side]) for side in ("first", "second")]
        for text in (english, french):
            assert [number for number in re.findall(r"\d+", text) if number != "1"] == numbers
            assert "{" not in text
        at = lesson.answer(at, answer)


@pytest.mark.parametrize("scope", ["lesson:read", "teacher:write"])
def test_an_older_right_does_not_open_a_lesson(scope: str) -> None:
    for name in ("lesson_get", "lesson_start", "attempt_submit"):
        with pytest.raises(ActionRefused, match="missing_scope"):
            Lesson().ask(name, scope)
