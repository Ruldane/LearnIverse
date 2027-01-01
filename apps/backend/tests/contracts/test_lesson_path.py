"""Where answers lead in the lesson on unit fractions, without a database."""

from collections.abc import Callable, Iterator
from fractions import Fraction
from itertools import cycle

import pytest

from learniverse.modules.assessment.public import Answer, Observation, observe
from learniverse.modules.labs.public import longer_part
from learniverse.modules.lessons.public import UNIT_FRACTIONS, UNIT_FRACTIONS_IN_PIZZAS, Part, Question
from learniverse.modules.tutoring.application.lessons import Place, place_after

type Child = Callable[[Question, bool], Answer]


def right(question: Question, _: bool = False) -> Answer:
    return longer_part(question.first, question.second)


def biggest_number(question: Question, helped: bool) -> Answer:
    """The usual idea: 6 is more than 3. The picture says otherwise."""
    if helped:
        return right(question)
    return "first" if question.first > question.second else "second"


def learn(child: Child) -> tuple[list[Place], Place]:
    """Every place where this child was, and the end."""
    seen: list[Place] = []
    observed: list[Observation] = []
    while (place := place_after(UNIT_FRACTIONS, observed)).question:
        seen.append(place)
        assert len(seen) <= 16, "a session must end"
        answer = child(place.question, place.helped)
        observed.append(observe(answer, right(place.question), helped=place.helped))
    return seen, place


def test_five_right_answers_without_help_are_enough() -> None:
    seen, end = learn(right)
    assert [(place.question.scene, place.helped) for place in seen if place.question] == [
        *[("strips", False)] * 3,
        *[("pizzas", False)] * 2,
    ]
    assert end.reached
    assert seen[0].question == Question("strips", 3, 6)


@pytest.mark.parametrize("first", ["wrong", "unsure"])
def test_after_a_difficulty_the_same_question_comes_with_help_then_another_one(first: str) -> None:
    observed: list[Observation] = ["incorrect" if first == "wrong" else "not_observed"]
    start, helped = place_after(UNIT_FRACTIONS, []), place_after(UNIT_FRACTIONS, observed)
    assert (helped.question, helped.helped) == (start.question, True)
    after = place_after(UNIT_FRACTIONS, [*observed, "assisted_correct"])
    assert after.question != start.question
    assert not after.helped


def test_a_right_answer_with_help_does_not_count_as_one_without() -> None:
    seen, end = learn(biggest_number)
    assert {place.question.scene for place in seen if place.question} == {"strips"}
    assert not end.reached


@pytest.mark.parametrize("button", ["first", "second", "unsure"])
def test_the_same_button_is_never_a_success(button: Answer) -> None:
    _, end = learn(lambda _, __: button)
    assert not end.reached


def test_changing_the_button_each_time_is_never_a_success() -> None:
    orders: tuple[tuple[Answer, Answer], ...] = (("first", "second"), ("second", "first"))
    for order in orders:
        buttons = cycle(order)

        def next_button(_: Question, __: bool, buttons: Iterator[Answer] = buttons) -> Answer:
            return next(buttons)

        _, end = learn(next_button)
        assert not end.reached


def test_chance_alone_rarely_succeeds() -> None:
    """Two buttons: half of the guesses are right. Help does not count, so it is left out."""

    def success(observed: list[Observation]) -> Fraction:
        place = place_after(UNIT_FRACTIONS, observed)
        if place.question is None:
            return Fraction(place.reached)
        after_a_mistake: list[Observation] = [*observed, "incorrect", "assisted_correct"]
        return (success([*observed, "independent_correct"]) + success(after_a_mistake)) / 2

    assert 0 < success([]) < Fraction(1, 10)


@pytest.mark.parametrize("before", [[], ["independent_correct"], ["incorrect", "assisted_correct"]])
def test_help_that_was_asked_is_for_one_question(before: list[Observation]) -> None:
    turn = len(before) + 1
    alone = place_after(UNIT_FRACTIONS, before)
    asked = place_after(UNIT_FRACTIONS, before, help_turn=turn)
    assert (asked.question, asked.helped, asked.help_asked) == (alone.question, True, True)
    after = place_after(UNIT_FRACTIONS, [*before, "assisted_correct"], help_turn=turn)
    assert after.question not in (alone.question, None)
    assert (after.helped, after.help_asked) == (False, False)
    for difficulty in ("incorrect", "not_observed"):
        again = place_after(UNIT_FRACTIONS, [*before, difficulty], help_turn=turn)
        assert (again.question, again.helped, again.help_asked) == (alone.question, True, False)


def test_asking_for_help_each_time_is_never_a_success_and_ends() -> None:
    observed: list[Observation] = []
    while place_after(UNIT_FRACTIONS, observed, help_turn=len(observed) + 1).question:
        observed.append("assisted_correct")
        assert len(observed) <= 16
    assert not place_after(UNIT_FRACTIONS, observed).reached


def test_help_breaks_a_row_of_right_answers() -> None:
    alone: list[Observation] = ["independent_correct"] * 2
    place = place_after(UNIT_FRACTIONS, [*alone, "assisted_correct"], help_turn=3)
    assert place.question
    assert place.question.scene == "strips"


def test_right_answers_must_follow_each_other() -> None:
    alone: list[Observation] = ["independent_correct"] * 2
    place = place_after(UNIT_FRACTIONS, [*alone, "incorrect", "assisted_correct", "independent_correct"])
    assert place.question
    assert place.question.scene == "strips"


def test_the_end_does_not_move() -> None:
    done: list[Observation] = ["independent_correct"] * 5
    assert place_after(UNIT_FRACTIONS, done) == Place(None, reached=True)


def test_every_question_can_be_judged_and_none_comes_twice() -> None:
    questions = [question for part in UNIT_FRACTIONS for question in part.questions]
    assert (
        len({frozenset((question.first, question.second)) for question in questions}) == len(questions) == 8
    )
    assert {right(question) for question in questions} == {"first", "second"}


@pytest.mark.parametrize(
    ("answer", "helped", "observation"),
    [
        ("first", False, "independent_correct"),
        ("first", True, "assisted_correct"),
        ("second", False, "incorrect"),
        ("second", True, "incorrect"),
        ("unsure", False, "not_observed"),
        ("unsure", True, "not_observed"),
    ],
)
def test_what_is_observed(answer: Answer, helped: bool, observation: str) -> None:
    assert observe(answer, "first", helped=helped) == observation


def test_both_paths_judge_the_same_way() -> None:
    """Same number of questions, same rows, same sides: what is proven above about guessing holds for both."""

    def shape(path: tuple[Part, ...]) -> list[tuple[int, list[Answer]]]:
        return [(part.in_a_row, [right(question) for question in part.questions]) for part in path]

    assert shape(UNIT_FRACTIONS_IN_PIZZAS) == shape(UNIT_FRACTIONS)


def test_the_path_in_pizzas_repeats_no_question_of_the_other_one() -> None:
    def pairs(path: tuple[Part, ...]) -> list[frozenset[int]]:
        return [frozenset((one.first, one.second)) for part in path for one in part.questions]

    other = pairs(UNIT_FRACTIONS_IN_PIZZAS)
    assert len(set(other)) == len(other) == 8
    assert not set(other) & set(pairs(UNIT_FRACTIONS))
    assert {one.scene for part in UNIT_FRACTIONS_IN_PIZZAS for one in part.questions} == {"pizzas"}
