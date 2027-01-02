"""The three actions of a lesson, without a database: what they say, and what they never say."""

import asyncio
import json
import re
from typing import Any
from uuid import UUID, uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Pace
from learniverse.modules.lessons.public import AcceptedLessons
from learniverse.modules.tutoring.actions.state import LessonState
from tests.fakes.actions import Receipts, Trace
from tests.fakes.catalog import fake_catalog
from tests.fakes.profiles import LEO
from tests.fakes.starts import SameStart

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)


class Lesson:
    def __init__(self, accepted: AcceptedLessons | None = None, pace: Pace | None = None) -> None:
        catalog = fake_catalog(accepted=accepted, paces=SameStart(pace))
        self._dispatcher = Dispatcher(catalog, Trace(), Receipts())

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

    def help(self, at: dict[str, Any], **more: Any) -> dict[str, Any]:
        asked = {"session_id": at["session_id"], "turn": at["turn"], "locale": "en"}
        return self.ask("hint_request", **asked | {"request_id": str(uuid4())} | more)

    def explain(self, at: dict[str, Any], explanation: str, **more: Any) -> dict[str, Any]:
        asked = {"session_id": at["session_id"], "turn": at["turn"], "explanation": explanation}
        return self.ask("explanation_submit", **asked | {"locale": "en", "request_id": str(uuid4())} | more)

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


def test_it_counts_the_questions_that_were_found_with_help_or_without() -> None:
    lesson = Lesson()
    at = lesson.start()
    assert at["found"] == 0
    counted = []
    for answer in ("second", "first", "unsure", "second", "second"):
        at = lesson.answer(at, answer)
        counted.append((at["last"], at["found"]))
    assert counted == [
        ("incorrect", 0),
        ("assisted_correct", 1),
        ("not_observed", 1),
        ("assisted_correct", 2),
        ("independent_correct", 3),
    ]
    assert lesson.help(at)["found"] == 3
    assert lesson.ask("lesson_get", locale="en")["session"]["found"] == 3


def test_a_lesson_that_was_too_hard_says_to_see_it_again() -> None:
    lesson = Lesson()
    at = lesson.start()
    while at["question"]:
        at = lesson.answer(at, "unsure")
        assert at["last"] == "not_observed"
    assert (at["state"], at["turn"]) == ("to_see_again", 11)


def test_help_before_an_answer_costs_nothing_and_stays() -> None:
    lesson = Lesson()
    at = lesson.start()
    helped = lesson.help(at)
    question = {**at["question"], "help": "strips", "help_asked": True}
    assert helped == {**at, "question": question}
    assert lesson.help(at) == lesson.start() == helped
    assert lesson.ask("lesson_get", locale="en") == {"session": helped}
    after = lesson.answer(helped, "first")
    assert (after["turn"], after["last"]) == (2, "assisted_correct")
    assert (after["question"]["help"], after["question"]["help_asked"]) == ("none", False)
    assert after["question"]["statement"] != at["question"]["statement"]


def test_a_mistake_after_help_shows_the_strips_once_more() -> None:
    lesson = Lesson()
    at = lesson.start()
    after = lesson.answer(lesson.help(at), "second")
    assert after["last"] == "incorrect"
    assert after["question"] == {**at["question"], "help": "strips"}
    assert after["explanation"] == "waiting"
    assert lesson.help(after) == after
    assert lesson.answer(after, "first")["question"]["help"] == "none"


def test_help_is_for_the_question_that_waits() -> None:
    lesson = Lesson()
    at = lesson.start()
    after = lesson.answer(at, "first")
    for wrong in ({}, {"turn": 3}, {"turn": 2, "session_id": str(uuid4())}):
        with pytest.raises(ActionRefused, match="question_changed"):
            lesson.help(at, **wrong)
    assert lesson.start() == after
    while after["question"]:
        after = lesson.answer(after, "unsure")
    with pytest.raises(ActionRefused, match="question_changed"):
        lesson.help(after)


def test_an_answer_that_was_kept_by_the_previous_release_can_be_given_again() -> None:
    said = Lesson().start()
    del said["question"]["help_asked"], said["explanation"], said["found"]
    kept = LessonState.model_validate_json(json.dumps(said))
    assert kept.question
    assert kept.question.help_asked is False
    assert kept.explanation == "none"


@pytest.mark.parametrize("said", ["bigger_number", "guess", "slip", "other"])
def test_an_explanation_changes_nothing_else(said: str) -> None:
    lesson = Lesson()
    at = lesson.answer(lesson.start(), "second")
    assert at["explanation"] == "waiting"
    explained = lesson.explain(at, said)
    assert explained == {**at, "explanation": said}
    assert lesson.ask("lesson_get", locale="en") == {"session": explained}
    assert lesson.help(at) == explained
    with pytest.raises(ActionRefused, match="question_changed"):
        lesson.explain(at, "guess")
    silent = Lesson()
    other = silent.answer(silent.answer(silent.start(), "second"), "first")
    after = lesson.answer(explained, "first")
    assert after == {**other, "session_id": at["session_id"]}
    assert after["explanation"] == "none"


def test_only_a_wrong_answer_that_comes_back_is_explained() -> None:
    lesson = Lesson()
    states = [lesson.start()]
    # Did not know, wrong again with the strips, help asked for the next one, right with it, right alone.
    states.append(lesson.answer(states[-1], "unsure"))
    states.append(lesson.answer(states[-1], "second"))
    states.append(lesson.help(states[-1]))
    states.append(lesson.answer(states[-1], "second"))
    states.append(lesson.answer(states[-1], "second"))
    assert [state["last"] for state in states] == [
        None,
        "not_observed",
        "incorrect",
        "incorrect",
        "assisted_correct",
        "independent_correct",
    ]
    for state in states:
        assert state["explanation"] == "none"
    with pytest.raises(ActionRefused, match="question_changed"):
        lesson.explain(states[-1], "guess")
    fresh = Lesson()
    for at in (first := fresh.start(), fresh.answer(first, "unsure")):
        with pytest.raises(ActionRefused, match="question_changed"):
            fresh.explain(at, "guess")


def test_an_explanation_is_one_of_four_words_for_one_answer() -> None:
    lesson = Lesson()
    at = lesson.answer(lesson.start(), "second")
    for wrong in ("waiting", "none", "", "Leo is bad at maths"):
        with pytest.raises(ActionRefused, match="invalid_input"):
            lesson.explain(at, wrong)
    for more in ({"turn": 1}, {"turn": 3}, {"session_id": str(uuid4())}):
        with pytest.raises(ActionRefused, match="question_changed"):
            lesson.explain(at, "guess", **more)
    assert lesson.start() == at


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


def test_an_application_is_told_to_say_who_reads() -> None:
    told = {action.name for action in fake_catalog() if "adults of the family can read" in action.summary}
    assert told == {"lesson_start", "explanation_submit", "problem_get"}


def test_nothing_says_which_answer_is_right() -> None:
    at = Lesson().start()
    words = {"session_id", "lesson", "turn", "state", "last", "question", "explanation", "presentation"}
    assert set(at) == words | {"again_on", "found"}
    assert at["found"] == 0, "what is behind, never what waits"
    assert at["again_on"] is None, "only at the end"
    assert at["presentation"] is None, "the written lesson"
    assert set(at["question"]) == {"scene", "first", "second", "statement", "help", "help_asked"}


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
    for name in ("lesson_get", "lesson_start", "attempt_submit", "hint_request", "explanation_submit"):
        with pytest.raises(ActionRefused, match="missing_scope"):
            Lesson().ask(name, scope)
