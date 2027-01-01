"""`problem_get` and `problem_submit`, without a database: the path, and what is never said."""

import asyncio
import re
from typing import Any, get_args
from uuid import UUID, uuid4

import pytest

from learniverse.actions.dispatcher import ActionRefused, Caller, Dispatcher
from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Pace
from tests.fakes.actions import Receipts, Trace
from tests.fakes.catalog import fake_catalog
from tests.fakes.profiles import LEO
from tests.fakes.starts import SameStart

CHILD = Actor(UUID(int=8), UUID(int=9), LEO.id)
PACES: tuple[Pace, ...] = get_args(Pace.__value__)
# What each question expects, in order, and the smaller one that comes after a difficulty.
RIGHT: dict[Pace, list[tuple[Any, Any]]] = {
    "rebuild": [(3, 8), ("divide", None), (150, 25)],
    "steady": [(150, 25)],
    "accelerate": [(9, 75), (7, None), ("fruit", None)],
}


class Problem:
    def __init__(self, pace: Pace | None) -> None:
        self.start = SameStart(pace)
        self._dispatcher = Dispatcher(fake_catalog(paces=self.start), Trace(), Receipts())

    def ask(self, name: str, scope: str = "practice:use", **asked: Any) -> dict[str, Any]:
        caller = Caller(CHILD, frozenset({scope}), "http")
        return asyncio.run(self._dispatcher.invoke(caller, name, asked)).model_dump(mode="json")

    def get(self, **more: Any) -> dict[str, Any]:
        return self.ask("problem_get", **{"locale": "en"} | more)

    def answer(self, at: dict[str, Any], answer: Any, **more: Any) -> dict[str, Any]:
        asked = {word: at[word] for word in ("problem", "run", "turn")} | {"answer": answer, "locale": "en"}
        return self.ask("problem_submit", **asked | {"request_id": str(uuid4())} | more)

    def refusal(self, *asked: Any, **more: Any) -> str:
        with pytest.raises(ActionRefused) as refused:
            self.answer(*asked, **more)
        return refused.value.code


@pytest.mark.parametrize("pace", PACES)
def test_right_at_once_goes_from_question_to_question_to_the_end(pace: Pace) -> None:
    problem = Problem(pace)
    at = problem.get()
    assert (at["run"], at["turn"], at["state"], at["last"]) == (1, 1, "asking", None)
    for turn, (right, _) in enumerate(RIGHT[pace], 1):
        assert (at["turn"], at["question"]["smaller"], at["question"]["help"]) == (turn, False, None)
        assert at == problem.get()
        at = problem.answer(at, right)
        assert at["last"] == "independent_correct"
    assert (at["state"], at["question"], at["solution"]) == ("done", None, None)
    assert at == problem.get()


@pytest.mark.parametrize("pace", PACES)
@pytest.mark.parametrize("difficulty", ["wrong", "unsure"])
def test_a_difficulty_leads_to_a_smaller_question_then_to_the_same_one_with_help(
    pace: Pace, difficulty: str
) -> None:
    problem = Problem(pace)
    at = problem.get()
    for right, smaller in RIGHT[pace]:
        first = at["question"]
        wrong = difficulty if difficulty == "unsure" else 1 if isinstance(right, int) else "subtract"
        if right == "fruit" and wrong != "unsure":
            wrong = "flour"
        at = problem.answer(at, wrong)
        assert at["last"] == ("incorrect" if difficulty == "wrong" else "not_observed")
        if smaller:
            assert (at["question"]["smaller"], at["question"]["help"]) == (True, None)
            assert at["question"]["statement"] == first["statement"]
            assert at["question"]["ask"] != first["ask"]
            at = problem.answer(at, smaller)
            assert at["last"] == "independent_correct"
        again = at["question"]
        assert again["help"]
        assert {**again, "help": None, "drawing": None} == first
        at = problem.answer(at, right)
        assert at["last"] == "assisted_correct"
    assert at["state"] == "done"


@pytest.mark.parametrize("pace", PACES)
def test_a_second_difficulty_ends_with_a_way_to_solve_it(pace: Pace) -> None:
    for stop in range(len(RIGHT[pace])):
        problem = Problem(pace)
        at = problem.get()
        for right, _ in RIGHT[pace][:stop]:
            at = problem.answer(at, right)
        while at["state"] == "asking":
            at = problem.answer(at, "unsure")
        right, smaller = RIGHT[pace][stop]
        assert at["turn"] == stop + 3 + bool(smaller)
        assert (at["state"], at["question"]) == ("to_see_again", None)
        if isinstance(right, int):
            assert str(right) in re.findall(r"\d+", at["solution"])
        assert at["solution"]


