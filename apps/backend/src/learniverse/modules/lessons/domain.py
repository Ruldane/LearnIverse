"""Written activities, by name. A name says nothing about the child who receives it."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from learniverse.kernel.language import Language

type ActivityName = Literal["biscuits", "chocolate", "flour"]
# Not a `type` statement: it would become a reference in the public contract.
Scene = Literal["strips", "pizzas"]
# What an adult says about a draft. A refusal is final.
Decision = Literal["accepted", "refused"]


@dataclass(frozen=True)
class Question:
    """Two equal wholes, cut into `first` and `second` equal parts. Which part is longer?"""

    scene: Scene
    first: int
    second: int


@dataclass(frozen=True)
class Part:
    """Questions on one idea, in one scene. `in_a_row`: right answers without help that end it."""

    in_a_row: int
    questions: tuple[Question, ...]


# Version 1. Two buttons can be guessed. With these numbers and this order of the right sides, neither the
# same button nor changing each time ever succeeds, and chance does less than once in ten.
UNIT_FRACTIONS = (
    Part(
        3,
        (
            Question("strips", 3, 6),
            Question("strips", 8, 4),
            Question("strips", 9, 7),
            Question("strips", 2, 5),
            Question("strips", 4, 10),
        ),
    ),
    Part(2, (Question("pizzas", 6, 4), Question("pizzas", 3, 8), Question("pizzas", 10, 2))),
)

# Version 1. The same rows and the same order of the right sides, so the same chance. Every question is in the
# second situation, and most numbers are closer.
UNIT_FRACTIONS_IN_PIZZAS = (
    Part(
        3,
        (
            Question("pizzas", 4, 9),
            Question("pizzas", 10, 3),
            Question("pizzas", 6, 5),
            Question("pizzas", 7, 8),
            Question("pizzas", 5, 9),
        ),
    ),
    Part(2, (Question("pizzas", 10, 7), Question("pizzas", 2, 7), Question("pizzas", 9, 3))),
)
type WrittenPath = Literal["unit_fractions", "unit_fractions_in_pizzas"]
# By the name that is kept with each lesson.
WRITTEN_PATHS: Mapping[str, tuple[Part, ...]] = {
    "unit_fractions": UNIT_FRACTIONS,
    "unit_fractions_in_pizzas": UNIT_FRACTIONS_IN_PIZZAS,
}


# A word that a child can choose, in place of a number.
ChoiceName = Literal["divide", "subtract", "multiply", "flour", "fruit"]


@dataclass(frozen=True)
class Ask:
    """One thing to find. `right` never leaves the server before the end."""

    # Kept with each answer: another question needs another name.
    name: str
    right: int | ChoiceName
    choices: tuple[ChoiceName, ...] = ()


@dataclass(frozen=True)
class Plates:
    """A fair share after one round: one thing on each plate, and what is left."""

    plates: int
    beside: int


@dataclass(frozen=True)
class Step:
    """`smaller` comes after a difficulty, once: its answer shows where the difficulty is."""

    story: str
    ask: Ask
    smaller: Ask | None = None
    # Comes with the help.
    drawing: Plates | None = None


_SIX_PEOPLE = Step("chocolate", Ask("six_people", 150), Ask("chocolate_for_one", 25))
# The name is kept with each answer: a problem with other steps needs another name.
PROBLEMS: Mapping[ActivityName, tuple[Step, ...]] = {
    # From a gesture to its calculation, then the same idea with grams.
    "biscuits": (
        Step("biscuits", Ask("share", 3), Ask("first_round", 8), Plates(4, 8)),
        Step("biscuits", Ask("calculation", "divide", ("subtract", "divide", "multiply"))),
        _SIX_PEOPLE,
    ),
    "chocolate": (_SIX_PEOPLE,),
    # Then a second ingredient, and which of the two decides.
    "flour": (
        Step("flour", Ask("portions", 9), Ask("flour_for_one", 75)),
        Step("flour_and_fruit", Ask("portions_with_fruit", 7)),
        Step("flour_and_fruit", Ask("what_stops", "fruit", ("flour", "fruit"))),
    ),
}


@dataclass(frozen=True)
class Fact:
    """Something true that an explanation can rest on. `name` never changes: a lesson keeps it."""

    name: str
    text: str


@dataclass(frozen=True)
class Explained:
    """`evidence` says what it rests on: the handles of one order, then the names of the sources."""

    text: str
    evidence: tuple[str, ...]


@dataclass(frozen=True)
class Lesson:
    """Made by code from what a model wrote. `example` is solved, so no question uses its numbers."""

    objective: str
    explanations: tuple[Explained, ...]
    example: tuple[int, int]
    parts: tuple[Part, ...]


# All the pages that an adult agreed to for one child, together. They all fit in one order.
MOST_AGREED, MOST_PAGE_BYTES = 4, 3_000


class NoSuchPage(Exception):
    """Not read, without a word, or not of this child."""


class PageChanged(Exception):
    """Another text than the one that the adult had in front of them."""


class NoRoom(Exception):
    """With the other pages, this one would not fit in a lesson."""


@dataclass(frozen=True)
class PageSeen:
    """A page as an adult had it in front of them."""

    document_id: UUID
    reading_id: UUID
    page: int
    text: str


@dataclass(frozen=True)
class AgreedPage:
    """An adult said yes to these words. `ended` says why they no longer leave."""

    id: UUID
    document_id: UUID
    reading_id: UUID
    page: int
    text: str
    agreed_at: datetime
    ended: Literal["changed", "recipient"] | None


@dataclass(frozen=True)
class AgreedText:
    """`id` is the yes. It is never sent."""

    id: UUID
    text: str


@dataclass(frozen=True)
class Asked:
    """What an adult had chosen when they asked for a draft. None when they had said nothing.

    `pages` is None as soon as one of them is taken back, corrected or erased. `recipient` comes with pages.
    """

    language: str
    pace: str | None
    first_help: str | None
    pages: tuple[AgreedText, ...] | None = ()
    recipient: str | None = None


@dataclass(frozen=True)
class Kept:
    """What is written of a draft, once."""

    lesson: Lesson
    model: str
    prompt: str


@dataclass(frozen=True)
class Draft:
    """For adults. `failure` is a code. Lesson, model and prompt come together, when it is completed."""

    id: UUID
    language: Language
    asked_at: datetime
    state: Literal["queued", "running", "completed", "failed"]
    failure: str | None
    lesson: Lesson | None
    model: str | None
    prompt: str | None
    decision: Decision | None
    # How many pages it was asked with, and the words of those that are still there.
    pages: int
    page_texts: Mapping[UUID, str]


@dataclass(frozen=True)
class Accepted:
    """A written lesson, for the child who does it, or for an adult who reads what was answered."""

    id: UUID
    language: Language
    lesson: Lesson
    model: str

    @property
    def by_ai(self) -> bool:
        return written_by_ai(self.model)


def written_by_ai(model: str) -> bool:
    """False for the answer that we invented for the trials."""
    return not model.startswith("fixture/")


def with_pairs(pairs: Mapping[Scene, Sequence[tuple[int, int]]]) -> tuple[Part, ...]:
    """The same path with other numbers. The longer piece stays on the side where the written lesson has it:
    that order is what makes guessing fail."""
    return tuple(
        Part(
            part.in_a_row,
            tuple(
                Question(one.scene, *sorted(pair, reverse=one.first > one.second))
                for one, pair in zip(part.questions, pairs[part.questions[0].scene], strict=True)
            ),
        )
        for part in UNIT_FRACTIONS
    )


# What the child does on paper: colour strips that are cut, cut whole strips, think without a drawing, share.
How = Literal["colour", "cut", "think", "share"]


@dataclass(frozen=True)
class PaperExercise:
    """Two unit fractions to compare. The solution is computed for the answer key only."""

    how: How
    first: int
    second: int


@dataclass(frozen=True)
class PaperLesson:
    """`example` is solved on the paper, so no exercise uses its numbers again."""

    version: int
    example: tuple[int, int]
    exercises: tuple[PaperExercise, ...]


# From what is drawn to what is thought. No pair comes from the lesson on the screen.
UNIT_FRACTIONS_ON_PAPER = PaperLesson(
    version=1,
    example=(3, 4),
    exercises=(
        PaperExercise("colour", 5, 3),
        PaperExercise("colour", 6, 9),
        PaperExercise("cut", 2, 4),
        PaperExercise("think", 7, 5),
        PaperExercise("share", 3, 2),
        PaperExercise("share", 4, 7),
    ),
)
