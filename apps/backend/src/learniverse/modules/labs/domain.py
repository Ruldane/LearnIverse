"""The activities. Code says what is right, never a browser or a model. In a conversation, nothing is."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

type Side = Literal["first", "second"]

# More parts than this cannot be told apart on a strip of paper.
FEWEST_PARTS, MOST_PARTS = 2, 12


class NotAQuestion(Exception):
    """These numbers have no single right answer, or cannot be drawn."""


def longer_part(first: int, second: int) -> Side:
    """Two equal wholes are cut into `first` and `second` equal parts. Whose part is longer?"""
    for parts in (first, second):
        # `True` is a number for Python, not for a child.
        if type(parts) is not int or not FEWEST_PARTS <= parts <= MOST_PARTS:
            raise NotAQuestion
    if first == second:
        raise NotAQuestion
    return "first" if first < second else "second"


type SceneId = Literal["library", "class", "game"]
# Short enough to begin again, and the listener tells three lines apart.
TURNS = LINES = 3


@dataclass(frozen=True)
class Line:
    """Something that the child can say. No line is the right one."""

    text: str
    # What this line does in a conversation. Never how the child is, nor how they speak.
    note: str
    # What is answered. The next turn follows from each of them.
    reply: str


@dataclass(frozen=True)
class Turn:
    says: str
    lines: tuple[Line, Line, Line]


@dataclass(frozen=True)
class Scene:
    """A conversation to rehearse. A puppet plays the other person, so that nobody takes it for somebody."""

    id: SceneId
    title: str
    plays: str
    goal: str
    turns: tuple[Turn, Turn, Turn]


def lines_at(scenes: Sequence[Scene], scene: SceneId, turn: int) -> tuple[str, ...]:
    """What can be said there. The first turn is 1."""
    there = next(one for one in scenes if one.id == scene)
    return tuple(line.text for line in there.turns[turn - 1].lines)
