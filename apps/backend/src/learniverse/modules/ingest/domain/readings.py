"""The text of a document, as a program read it. An adult looks at it before anything is done with it."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

# Why a document has no text. Trying again with the same file would give the same answer.
Unreadable = Literal["locked", "too_many_pages", "too_slow", "unreadable"]
State = Literal["queued", "running", "completed", "failed"]
MOST_PAGES, MOST_LINES, MOST_LETTERS = 150, 5_000, 5_000
# Places are rounded to four digits.
ROUNDED = 0.0002


@dataclass(frozen=True)
class Line:
    """Its place goes from 0 to 1, on the page as it is shown.

    `score` is the lowest that the program gives to a word, out of 100. It is not a chance of being right.
    """

    text: str
    left: float
    top: float
    width: float
    height: float
    how: Literal["written", "recognised"]
    score: int | None


@dataclass(frozen=True)
class Reading:
    """`failure` is a code, and only when the reading is over without a text."""

    id: UUID
    asked_at: datetime
    state: State
    failure: str | None
    pages: list[list[Line]] | None


class CannotRead(Exception):
    def __init__(self, code: Unreadable) -> None:
        super().__init__(code)
        self.code: Unreadable = code


def sound(pages: list[list[Line]]) -> bool:
    """What a program that opened the file of a stranger says is checked like the file itself."""
    return 1 <= len(pages) <= MOST_PAGES and all(
        len(lines) <= MOST_LINES and all(map(_sound, lines)) for lines in pages
    )


def _sound(line: Line) -> bool:
    across = line.left >= 0 and line.width >= 0 and line.left + line.width <= 1 + ROUNDED
    down = line.top >= 0 and line.height >= 0 and line.top + line.height <= 1 + ROUNDED
    if line.how == "written":
        scored = line.score is None
    else:
        scored = line.score is not None and 0 <= line.score <= 100
    return across and down and scored and 1 <= len(line.text) <= MOST_LETTERS and line.text.isprintable()
