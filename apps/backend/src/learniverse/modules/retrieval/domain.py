"""Pages of one child, found by words or by meaning. Who may ask is decided before, and by the database."""

from dataclasses import dataclass
from uuid import UUID

# Of a question. A person types a few words.
MOST_LETTERS = 200
# In each meaning. The table has the same, and another model of this size has another space.
NUMBERS = 256


@dataclass(frozen=True)
class FoundLine:
    """`line` counts from 0. `text` is what the family has today, after the corrections."""

    line: int
    text: str


@dataclass(frozen=True)
class FoundPage:
    """`page` counts from 0. No line when the words stand across several of them."""

    document_id: UUID
    page: int
    lines: list[FoundLine]


@dataclass(frozen=True)
class Found:
    """The best pages first. `unread` counts the documents that have no text: nobody searched them."""

    found: list[FoundPage]
    more: bool
    unread: int


class NoWords(Exception):
    """There is no letter and no number in the question."""


@dataclass(frozen=True)
class Close:
    """Pages that say something close, the closest first. Nothing says that they answer the question."""

    pages: list[FoundPage]
    not_yet: int


@dataclass(frozen=True)
class Answer(Found):
    """`perhaps` never holds what was found by words. `not_yet` counts the pages whose meaning is not read.
    Without `by_meaning`, only the words were searched."""

    perhaps: list[FoundPage]
    by_meaning: bool
    not_yet: int


@dataclass(frozen=True)
class Meaning:
    """Two meanings are compared only when they have the same `space`."""

    space: str
    vector: list[float]


@dataclass(frozen=True)
class Passage:
    """Some lines that follow each other. Both numbers are places in the list that was read."""

    first: int
    last: int
    vector: list[float]


@dataclass(frozen=True)
class Meanings:
    space: str
    passages: list[Passage]


@dataclass(frozen=True)
class Page:
    """What a page says today. `lines` are the numbers of its `texts`: a line can be left out."""

    reading_id: UUID
    page: int
    lines: list[int]
    texts: list[str]
