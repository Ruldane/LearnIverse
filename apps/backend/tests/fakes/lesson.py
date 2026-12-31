"""One child with one session at a time, in memory."""

from uuid import UUID, uuid4

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.public import Attempt, Observation


class OneSession:
    def __init__(self) -> None:
        self.last: UUID | None = None
        self.is_open = False

    async def open(self, actor: Actor) -> UUID:
        if self.last is None or not self.is_open:
            self.last, self.is_open = uuid4(), True
        return self.last

    async def latest(self, actor: Actor) -> UUID | None:
        return self.last

    async def hold(self, actor: Actor, session: UUID) -> bool:
        return self.is_open and session == self.last

    async def end(self, actor: Actor, session: UUID) -> None:
        self.is_open = False


class OneAttemptList:
    def __init__(self) -> None:
        self.kept: list[Attempt] = []

    async def of(self, actor: Actor, session: UUID) -> list[Observation]:
        return [attempt.observation for attempt in self.kept if attempt.session == session]

    async def add(self, actor: Actor, attempt: Attempt) -> None:
        self.kept.append(attempt)
