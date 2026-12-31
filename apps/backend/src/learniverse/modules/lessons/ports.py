"""What this module needs from the outside."""

from dataclasses import dataclass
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


@dataclass(frozen=True)
class SheetTexts:
    """The words of a worksheet, with the places of its numbers. Never a solution."""

    title: str
    goal: str
    idea: str
    example: str
    colour: str
    cut: str
    think: str
    share: str
    activity: str


@dataclass(frozen=True)
class KeyTexts:
    """The words of an answer key."""

    title: str
    strips: str
    share: str
    activity: str
    together: str


class WorksheetTexts(Protocol):
    """Two calls, so that whoever writes a worksheet does not hold its solutions."""

    def of_sheet(self, language: Language) -> SheetTexts: ...

    def of_key(self, language: Language) -> KeyTexts: ...
