"""Where a child is in a lesson, what is remembered of the ones before, and where the next one starts.

A place is computed again each time from the answers, and from the help that was asked.
"""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date
from typing import Literal
from uuid import UUID

from learniverse.kernel.access import Actor
from learniverse.kernel.errors import NoActiveProfile
from learniverse.modules.assessment.public import (
    Finished,
    GivenAnswer,
    GivenAnswers,
    Memory,
    Observation,
    remembered,
)
from learniverse.modules.learners.public import Pace, StartingPaces
from learniverse.modules.lessons.public import (
    UNIT_FRACTIONS,
    WRITTEN_PATHS,
    Accepted,
    AcceptedLessons,
    Part,
    Question,
    Scene,
    WrittenPath,
)
from learniverse.modules.tutoring.ports import EndedSession, PastSessions, Session


@dataclass(frozen=True)
class Place:
    # None at the end.
    question: Question | None
    helped: bool = False
    # The child asked before answering. Otherwise help comes after a difficulty.
    help_asked: bool = False
    # At the end only: every part was reached without help.
    reached: bool = False


def place_after(
    lesson: Sequence[Part], observed: Sequence[Observation], help_turn: int | None = None
) -> Place:
    """A question is asked at most twice, the second time with help. So a lesson always ends.

    `help_turn` is the last question for which the child asked for help.
    """
    asked = help_turn == len(observed) + 1
    answers = iter(observed)
    for part in lesson:
        in_a_row = 0
        for question in part.questions:
            first = next(answers, None)
            if first is None:
                return Place(question, helped=asked, help_asked=asked)
            if first == "independent_correct":
                in_a_row += 1
            else:
                in_a_row = 0
                # Right at once, with the help that was asked: another question comes.
                if first != "assisted_correct" and next(answers, None) is None:
                    return Place(question, helped=True)
            if in_a_row == part.in_a_row:
                break
        else:
            return Place(None)
    return Place(None, reached=True)


@dataclass(frozen=True)
class Taught:
    """The questions of one lesson, with the words that an adult accepted. None for the written one."""

    parts: Sequence[Part]
    accepted: Accepted | None = None


async def taught(lessons: AcceptedLessons, actor: Actor, session: Session) -> Taught | None:
    """None when an adult took this lesson back, or when a later release wrote it."""
    if session.draft is None:
        written = WRITTEN_PATHS.get(session.path)
        return Taught(written) if written else None
    accepted = await lessons.of(actor, session.draft)
    return Taught(accepted.lesson.parts, accepted) if accepted else None


class SkillMemory:
    """For an adult and one child of their family, or for this child. Computed again each time."""

    def __init__(self, sessions: PastSessions, answers: GivenAnswers) -> None:
        self._sessions = sessions
        self._answers = answers

    async def of(self, actor: Actor, profile_id: UUID) -> Memory | None:
        """None before the first finished lesson."""
        return remembered(await self.finished(actor, profile_id))

    async def finished(self, actor: Actor, profile_id: UUID) -> list[Finished]:
        """Those that prove something, the oldest first."""
        past = await self._sessions.ended_of(actor, profile_id)
        given = await self._answers.of_sessions(actor, profile_id, [one.session.id for one in past])
        finished = [_finished(one, given.get(one.session.id, ())) for one in past]
        return [one for one in finished if one]

    async def next_day(self, actor: Actor) -> date | None:
        """From which day the child of this session does it again. None when nothing is remembered."""
        memory = await self.of(actor, actor.profile_id) if actor.profile_id else None
        return memory.again_on if memory else None


# Every path has the same rows, so one of them says how any of them ended.
def _finished(past: EndedSession, answers: Sequence[GivenAnswer]) -> Finished | None:
    """None when it proves nothing: another release ended it, or an application answered."""
    place = place_after(UNIT_FRACTIONS, [one.observation for one in answers], past.session.help_turn)
    if place.question or any(one.by_assistant for one in answers):
        return None
    return Finished(past.ended_at.astimezone(UTC).date(), place.reached)


@dataclass(frozen=True)
class Start:
    """Where the next lesson starts. `because` names what decided, for an adult only."""

    path: WrittenPath
    because: Literal["said", "found_again", "stopped", "usual", "accepted"]
    # The lesson that an adult accepted. It is done as they read it, so the path counts for nothing.
    draft: UUID | None = None

    @property
    def lesson(self) -> Scene | Literal["accepted"]:
        return "accepted" if self.draft else WRITTEN_PATHS[self.path][0].questions[0].scene


def start_for(pace: Pace | None, memory: Memory | None) -> Start:
    """What an adult said comes first, except a challenge just after a lesson that was too hard."""
    if pace == "rebuild":
        return Start("unit_fractions", "said")
    if memory and memory.state == "to_see_again":
        return Start("unit_fractions", "stopped")
    if pace == "accelerate":
        return Start("unit_fractions_in_pizzas", "said")
    if memory and memory.state == "still_there":
        return Start("unit_fractions_in_pizzas", "found_again")
    return Start("unit_fractions", "said" if pace else "usual")


class Starts:
    """The one place that decides it: for a lesson that starts, and for who reads what is used today."""

    def __init__(self, paces: StartingPaces, memory: SkillMemory, lessons: AcceptedLessons) -> None:
        self._paces = paces
        self._memory = memory
        self._lessons = lessons

    async def mine(self, actor: Actor) -> Start:
        """For the child of this session. Raise `NoActiveProfile`."""
        pace = await self._paces.of(actor, "mathematics")
        if actor.profile_id is None:
            raise NoActiveProfile
        return await self.of(actor, actor.profile_id, pace)

    async def of(self, actor: Actor, profile_id: UUID, pace: Pace | None) -> Start:
        """`pace` is what counts today of what an adult said about this child."""
        start = start_for(pace, await self._memory.of(actor, profile_id))
        draft = await self._lessons.current(actor, profile_id)
        return replace(start, because="accepted", draft=draft) if draft else start
