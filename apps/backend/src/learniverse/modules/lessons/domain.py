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


@dataclass(frozen=True)
class Asked:
    """What an adult had chosen when they asked for a draft. None when they had said nothing."""

    language: str
    pace: str | None
    first_help: str | None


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


@dataclass(frozen=True)
class Accepted:
    """A written lesson, for the child who does it, or for an adult who reads what was answered."""

    id: UUID
    language: Language
    lesson: Lesson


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
