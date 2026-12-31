"""What this module needs from outside. Every method can raise `Unavailable`."""

from typing import Protocol

from learniverse.kernel.access import Actor
from learniverse.modules.learners.domain import Profile


class Profiles(Protocol):
    async def of(self, actor: Actor) -> list[Profile]:
        """For an adult, the profiles of the workspace, the oldest first. For a child, their own."""
        ...

    async def add(self, actor: Actor, alias: str) -> Profile:
        """Raise `AliasTaken` or `NoSuchSpace`. The nickname went through `clean_alias`."""
        ...
