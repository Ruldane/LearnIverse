"""What this module needs from the outside."""

from typing import Protocol

from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import ActivityName, Question


class Statements(Protocol):
    def of(self, name: ActivityName, language: Language) -> str:
        """What the child reads. Never the solution."""
        ...


class QuestionTexts(Protocol):
    def of(self, question: Question, language: Language) -> str:
        """The question in words. Never the answer."""
        ...
