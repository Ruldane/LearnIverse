"""What this module needs from the outside."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.domain import Answers, Attempt, Explanation


class Attempts(Protocol):
    """Of the child who is learning. An attempt is never changed."""

    async def of(self, actor: Actor, session: UUID) -> Answers:
        """Empty for a session of somebody else."""
        ...

    async def add(self, actor: Actor, attempt: Attempt) -> None: ...

    async def explain(self, actor: Actor, session: UUID, turn: int, explanation: Explanation) -> None:
        """Once for each answer. The caller checks before that it has none."""
        ...
