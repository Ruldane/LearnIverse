"""What this module needs from the outside."""

from collections.abc import Mapping, Sequence
from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.domain import (
    Answers,
    Attempt,
    Explanation,
    GivenAnswer,
    GivenRun,
    ProblemAnswer,
    Run,
)


class Attempts(Protocol):
    """Of the child who is learning. An attempt is never changed."""

    async def of(self, actor: Actor, session: UUID) -> Answers:
        """Empty for a session of somebody else."""
        ...

    async def add(self, actor: Actor, attempt: Attempt) -> None: ...

    async def explain(self, actor: Actor, session: UUID, turn: int, explanation: Explanation) -> None:
        """Once for each answer. The caller checks before that it has none."""
        ...


class ProblemAnswers(Protocol):
    """Of the child who is learning. An answer is never changed."""

    async def last_run(self, actor: Actor, problem: str) -> Run:
        """The first run, empty, before any answer."""
        ...

    async def add(self, actor: Actor, answer: ProblemAnswer) -> bool:
        """False when this question already has an answer: this one is not kept."""
        ...


class GivenAnswers(Protocol):
    """For an adult and one child of their family. Nothing for anybody else."""

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: Sequence[UUID]
    ) -> Mapping[UUID, Sequence[GivenAnswer]]:
        """In the order of the answers. A session without an answer is left out."""
        ...


class GivenProblemAnswers(Protocol):
    """For an adult and one child of their family. Nothing for anybody else."""

    async def last_runs(self, actor: Actor, profile_id: UUID) -> Sequence[GivenRun]:
        """The last five, the newest first."""
        ...
