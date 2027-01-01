"""What a model may write for a lesson, and the lesson that code makes of it. See ADR 0043.

Checked does not mean true: a person reads a draft before a child does.
"""

import re
import unicodedata
from collections.abc import Collection, Iterator, Mapping
from itertools import chain
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from learniverse.modules.labs.public import FEWEST_PARTS, MOST_PARTS
from learniverse.modules.lessons.domain import UNIT_FRACTIONS, Explained, Lesson, Scene, with_pairs

QUESTIONS: Mapping[Scene, int] = {part.questions[0].scene: len(part.questions) for part in UNIT_FRACTIONS}


class Exact(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


type Parts = Annotated[int, Field(ge=FEWEST_PARTS, le=MOST_PARTS)]


class Pair(Exact):
    """Two equal wholes, cut into these numbers of equal parts. The order says nothing: code chooses it."""

    one: Parts
    other: Parts


class Explanation(Exact):
    text: Annotated[str, Field(min_length=1, max_length=400)] = Field(
        description="For a child. Words only: no digit, no link, no markup."
    )
    evidence: Annotated[list[str], Field(min_length=1, max_length=8)] = Field(
        description="Handles of the material that says it. Only handles that were given."
    )


class LessonDraft(Exact):
    """A lesson where a child says which part of two equal wholes is bigger.

    The sentence and the answer of each question are not written here: the application has them.
    """

    version: Literal["lesson.v1"]
    objective: Annotated[str, Field(min_length=1, max_length=160)] = Field(
        description="What the child will be able to do. Words only."
    )
    explanations: Annotated[list[Explanation], Field(min_length=1, max_length=3)]
    example: Pair = Field(description="Solved for the child, so no question uses it.")
    strips: Annotated[list[Pair], Field(min_length=QUESTIONS["strips"], max_length=QUESTIONS["strips"])]
    pizzas: Annotated[list[Pair], Field(min_length=QUESTIONS["pizzas"], max_length=QUESTIONS["pizzas"])]


class BadDraft(Exception):
    """`wrong` says where and what, for one repair. It never repeats what the model wrote."""

    def __init__(self, wrong: list[str]) -> None:
        super().__init__(", ".join(wrong))
        self.wrong = wrong


# How the handle of a page from school begins. A program read it, so it never supports an idea alone.
OF_A_PAGE = "page_"


def checked(draft: LessonDraft, given: Collection[str]) -> Lesson:
    """`given` holds the handles of the evidence that the model received. Raise `BadDraft`."""
    if wrong := [*_texts(draft, given), *_pairs(draft)]:
        raise BadDraft(wrong)
    return Lesson(
        objective=_printed(draft.objective),
        explanations=tuple(
            Explained(_printed(one.text), tuple(dict.fromkeys(one.evidence))) for one in draft.explanations
        ),
        example=(draft.example.one, draft.example.other),
        parts=with_pairs(
            {
                "strips": [(pair.one, pair.other) for pair in draft.strips],
                "pizzas": [(pair.one, pair.other) for pair in draft.pizzas],
            }
        ),
    )


# Between two letters only: elsewhere the same sign opens or closes a quotation.
APOSTROPHE = re.compile(r"(?<=\w)'(?=\w)")


def _printed(text: str) -> str:
    return APOSTROPHE.sub("\u2019", text)


def _texts(draft: LessonDraft, given: Collection[str]) -> Iterator[str]:
    texts = {"objective": draft.objective}
    texts |= {f"explanations.{place}": one.text for place, one in enumerate(draft.explanations)}
    sources = {f"explanations.{place}": one.evidence for place, one in enumerate(draft.explanations)}
    asked = [{pair.one, pair.other} for pair in (*draft.strips, *draft.pizzas)]
    shown = False
    for place, text in texts.items():
        if problem := _not_words(text):
            yield f"{place}: {problem}"
        named = sources.get(place, [])
        if not set(named).issubset(given):
            yield f"{place}: unknown_evidence"
        if named and all(one.startswith(OF_A_PAGE) for one in named):
            yield f"{place}: page_alone"
        if any(pair <= _numbers(text) for pair in asked):
            shown = True
            yield f"{place}: answer_shown"
    # A child reads them one after the other.
    if not shown and any(pair <= set(chain(*map(_numbers, texts.values()))) for pair in asked):
        yield "explanations: answer_shown"


def _pairs(draft: LessonDraft) -> Iterator[str]:
    pairs = {"example": draft.example}
    pairs |= {f"strips.{place}": pair for place, pair in enumerate(draft.strips)}
    pairs |= {f"pizzas.{place}": pair for place, pair in enumerate(draft.pizzas)}
    used = set()
    for place, pair in pairs.items():
        both = frozenset({pair.one, pair.other})
        if len(both) == 1:
            yield f"{place}: same_numbers"
        elif both in used:
            yield f"{place}: pair_used_twice"
        used.add(both)


# Signs of punctuation that write markup, an address, or a place to fill.
NOT_IN_A_SENTENCE = frozenset("{}[]\\/@#*_&%")
LINK = re.compile(r"\w{2,}\.\w{2,}")


def _not_words(text: str) -> str | None:
    for sign in text:
        kind = unicodedata.category(sign)
        if sign in NOT_IN_A_SENTENCE or not (kind[0] in "LMP" or kind == "Zs"):
            return "sign"
    if LINK.search(text):
        return "link"
    return None if any(sign.isalpha() for sign in text) else "no_letter"


# In French and in English, without accents, and without the s of the plural.
WORDS = {
    2: "deux moitie demi demie two half halve",
    3: "troi tier three third",
    4: "quatre quart four quarter fourth",
    5: "cinq cinquieme five fifth",
    6: "six sixieme sixth",
    7: "sept septieme seven seventh",
    8: "huit huitieme eight eighth",
    9: "neuf neuvieme nine ninth",
    10: "dix dixieme ten tenth",
    11: "onze onzieme eleven eleventh",
    12: "douze douzieme twelve twelfth",
}
NUMBER_OF = {word: number for number, words in WORDS.items() for word in words.split()}


def _numbers(text: str) -> set[int]:
    plain = "".join(
        sign for sign in unicodedata.normalize("NFD", text.casefold()) if not unicodedata.combining(sign)
    )
    words = (word.removesuffix("s") for word in re.findall(r"[a-z]+", plain))
    return {NUMBER_OF[word] for word in words if word in NUMBER_OF}
