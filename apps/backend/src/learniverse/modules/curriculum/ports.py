"""What this module needs from the outside."""

from typing import Protocol

from learniverse.modules.curriculum.domain import Grade, Passage


class Passages(Protocol):
    def all(self) -> list[Passage]:
        """Always in the same order, each with a sentence in every language."""
        ...


class WrittenList(Protocol):
    def all(self) -> list[Grade]:
        """Always in the same order, the youngest first in each territory."""
        ...
