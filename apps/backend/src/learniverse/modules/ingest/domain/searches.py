"""A search of the web. Nobody writes one: each is made of our own words, and has a name."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Literal

from learniverse.kernel.language import Language
from learniverse.modules.ingest.domain.addresses import given_address
from learniverse.modules.ingest.domain.readings import one_line

# What the family looks for. Not `type` statements: they become references in the schema of a route.
Sort = Literal["explanation", "exercises", "game"]
# For a family. A real engine is paid for each one.
MOST_SEARCHES_A_DAY = 20
MOST_CANDIDATES = 10
LONGEST_TITLE, LONGEST_EXTRACT = 200, 300


class BadWords(Exception):
    """A list of words with a hole, or with something that nobody reads."""


class NoSuchQuestion(Exception):
    """It is not one of ours, so nothing leaves."""


class SearchClosed(Exception):
    """The family lets no search leave."""


class NoSuchSpace(Exception):
    """This person is not an adult of this space."""


@dataclass(frozen=True)
class OurWords:
    skills: dict[str, dict[Language, str]]
    kinds: dict[Sort, dict[Language, str]]


@dataclass(frozen=True)
class Question:
    """`words` is exactly what leaves. Without a grade, it is for any class."""

    id: str
    skill: str
    kind: Sort
    language: Language
    grade: str | None
    jurisdiction: str | None
    words: str


@dataclass(frozen=True)
class Candidate:
    """What an engine says of a page. Nobody opened it: it proves nothing."""

    address: str
    title: str
    extract: str


@dataclass(frozen=True)
class Found:
    engine: str
    words: str
    candidates: list[Candidate]


def kept(said: Iterable[Candidate]) -> list[Candidate]:
    """What a person can read of an answer written by strangers: each page once, and ten at most."""
    pages: dict[str, Candidate] = {}
    for one in said:
        title = _short(one.title, LONGEST_TITLE)
        if title and _opens(one.address) and len(pages) < MOST_CANDIDATES:
            pages.setdefault(one.address, Candidate(one.address, title, _short(one.extract, LONGEST_EXTRACT)))
    return list(pages.values())


def _opens(address: str) -> bool:
    try:
        return given_address(address) == address
    except ValueError:
        return False


def _short(text: str, most: int) -> str:
    try:
        line = one_line(text)
    except ValueError:
        return ""
    return line if len(line) <= most else line[: most - 1] + "…"
