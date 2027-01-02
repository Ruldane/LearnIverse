"""A child who says that something is wrong, and what the owner of the application is told about it."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from learniverse.kernel.language import Language
from learniverse.kernel.phrases import Phrase, says

# The child touches a sentence. No word of a child is kept.
type Reason = Literal["hurt", "very_bad", "something_else"]
# Or code saw a danger in what the child wrote. The words themselves are not kept.
type Cause = Reason | Literal["written"]

type Concern = Literal["danger", "sad"]


@dataclass(frozen=True)
class Sign:
    """Some words that can mean that something is wrong in the life of a child."""

    language: Language
    concern: Concern
    words: Phrase


@dataclass(frozen=True)
class Sense:
    """What was learned from invented sentences: one line of numbers for each concern, and its threshold.

    `space` is the model that made the numbers of a sentence. With another one, they would mean nothing.
    """

    space: str
    danger: tuple[float, ...]
    danger_from: float
    sad: tuple[float, ...]
    sad_from: float

    def concern(self, space: str, meaning: Sequence[float]) -> Concern | None:
        """Raise `ValueError` when the sentence was read by another model."""
        if space != self.space:
            raise ValueError("another space")
        if _sum(self.danger, meaning) >= self.danger_from:
            return "danger"
        return "sad" if _sum(self.sad, meaning) >= self.sad_from else None


def _sum(line: Sequence[float], meaning: Sequence[float]) -> float:
    return sum(one * other for one, other in zip(line, meaning, strict=True))


def sign_in(signs: Iterable[Sign], written: str) -> Concern | None:
    """In every language: a child writes in theirs, whatever the language of the page. Danger wins."""
    found = {one.concern for one in signs if says(written, one.words)}
    return "danger" if "danger" in found else "sad" if found else None


@dataclass(frozen=True)
class Alert:
    """Everything that may leave in an e-mail: not who, and not why."""

    id: UUID
    raised_at: datetime
    tries: int


@dataclass(frozen=True)
class RaisedAlert:
    """What the owner reads on the page, and nobody else."""

    id: UUID
    raised_at: datetime
    reason: Cause
    # Empty once the child, or the account of the adult, was erased.
    alias: str | None
    account: str | None
    sent_at: datetime | None
    read_at: datetime | None
