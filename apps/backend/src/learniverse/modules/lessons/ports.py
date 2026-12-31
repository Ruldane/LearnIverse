"""What this module needs from the outside."""

from typing import Protocol

from learniverse.modules.lessons.domain import ActivityName, Language


class Statements(Protocol):
    def of(self, name: ActivityName, language: Language) -> str:
        """What the child reads. Never the solution."""
        ...
