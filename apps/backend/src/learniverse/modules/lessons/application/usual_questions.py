"""The usual questions of a child on the lesson. They cost nothing, and ask nobody."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from learniverse.kernel.language import Language
from learniverse.kernel.phrases import Phrase, says


@dataclass(frozen=True)
class UsualQuestion:
    """`text` never holds a number: a child could take it for the answer to the question of the lesson."""

    name: str
    asked: tuple[Phrase, ...]
    text: str


class UsualQuestions(Protocol):
    def all(self, language: Language) -> list[UsualQuestion]:
        """From the most precise to the least."""
        ...


def answer_to(usual: Iterable[UsualQuestion], written: str) -> UsualQuestion | None:
    """The first one that fits: they are written from the most precise to the least."""
    return next((one for one in usual if any(says(written, words) for words in one.asked)), None)
