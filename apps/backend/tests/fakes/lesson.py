"""One child with one session at a time, in memory."""

from dataclasses import replace
from uuid import UUID, uuid4

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.public import Answers, Attempt, Explanation
from learniverse.modules.lessons.public import Accepted
from learniverse.modules.tutoring.public import Session


class OneSession:
    def __init__(self) -> None:
        self.last: Session | None = None
        self.is_open = False

    async def open(self, actor: Actor, draft: UUID | None) -> Session:
        if self.last is None or not self.is_open:
            self.last, self.is_open = Session(uuid4(), draft=draft), True
        return self.last

    async def latest(self, actor: Actor) -> Session | None:
        return self.last

    async def hold(self, actor: Actor, session: UUID) -> Session | None:
        return self.last if self.is_open and self.last and self.last.id == session else None

    async def show_help(self, actor: Actor, session: UUID, turn: int) -> None:
        assert self.last
        self.last = replace(self.last, help_turn=turn)

    async def end(self, actor: Actor, session: UUID) -> None:
        self.is_open = False
        if self.last:
            self.last = replace(self.last, ended=True)


class OneAttemptList:
    def __init__(self) -> None:
        self.kept: list[Attempt] = []
        self.said: dict[tuple[UUID, int], Explanation] = {}

    async def of(self, actor: Actor, session: UUID) -> Answers:
        observed = [attempt.observation for attempt in self.kept if attempt.session == session]
        return Answers(observed, self.said.get((session, len(observed))))

    async def add(self, actor: Actor, attempt: Attempt) -> None:
        self.kept.append(attempt)

    async def explain(self, actor: Actor, session: UUID, turn: int, explanation: Explanation) -> None:
        self.said[session, turn] = explanation


class NoDraft:
    """`accepted` is what PostgreSQL would show to this child."""

    def __init__(self, accepted: Accepted | None = None) -> None:
        self.accepted = accepted

    async def current(self, actor: Actor) -> UUID | None:
        return self.accepted.id if self.accepted else None

    async def of(self, actor: Actor, draft: UUID) -> Accepted | None:
        return self.accepted if self.accepted and self.accepted.id == draft else None