def test_the_numbers_of_the_story_give_the_answers() -> None:
    def numbers(pace: Pace, skip: int = 0) -> list[int]:
        problem = Problem(pace)
        at = problem.get()
        for right, _ in RIGHT[pace][:skip]:
            at = problem.answer(at, right)
        return [int(one) for one in re.findall(r"\d+", at["question"]["statement"])]

    people, grams, available = numbers("accelerate")
    assert (grams / people, available * people // grams) == (75, 9)
    people, grams, fruit_each, available, fruit = numbers("accelerate", 1)
    flour_for, fruit_for = available * people // grams, fruit // fruit_each
    assert (min(flour_for, fruit_for), fruit_for < flour_for) == (7, True)
    [biscuits] = numbers("rebuild")
    assert (biscuits / 4, biscuits - 4) == (3, 8), "four people, written in letters"
    for numbers_of in (numbers("steady"), numbers("rebuild", 2)):
        people, grams, wanted = numbers_of
        assert (grams / people, grams / people * wanted) == (25, 150)


@pytest.mark.parametrize("pace", PACES)
def test_it_is_the_problem_that_is_given_for_paper(pace: Pace) -> None:
    problem = Problem(pace)
    paper = problem.ask("first_activity_get", "lesson:read", locale="en")["statement"]
    assert re.findall(r"\d+", problem.get()["question"]["statement"]) == re.findall(r"\d+", paper)


@pytest.mark.parametrize("pace", PACES)
@pytest.mark.parametrize("locale", ["en", "fr"])
def test_the_answer_is_never_there_before_the_end(pace: Pace, locale: str) -> None:
    problem = Problem(pace)
    at = problem.get(locale=locale)
    said = []
    for right, smaller in RIGHT[pace]:
        for waited in (right, smaller, right) if smaller else (right, right):
            question = at["question"]
            said.append(question)
            if isinstance(waited, int):
                assert str(waited) not in re.findall(r"\d+", " ".join(filter(None, _texts(question))))
                assert question["choices"] == []
            else:
                assert waited in [one["id"] for one in question["choices"]]
            assert at["solution"] is None
            last = question["help"] is not None
            at = problem.answer(at, right if last else "unsure", locale=locale)
    assert not re.search(r"rebuild|steady|accelerate|brief|right", str(said))


def _texts(question: dict[str, Any]) -> list[str | None]:
    return [question["statement"], question["ask"], question["help"]]


def test_both_languages_ask_the_same_thing() -> None:
    for pace in PACES:
        problem = Problem(pace)
        at = problem.get()
        while at["question"]:
            french = problem.get(locale="fr")["question"]
            english = at["question"]
            assert french["statement"] != english["statement"]
            for one, other in zip(_texts(english), _texts(french), strict=True):
                assert sorted(re.findall(r"\d+", one or "")) == sorted(re.findall(r"\d+", other or ""))
            assert [one["id"] for one in english["choices"]] == [one["id"] for one in french["choices"]]
            at = problem.answer(at, "unsure")


def test_the_plates_come_with_the_help_and_show_the_same_biscuits() -> None:
    problem = Problem("rebuild")
    at = problem.get()
    assert at["question"]["drawing"] is None
    at = problem.answer(at, "unsure")
    assert at["question"]["drawing"] is None, "it would show what the smaller question asks"
    drawn = problem.answer(at, "unsure")["question"]["drawing"]
    assert drawn == {"plates": 4, "beside": 8}
    assert drawn["plates"] + drawn["beside"] == 12


def test_it_is_done_again_only_when_asked() -> None:
    problem = Problem("steady")
    at = problem.get(again=True)
    assert at["run"] == 1
    at = problem.answer(at, "unsure")
    assert problem.get(again=True) == at, "nothing starts again in the middle"
    while at["state"] == "asking":
        at = problem.answer(at, "unsure")
    again = problem.get(again=True)
    assert (again["run"], again["turn"], again["state"], again["last"]) == (2, 1, "asking", None)
    assert problem.get() == at, "asking to see it changes nothing"
    after = problem.answer(again, 150)
    assert (after["run"], after["state"]) == (2, "done")
    assert problem.get() == after


def test_an_answer_is_for_the_question_that_waits() -> None:
    problem = Problem("steady")
    at = problem.get()
    for wrong in ({"turn": 2}, {"run": 2}, {"problem": "flour"}):
        assert problem.refusal(at, 150, **wrong) == "question_changed"
    after = problem.answer(at, "unsure")
    assert problem.refusal(at, 150) == "question_changed"
    problem.start.pace = "accelerate"
    assert problem.refusal(after, 25) == "question_changed"
    assert problem.get()["problem"] == "flour"


@pytest.mark.parametrize("answer", [-1, 1_000_000, 1.5, "150", "many", "", None, True, [150]])
def test_an_answer_is_a_whole_number_or_a_word_of_the_list(answer: Any) -> None:
    problem = Problem("steady")
    assert problem.refusal(problem.get(), answer) == "invalid_input"


def test_a_word_is_not_an_answer_to_a_number_nor_a_number_to_a_choice() -> None:
    problem = Problem("rebuild")
    at = problem.get()
    assert problem.refusal(at, "divide") == "invalid_input"
    at = problem.answer(at, 3)
    for other in (3, "fruit"):
        assert problem.refusal(at, other) == "invalid_input"
    assert problem.get() == at


def test_reading_a_lesson_does_not_give_the_right_to_practise() -> None:
    with pytest.raises(ActionRefused, match="missing_scope"):
        Problem("steady").ask("problem_get", "lesson:read", locale="en")
