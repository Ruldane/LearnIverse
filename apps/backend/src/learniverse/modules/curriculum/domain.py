"""Skills of ours, and the passages of official texts that speak of them. No grade equals another one."""

import re
from dataclasses import dataclass
from datetime import date
from typing import Literal

from learniverse.kernel.language import Language

# Not `type` statements: they become references in the schema of a route.
Skill = Literal["compare_unit_fractions"]
# Read from the side of the source: it asks for this skill, for more, for a part of it, or for something near.
Relation = Literal["exact", "broader", "narrower", "related"]

LANGUAGE = re.compile(r"[a-z]{2}")


class BadPassage(Exception):
    """A passage that nobody could find again, or that says more than it can prove."""


@dataclass(frozen=True)
class Review:
    """A named and qualified person read the passage and agrees with the relation. Never an agent."""

    by: str
    on: date
    until: date


@dataclass(frozen=True)
class Passage:
    skill: Skill
    # An `id` of the registry of sources.
    source: str
    # Of `grade` and `section`, that are written as in the source.
    language: str
    grade: str
    relation: Relation
    section: str
    page: int | None
    url: str
    # In our words, never a copy.
    says: dict[Language, str]
    review: Review | None


def check(passage: Passage, read_on: date | None) -> None:
    """Raises `BadPassage`. `read_on` is the day when its source was read."""
    review = passage.review
    words = [passage.grade, passage.section, *passage.says.values(), *([review.by] if review else [])]
    problems = {
        "nobody read its source": read_on is None,
        "a word is missing": not all(word.strip() for word in words),
        "the language is not a code of two letters": not LANGUAGE.fullmatch(passage.language),
        "the address is not https": not passage.url.startswith("https://"),
        "a page starts at 1": passage.page is not None and passage.page < 1,
        "the review ends before it starts": review is not None and review.until < review.on,
        "the review is older than the reading": bool(review and read_on and review.on < read_on),
    }
    for problem, found in problems.items():
        if found:
            raise BadPassage(f"{passage.source}, {passage.grade}: {problem}")
