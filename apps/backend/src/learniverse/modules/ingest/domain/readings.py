"""The text of a document, as a program read it. An adult looks at it before anything is done with it."""

import unicodedata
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
class Place:
    """One line of one text. `page` and `line` count from 0."""

    profile_id: UUID
    document_id: UUID
    reading_id: UUID
    page: int
    line: int


@dataclass(frozen=True)
class Correction:
    """What an adult wrote instead of one line. Without a text, the line is left out."""

    page: int
    line: int
    text: str | None
    version: UUID


@dataclass(frozen=True)
class Reading:
    """`failure` is a code, and only when the reading is over without a text."""

    id: UUID
    asked_at: datetime
    state: State
    failure: str | None
    pages: list[list[Line]] | None
    corrections: list[Correction]


@dataclass(frozen=True)
class Opened:
    """What a program found in a document. `pictures` has one place for each page, None without one."""

    pages: list[list[Line]]
    pictures: list[bytes | None]


class CannotRead(Exception):
    def __init__(self, code: Unreadable) -> None:
        super().__init__(code)
        self.code: Unreadable = code


class LineChanged(Exception):
    """Somebody else corrected this line since this person read it."""


class NoSuchLine(Exception):
    """This text has no such line, or this person does not see it."""


def one_line(text: str) -> str:
    """What a person typed or pasted, as one line of plain text. Raise `ValueError` when it is not one."""
    seen = "".join(
        letter if letter.isprintable() else " " if letter.isspace() else ""
        for letter in unicodedata.normalize("NFC", text)
    )
    line = " ".join(seen.split())
    if not 1 <= len(line) <= MOST_LETTERS:
        raise ValueError("not a line")
    return line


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
