"""What this module needs from the outside."""

from typing import Protocol

from learniverse.modules.sources.domain import Source


class Registry(Protocol):
    def all(self) -> list[Source]:
        """Always in the same order, and every one respects the rules of the domain."""
        ...
