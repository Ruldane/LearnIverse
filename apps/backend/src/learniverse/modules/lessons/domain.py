"""Written activities, by name. A name says nothing about the child who receives it."""

from dataclasses import dataclass
from typing import Literal

type ActivityName = Literal["biscuits", "chocolate", "flour"]
# Not a `type` statement: it would become a reference in the public contract.
Scene = Literal["strips", "pizzas"]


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
