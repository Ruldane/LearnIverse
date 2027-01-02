"""What this module needs from the outside."""

from typing import Protocol

from learniverse.kernel.language import Language
from learniverse.modules.labs.domain import Scene


class Scenes(Protocol):
    def all(self, language: Language) -> list[Scene]:
        """Always in the same order."""
        ...
