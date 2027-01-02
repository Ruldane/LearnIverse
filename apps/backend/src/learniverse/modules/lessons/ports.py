"""What this module needs from the outside."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.language import Language
from learniverse.modules.lessons.domain import (
    Accepted,
    ActivityName,
    AgreedPage,
    Ask,
    Asked,
    Decision,
    Draft,
    Fact,
    Kept,
    PageSeen,
    Question,
    Step,
)


class Statements(Protocol):
    def of(self, name: ActivityName, language: Language) -> str:
        """What the child reads. Never the solution."""
        ...


class QuestionTexts(Protocol):
    def of(self, question: Question, language: Language) -> str:
        """The question in words. Never the answer."""
        ...


class ProblemTexts(Protocol):
    """A problem in words. Only `solution` gives an answer."""

    def story(self, step: Step, language: Language) -> str: ...

    def ask(self, ask: Ask, language: Language) -> str: ...

    def choice(self, choice: str, language: Language) -> str: ...

    def help(self, step: Step, language: Language) -> str: ...

    def solution(self, step: Step, language: Language) -> str: ...


class Facts(Protocol):
    def of(self, language: Language, /) -> list[Fact]:
        """What a written explanation may rest on, the most useful first."""
        ...


class Drafts(Protocol):
    """For an adult and one child of their family. Nothing for anybody else."""

    async def last(self, actor: Actor, profile_id: UUID, /) -> Draft | None: ...

    async def ask(self, actor: Actor, profile_id: UUID, language: Language, /) -> Draft | None:
        """The one that is there, unless it failed or was refused. None without this child."""
        ...

    async def decide(
        self, actor: Actor, profile_id: UUID, draft_id: UUID, decision: Decision, /
    ) -> Draft | None:
        """None when this draft does not wait for that: not of this child, not written, or refused before."""
        ...


class AgreedPages(Protocol):
    """For an adult and one child of their family. Each answer is all the pages that were not taken back."""

    async def all(self, actor: Actor, profile_id: UUID, /) -> list[AgreedPage]: ...

    async def agree(self, actor: Actor, profile_id: UUID, seen: PageSeen, /) -> list[AgreedPage]:
        """Raise `NoSuchPage`, `PageChanged` or `NoRoom`."""
        ...

    async def take_back(self, actor: Actor, profile_id: UUID, agreement: UUID, /) -> list[AgreedPage]:
        """Nothing happens when it was taken back before."""
        ...


class AcceptedLessons(Protocol):
    async def current(self, actor: Actor, profile_id: UUID, /) -> UUID | None:
        """The accepted one of this child, for them or for an adult of their family. One at most."""
        ...

    async def of(self, actor: Actor, draft: UUID, /) -> Accepted | None:
        """A child reads the ones that are accepted now. An adult reads all those of their family."""
        ...


class DraftDesk[Effect](Protocol):
    """What a worker reaches, for the job that it holds."""

    async def open(self, actor: Actor, job_id: UUID, attempt: int, /) -> Asked | None:
        """None when the draft is gone, or when this attempt does not hold the job."""
        ...

    def writing(self, job_id: UUID, kept: Kept, gone: Exception, taken_back: Exception, /) -> Effect:
        """Write the lesson once. The effect raises `gone` when the draft is no longer there, and
        `taken_back` when it rests on a page that may no longer be used."""
        ...


@dataclass(frozen=True)
class SheetTexts:
    """The words of a worksheet, with the places of its numbers. Never a solution."""

    title: str
    goal: str
    idea: str
    example: str
    # For each place, then for each way to do an exercise.
    ways: Mapping[str, Mapping[str, str]]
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
