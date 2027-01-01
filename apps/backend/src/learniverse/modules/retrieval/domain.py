"""Pages of one child that hold some words. Who may ask is decided before, and again by the database."""

from dataclasses import dataclass
from uuid import UUID

# Of a question. A person types a few words.
MOST_LETTERS = 200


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
