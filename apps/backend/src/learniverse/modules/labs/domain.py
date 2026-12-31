"""Exact answers of the activities. Code says what is right, never a browser and never a model."""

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
