"""Which activity opens the first lesson of maths, and what is printed."""

from collections.abc import Sequence
from dataclasses import dataclass

from learniverse.kernel.language import Language
from learniverse.modules.labs.public import longer_part
from learniverse.modules.learners.public import Pace
from learniverse.modules.lessons.domain import UNIT_FRACTIONS_ON_PAPER, ActivityName, How, PaperExercise
from learniverse.modules.lessons.ports import KeyTexts, WorksheetTexts

# Without an answer, the middle: too easy or too hard would be a guess about the child.
UNSAID: Pace = "steady"
FIRST_IN_MATHS: dict[Pace, ActivityName] = {
    # Equal parts that can be drawn: what the two others are built on.
    "rebuild": "biscuits",
    # A proportion through one person.
    "steady": "chocolate",
    # The same idea turned around, with a number that does not divide at first sight.
    "accelerate": "flour",
}


def first_in_maths(pace: Pace | None) -> ActivityName:
    return FIRST_IN_MATHS[pace or UNSAID]


@dataclass(frozen=True)
class SolvedExample:
    first: int
    second: int
    statement: str


@dataclass(frozen=True)
class PrintedExercise:
    how: How
    first: int
    second: int
    statement: str


@dataclass(frozen=True)
class Worksheet:
    """For anybody who learns. Its exercises are not solved."""

    version: int
    title: str
    goal: str
    idea: str
    example: SolvedExample
    exercises: Sequence[PrintedExercise]
    activity: str


@dataclass(frozen=True)
class Solution:
    first: int
    second: int
    bigger: int
    because: str


@dataclass(frozen=True)
class AnswerKey:
    """For an adult only: another document, with another right."""

    version: int
    title: str
    answers: Sequence[Solution]
    activity: str
    together: str


class Worksheets:
    def __init__(self, texts: WorksheetTexts) -> None:
        self._texts = texts

    def worksheet(self, language: Language) -> Worksheet:
        lesson, words = UNIT_FRACTIONS_ON_PAPER, self._texts.of_sheet(language)
        ways: dict[How, str] = {
            "colour": words.colour,
            "cut": words.cut,
            "think": words.think,
            "share": words.share,
        }
        first, second = lesson.example
        return Worksheet(
            version=lesson.version,
            title=words.title,
            goal=words.goal,
            idea=words.idea,
            example=SolvedExample(first, second, words.example.format(first=first, second=second)),
            exercises=[
                PrintedExercise(
                    one.how,
                    one.first,
                    one.second,
                    ways[one.how].format(first=one.first, second=one.second),
                )
                for one in lesson.exercises
            ],
            activity=words.activity,
        )

    def answers(self, language: Language) -> AnswerKey:
        words = self._texts.of_key(language)
        return AnswerKey(
            version=UNIT_FRACTIONS_ON_PAPER.version,
            title=words.title,
            answers=[_solve(one, words) for one in UNIT_FRACTIONS_ON_PAPER.exercises],
            activity=words.activity,
            together=words.together,
        )


def _solve(exercise: PaperExercise, words: KeyTexts) -> Solution:
    first, second = exercise.first, exercise.second
    bigger, smaller = (first, second) if longer_part(first, second) == "first" else (second, first)
    because = words.share if exercise.how == "share" else words.strips
    return Solution(first, second, bigger, because.format(bigger=bigger, smaller=smaller))
