"""The written worksheet and its answer key: two documents, without a database."""

import json
import re
from dataclasses import asdict, replace
from itertools import pairwise, product
from typing import get_args

import pytest

from learniverse.kernel.language import Language
from learniverse.modules.labs.public import longer_part
from learniverse.modules.learners.public import World
from learniverse.modules.lessons.adapters.worksheets import WrittenWorksheets
from learniverse.modules.lessons.public import UNIT_FRACTIONS, Worksheets

LANGUAGES = get_args(Language)
WORLDS: tuple[World, ...] = get_args(World.__value__)
# With a pencil: a circle, a parcel, a sentence.
GESTURES = {
    "en": ("ircle the", "on the parcel with the same number", "inish the sentence"),
    "fr": ("ntoure la", "sur le colis qui a le même numéro", "ermine la phrase"),
}
SHEET = {"world", "version", "title", "goal", "idea", "example", "exercises", "activity"}


@pytest.fixture
def worksheets() -> Worksheets:
    return Worksheets(WrittenWorksheets())


@pytest.mark.parametrize("world", WORLDS)
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_worksheet_never_holds_a_solution(
    worksheets: Worksheets, language: Language, world: World
) -> None:
    sheet, key = worksheets.worksheet(language, world), worksheets.answers(language)
    assert set(asdict(sheet)) == SHEET
    assert all(set(asdict(one)) == {"how", "first", "second", "statement"} for one in sheet.exercises)
    printed = json.dumps(asdict(sheet), ensure_ascii=False)
    for solution in [*(one.because for one in key.answers), key.activity, key.together]:
        assert solution not in printed


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_key_answers_each_exercise(worksheets: Worksheets, language: Language) -> None:
    sheet, key = worksheets.worksheet(language), worksheets.answers(language)
    assert (key.version, len(key.answers)) == (sheet.version, 6)
    for exercise, solution in zip(sheet.exercises, key.answers, strict=True):
        side = longer_part(exercise.first, exercise.second)
        bigger = exercise.first if side == "first" else exercise.second
        assert (solution.first, solution.second, solution.bigger) == (exercise.first, exercise.second, bigger)
        assert solution.because.startswith(f"1/{bigger}")


def test_the_same_button_or_a_habit_does_not_succeed(worksheets: Worksheets) -> None:
    exercises = worksheets.worksheet("en").exercises
    right = [longer_part(one.first, one.second) for one in exercises]
    assert right.count("first") == right.count("second") == 3
    assert any(one == after for one, after in pairwise(right))


def test_the_paper_asks_something_new(worksheets: Worksheets) -> None:
    sheet = worksheets.worksheet("en")
    asked = [{one.first, one.second} for one in sheet.exercises]
    learned = [{one.first, one.second} for part in UNIT_FRACTIONS for one in part.questions]
    assert all(pair not in learned for pair in asked)
    assert {sheet.example.first, sheet.example.second} not in [*asked, *learned]
    assert len({frozenset(pair) for pair in asked}) == len(asked)


def test_it_goes_from_what_is_drawn_to_what_is_thought(worksheets: Worksheets) -> None:
    ways = [one.how for one in worksheets.worksheet("en").exercises]
    assert ways == ["colour", "colour", "cut", "think", "share", "share"]


def test_a_text_with_numbers_says_the_numbers_of_its_exercise(worksheets: Worksheets) -> None:
    for language, world in product(LANGUAGES, WORLDS):
        for exercise in worksheets.worksheet(language, world).exercises:
            assert "{" not in exercise.statement
            if exercise.how in ("cut", "share"):
                said = [int(number) for number in re.findall(r"\d+", exercise.statement)]
                assert said == [exercise.first, exercise.second]


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_place_changes_the_gesture_and_nothing_else(worksheets: Worksheets, language: Language) -> None:
    mat, *others = (worksheets.worksheet(language, world) for world in WORLDS)
    assert mat == worksheets.worksheet(language)
    for other in others:
        assert replace(other, world=mat.world, exercises=mat.exercises) == mat
        for here, there in zip(mat.exercises, other.exercises, strict=True):
            assert replace(there, statement=here.statement) == here
            assert there.statement != here.statement
    asked = [[one.statement for one in sheet.exercises] for sheet in (mat, *others)]
    for gesture, statements in zip(GESTURES[language], asked, strict=True):
        assert all(gesture in one for one in statements)
