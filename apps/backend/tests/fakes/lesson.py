"""One child with one session at a time, in memory."""

from collections.abc import Sequence
from dataclasses import replace
from datetime import UTC, datetime
from uuid import UUID, uuid4

from learniverse.kernel.access import Actor
from learniverse.modules.assessment.public import (
    Answers,
    Attempt,
    Explanation,
    GivenAnswer,
    ProblemAnswer,
    Run,
)
from learniverse.modules.lessons.public import Accepted
from learniverse.modules.tutoring.public import EndedSession, PastSession, Session


class OneSession:
    def __init__(self) -> None:
        self.last: Session | None = None
        self.is_open = False
        self.ended: list[EndedSession] = []

    async def open(self, actor: Actor, draft: UUID | None, path: str) -> Session:
        if self.last is None or not self.is_open:
            self.last, self.is_open = Session(uuid4(), draft=draft, path=path), True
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
            self.ended.append(EndedSession(self.last, datetime.now(UTC)))

    async def ended_of(self, actor: Actor, profile_id: UUID) -> list[EndedSession]:
        return self.ended

    async def last_of(self, actor: Actor, profile_id: UUID) -> list[PastSession]:
        return [PastSession(self.last, datetime.now(UTC))] if self.last else []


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

    async def of_sessions(
        self, actor: Actor, profile_id: UUID, sessions: Sequence[UUID]
    ) -> dict[UUID, list[GivenAnswer]]:
        found: dict[UUID, list[GivenAnswer]] = {}
        for one in self.kept:
            given = GivenAnswer(one.first, one.second, one.helped, one.answer, one.observation, None, False)
            found.setdefault(one.session, []).append(given)
        return {session: found.get(session, []) for session in sessions}


class OneProblemList:
    def __init__(self) -> None:
        self.kept: list[ProblemAnswer] = []

    async def last_run(self, actor: Actor, problem: str) -> Run:
        mine = [one for one in self.kept if one.problem == problem]
        last = max((one.run for one in mine), default=1)
        return Run(last, [one.observation for one in mine if one.run == last])

    async def add(self, actor: Actor, answer: ProblemAnswer) -> bool:
        self.kept.append(answer)
        return True


class NoDraft:
    """`accepted` is what PostgreSQL would show to this child."""

    def __init__(self, accepted: Accepted | None = None) -> None:
        self.accepted = accepted

    async def current(self, actor: Actor, profile_id: UUID) -> UUID | None:
        return self.accepted.id if self.accepted else None

    async def of(self, actor: Actor, draft: UUID) -> Accepted | None:
        return self.accepted if self.accepted and self.accepted.id == draft else None
