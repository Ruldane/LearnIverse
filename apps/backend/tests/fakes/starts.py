"""A family where every child starts at the same place."""

from learniverse.kernel.access import Actor
from learniverse.modules.learners.public import Pace, Subject


class SameStart:
    def __init__(self, pace: Pace | None = None) -> None:
        self._pace = pace

    async def of(self, actor: Actor, subject: Subject) -> Pace | None:
        return self._pace
