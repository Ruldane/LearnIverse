"""What this module needs from the outside."""

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import ActivityName, Asked, Fact, Kept, Question


class Statements(Protocol):
    def of(self, name: ActivityName, language: Language) -> str:
        """What the child reads. Never the solution."""
        ...


class QuestionTexts(Protocol):
    def of(self, question: Question, language: Language) -> str:
        """The question in words. Never the answer."""
        ...


class Facts(Protocol):
    def of(self, language: Language, /) -> list[Fact]:
        """What a written explanation may rest on, the most useful first."""
        ...


class DraftDesk[Effect](Protocol):
    """What a worker reaches, for the job that it holds."""

    async def open(self, actor: Actor, job_id: UUID, attempt: int, /) -> Asked | None:
        """None when the draft is gone, or when this attempt does not hold the job."""
        ...

    def writing(self, job_id: UUID, kept: Kept, gone: Exception, /) -> Effect:
        """Write the lesson once. The effect raises `gone` when the draft is no longer there."""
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
