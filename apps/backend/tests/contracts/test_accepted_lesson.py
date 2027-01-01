"""The five actions of a lesson, when an adult accepted one that a model wrote."""

from dataclasses import replace
from uuid import UUID

import pytest

from learniverse.actions.dispatcher import ActionRefused
from learniverse.modules.labs.public import longer_part
from learniverse.modules.learners.public import Pace
from learniverse.modules.lessons.public import Accepted, checked
from tests.contracts.test_lesson_actions import Lesson
from tests.fakes.lesson import NoDraft
from tests.unit.test_lesson_drafts import GIVEN, IDEA, PAIRS, draft

DRAFT = Accepted(UUID(int=5), "fr", checked(draft(), GIVEN), "claude-opus-5-6")


@pytest.mark.parametrize("pace", [None, "accelerate"])
def test_the_child_does_the_accepted_lesson_from_its_first_question_to_its_end(pace: Pace | None) -> None:
    lesson = Lesson(NoDraft(DRAFT), pace)
    at = lesson.start()
    assert lesson.ask("lesson_get", locale="en")["session"] == at
    asked = []
    while question := at["question"]:
        asked.append({question["first"], question["second"]})
        at = lesson.answer(at, longer_part(question["first"], question["second"]))
        assert at["last"] == "independent_correct"
    assert asked == [set(pair) for pair in (*PAIRS[:3], *PAIRS[5:7])]
    assert at["state"] == "done"


def test_it_comes_with_its_words_and_a_solved_example() -> None:
    at = Lesson(NoDraft(DRAFT)).start()
    assert at["presentation"] == {
        "by_ai": True,
        "language": "fr",
        "objective": "Dire quelle part est la plus grande.",
        "explanations": [IDEA],
        "example": {"first": 5, "second": 11, "longer": "first"},
    }, "no source and no name of a model: they are for the adult"


def test_a_child_is_told_of_an_ai_only_when_one_wrote() -> None:
    at = Lesson(NoDraft(replace(DRAFT, model="fixture/1"))).start()
    assert at["presentation"]["by_ai"] is False


def test_help_and_what_the_child_says_follow_the_same_lesson() -> None:
    lesson = Lesson(NoDraft(DRAFT))
    at = lesson.help(lesson.start())
    assert {at["question"]["first"], at["question"]["second"]} == set(PAIRS[0])
    at = lesson.answer(at, "first")
    wrong = "second" if longer_part(at["question"]["first"], at["question"]["second"]) == "first" else "first"
    at = lesson.explain(lesson.answer(at, wrong), "guess")
    assert at["explanation"] == "guess"
    assert at["presentation"]


def test_a_lesson_that_is_taken_back_stops_at_once_and_the_written_one_comes() -> None:
    drafts = NoDraft(DRAFT)
    lesson = Lesson(drafts)
    at = lesson.start()
    drafts.accepted = None
    assert lesson.ask("lesson_get", locale="en") == {"session": None}
    assert lesson.refusal(at, "first") == "question_changed"
    for asks in (lesson.help, lambda here: lesson.explain(here, "guess")):
        with pytest.raises(ActionRefused, match="question_changed"):
            asks(at)
    after = lesson.start()
    assert after["session_id"] != at["session_id"]
    assert (after["turn"], after["presentation"]) == (1, None)
    assert (after["question"]["first"], after["question"]["second"]) == (3, 6)


def test_an_open_lesson_ends_as_it_began() -> None:
    drafts = NoDraft()
    lesson = Lesson(drafts)
    at = lesson.start()
    drafts.accepted = DRAFT
    assert lesson.start() == at
    assert lesson.answer(at, "first")["presentation"] is None


def test_a_child_says_nothing_about_a_lesson_that_was_taken_back() -> None:
    """After a wrong answer, where the lesson waits for what they say."""
    drafts = NoDraft(DRAFT)
    lesson = Lesson(drafts)
    question = (at := lesson.start())["question"]
    wrong = "second" if longer_part(question["first"], question["second"]) == "first" else "first"
    at = lesson.answer(at, wrong)
    assert at["explanation"] == "waiting"
    drafts.accepted = None
    with pytest.raises(ActionRefused, match="question_changed"):
        lesson.explain(at, "guess")
