"""What is used today for one child: the adult reads it with the reason, the child without it."""

from dataclasses import dataclass
from datetime import date
from typing import Literal
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.learners.public import Briefs, Pace
from learniverse.modules.lessons.public import WRITTEN_PATHS, ActivityName, Scene, first_in_maths
from learniverse.modules.tutoring.application.lessons import SkillMemory, Start, Starts
from learniverse.modules.tutoring.ports import PastSessions


@dataclass(frozen=True)
class MyToday:
    """For the child. No reason: it could tell what an adult said about them."""

    lesson: Scene | Literal["accepted"]
    # One is open: it goes on as it began, and the next one starts as `lesson` says.
    waiting: bool
    again_on: date | None


@dataclass(frozen=True)
class UsedToday:
    """For an adult of the family."""

    problem: ActivityName
    lesson: Scene | Literal["accepted"]
    because: Literal["said", "found_again", "stopped", "usual", "accepted"]
    # What counts today of what an adult said. None: nothing, on pause, or over.
    pace: Pace | None
    waiting: bool


async def _waits(sessions: PastSessions, actor: Actor, profile_id: UUID, start: Start) -> bool:
    """False for one that can no longer go on: an adult took it back, or a later release wrote it."""
    last = next(iter(await sessions.last_of(actor, profile_id)), None)
    if last is None or last.session.ended:
        return False
    draft = last.session.draft
    return draft == start.draft if draft else last.session.path in WRITTEN_PATHS


class Today:
    """For the child who is learning."""

    def __init__(self, starts: Starts, memory: SkillMemory, sessions: PastSessions) -> None:
        self._starts = starts
        self._memory = memory
        self._sessions = sessions

    async def mine(self, actor: Actor) -> MyToday:
        """Raise `NoActiveProfile`."""
        start = await self._starts.mine(actor)
        if actor.profile_id is None:
            raise NoActiveProfile
        waiting = await _waits(self._sessions, actor, actor.profile_id, start)
        return MyToday(start.lesson, waiting, await self._memory.next_day(actor))


class TodayForAdults:
    """The caller checks before that the child is in the family of this adult."""

    def __init__(self, starts: Starts, briefs: Briefs, sessions: PastSessions) -> None:
        self._starts = starts
        self._briefs = briefs
        self._sessions = sessions

    async def of(self, actor: Actor, profile_id: UUID) -> UsedToday:
        said = await self._briefs.of(actor, profile_id)
        pace = next((one.pace for one in said if one.subject == "mathematics" and one.counts), None)
        start = await self._starts.of(actor, profile_id, pace)
        waiting = await _waits(self._sessions, actor, profile_id, start)
        return UsedToday(first_in_maths(pace), start.lesson, start.because, pace, waiting)
