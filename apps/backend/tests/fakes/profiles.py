"""A repository that forgot every rule, to see what an action does alone."""

from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Profile

LEO = Profile(UUID(int=1), "Leo")
MIA = Profile(UUID(int=2), "Mia")


class EveryProfile:
    async def of(self, actor: Actor) -> list[Profile]:
        return [LEO, MIA]

    async def add(self, actor: Actor, alias: str) -> Profile:
        raise NotImplementedError
