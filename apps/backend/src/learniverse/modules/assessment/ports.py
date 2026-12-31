"""What this module needs from the outside."""

from typing import Protocol
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.domain import Attempt, Observation


class Attempts(Protocol):
    """Of the child who is learning. An attempt is never changed."""

    async def of(self, actor: Actor, session: UUID) -> list[Observation]:
        """In the order of the answers. Empty for a session of somebody else."""
        ...

    async def add(self, actor: Actor, attempt: Attempt) -> None: ...
